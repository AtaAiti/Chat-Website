import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import OPENAI_API_KEY
from database import get_db
from models import User, Message, ConversationParticipant, Conversation
from schemas import AISuggestRequest, AISuggestResponse
from auth import get_current_user

router = APIRouter(prefix="/api/ai", tags=["ai"])
logger = logging.getLogger(__name__)


@router.post("/suggest", response_model=AISuggestResponse)
async def suggest_message(
    request: AISuggestRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConversationParticipant).where(
            (ConversationParticipant.conversation_id == request.conversation_id)
            & (ConversationParticipant.user_id == current_user.id)
        )
    )
    if not result.scalars().first():
        raise HTTPException(status_code=403, detail="Not a participant in this conversation")

    if not OPENAI_API_KEY:
        return AISuggestResponse(suggestion="")

    try:
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == request.conversation_id)
            .where(~Message.is_deleted)
            .order_by(Message.created_at.desc())
            .limit(10)
        )
        messages = result.scalars().all()
        messages = list(reversed(messages))

        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_API_KEY)

        conversation_context = []
        for msg in messages:
            sender_result = await db.get(User, msg.sender_id)
            sender_name = sender_result.username if sender_result else "Unknown"
            conversation_context.append(f"{sender_name}: {msg.content}")

        context_text = "\n".join(conversation_context)
        system_prompt = (
            "You are a helpful chat assistant. Suggest a short reply continuation "
            "based on the conversation context. Keep suggestions brief and natural."
        )

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Conversation context:\n{context_text}\n\nUser is typing: {request.partial_text}\n\nSuggest how to continue.",
                },
            ],
            max_tokens=50,
        )

        suggestion = response.choices[0].message.content.strip()
        return AISuggestResponse(suggestion=suggestion)

    except Exception as e:
        logger.warning(f"AI suggestion error: {e}")
        return AISuggestResponse(suggestion="")
