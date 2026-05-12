from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import get_db
from models import User, Conversation, ConversationParticipant, Message
from schemas import ConversationCreate, ConversationOut, MessageOut
from auth import get_current_user

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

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


@router.get("/", response_model=list[ConversationOut])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .join(ConversationParticipant)
        .where(ConversationParticipant.user_id == current_user.id)
        .options(
            selectinload(Conversation.participants),
            selectinload(Conversation.messages),
        )
    )
    conversations = result.unique().scalars().all()

    output = []
    for conv in conversations:
        last_msg = None
        if conv.messages:
            sorted_msgs = sorted(
                [m for m in conv.messages if not m.is_deleted],
                key=lambda m: m.created_at,
                reverse=True,
            )
            if sorted_msgs:
                last_msg = MessageOut.model_validate(sorted_msgs[0])

        output.append(
            ConversationOut(
                id=conv.id,
                name=conv.name,
                created_at=conv.created_at,
                last_message=last_msg,
            )
        )

    return sorted(output, key=lambda c: c.last_message.created_at if c.last_message else c.created_at, reverse=True)


@router.post("/", response_model=ConversationOut, status_code=201)
async def create_conversation(
    conv_data: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    participant_ids = list(set(conv_data.participant_ids + [current_user.id]))

    _dbg({
        "hypothesisId": "H3",
        "location": "backend/routers/conversations.py:create_conversation:entry",
        "message": "Create conversation called",
        "data": {"participantCount": len(participant_ids), "nameProvided": bool(conv_data.name)},
    })

    conversation = Conversation(name=conv_data.name)
    db.add(conversation)
    await db.flush()

    for pid in participant_ids:
        participant = ConversationParticipant(
            conversation_id=conversation.id, user_id=pid
        )
        db.add(participant)

    await db.commit()
    await db.refresh(conversation)

    _dbg({
        "hypothesisId": "H3",
        "location": "backend/routers/conversations.py:create_conversation:exit",
        "message": "Conversation created",
        "data": {"conversationId": conversation.id, "participantCount": len(participant_ids)},
    })

    return ConversationOut(
        id=conversation.id,
        name=conversation.name,
        created_at=conversation.created_at,
        last_message=None,
    )


@router.get("/{conversation_id}", response_model=ConversationOut)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(
            selectinload(Conversation.participants),
            selectinload(Conversation.messages),
        )
    )
    conversation = result.scalars().first()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    is_participant = any(p.user_id == current_user.id for p in conversation.participants)
    if not is_participant:
        raise HTTPException(status_code=403, detail="Not a participant in this conversation")

    last_msg = None
    if conversation.messages:
        sorted_msgs = sorted(
            [m for m in conversation.messages if not m.is_deleted],
            key=lambda m: m.created_at,
            reverse=True,
        )
        if sorted_msgs:
            last_msg = MessageOut.model_validate(sorted_msgs[0])

    return ConversationOut(
        id=conversation.id,
        name=conversation.name,
        created_at=conversation.created_at,
        last_message=last_msg,
    )
