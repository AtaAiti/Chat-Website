from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import User, Message, Conversation, ConversationParticipant
from schemas import MessageCreate, MessageOut, MessageUpdate
from auth import get_current_user

router = APIRouter(prefix="/api/messages", tags=["messages"])

# #region agent log
def _dbg(event: dict):
    try:
        import os, json, time
        # uvicorn runs from backend/; write logs to repo root
        path = os.path.abspath(os.path.join(os.getcwd(), "..", "debug-1ee71b.log"))
        payload = {
            "sessionId": "1ee71b",
            "runId": "pre-fix",
            "timestamp": int(time.time() * 1000),
            **event,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
# #endregion

# Global WebSocket manager (will be imported from websocket_manager)
ws_manager = None


@router.get("/", response_model=list[MessageOut])
async def get_messages(
    conversation_id: int,
    page: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _dbg({
        "hypothesisId": "H4",
        "location": "backend/routers/messages.py:get_messages:entry",
        "message": "Get messages called",
        "data": {"conversationId": conversation_id, "page": page},
    })
    result = await db.execute(
        select(ConversationParticipant).where(
            and_(
                ConversationParticipant.conversation_id == conversation_id,
                ConversationParticipant.user_id == current_user.id,
            )
        )
    )
    if not result.scalars().first():
        _dbg({
            "hypothesisId": "H4",
            "location": "backend/routers/messages.py:get_messages:forbidden",
            "message": "User is not a participant",
            "data": {"conversationId": conversation_id},
        })
        raise HTTPException(status_code=403, detail="Not a participant in this conversation")

    offset = page * 50
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .offset(offset)
        .limit(50)
    )
    messages = result.scalars().all()
    _dbg({
        "hypothesisId": "H4",
        "location": "backend/routers/messages.py:get_messages:exit",
        "message": "Messages loaded",
        "data": {"conversationId": conversation_id, "count": len(messages)},
    })

    output = []
    for msg in messages:
        msg_out = MessageOut.model_validate(msg)
        if msg.is_deleted:
            msg_out.content = "[deleted]"
        output.append(msg_out)

    return list(reversed(output))


@router.post("/", response_model=MessageOut, status_code=201)
async def send_message(
    msg_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConversationParticipant).where(
            and_(
                ConversationParticipant.conversation_id == msg_data.conversation_id,
                ConversationParticipant.user_id == current_user.id,
            )
        )
    )
    if not result.scalars().first():
        raise HTTPException(status_code=403, detail="Not a participant in this conversation")

    message = Message(
        conversation_id=msg_data.conversation_id,
        sender_id=current_user.id,
        content=msg_data.content,
        type=msg_data.type,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)

    return MessageOut.model_validate(message)


@router.patch("/{message_id}", response_model=MessageOut)
async def edit_message(
    message_id: int,
    msg_update: MessageUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Message).where(Message.id == message_id))
    message = result.scalars().first()

    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    if message.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot edit other user's message")

    message.content = msg_update.content
    message.edited_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(message)

    return MessageOut.model_validate(message)


@router.delete("/{message_id}")
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Message).where(Message.id == message_id))
    message = result.scalars().first()

    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    if message.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot delete other user's message")

    message.is_deleted = True
    await db.commit()

    return {"success": True}


@router.get("/search", response_model=list[MessageOut])
async def search_messages(
    q: str,
    conversation_id: int = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Message).where(Message.content.ilike(f"%{q}%"))

    if conversation_id:
        result = await db.execute(
            select(ConversationParticipant).where(
                and_(
                    ConversationParticipant.conversation_id == conversation_id,
                    ConversationParticipant.user_id == current_user.id,
                )
            )
        )
        if not result.scalars().first():
            raise HTTPException(status_code=403, detail="Not a participant in this conversation")

        query = query.where(Message.conversation_id == conversation_id)

    query = query.limit(50)
    result = await db.execute(query)
    messages = result.scalars().all()

    return [MessageOut.model_validate(m) for m in messages if not m.is_deleted]
