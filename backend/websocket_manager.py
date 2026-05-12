import json
from fastapi import WebSocket
from typing import Dict, List, Callable
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import ConversationParticipant


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}
        self.handlers = {}

    async def connect(self, websocket: WebSocket, user_id: int, db: AsyncSession):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

        from models import User
        user = await db.get(User, user_id)
        if user:
            user.is_online = True
            await db.commit()

        await self.broadcast_presence(user_id, True, db)

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if len(self.active_connections[user_id]) == 0:
                del self.active_connections[user_id]

    async def disconnect_and_mark_offline(self, user_id: int, db: AsyncSession):
        if user_id in self.active_connections:
            del self.active_connections[user_id]

        from models import User
        user = await db.get(User, user_id)
        if user:
            user.is_online = False
            await db.commit()

        await self.broadcast_presence(user_id, False, db)

    async def broadcast_to_conversation(self, event: dict, conversation_id: int, db: AsyncSession):
        result = await db.execute(
            select(ConversationParticipant).where(
                ConversationParticipant.conversation_id == conversation_id
            )
        )
        participants = result.scalars().all()
        participant_ids = [p.user_id for p in participants]

        for user_id in participant_ids:
            if user_id in self.active_connections:
                for websocket in self.active_connections[user_id]:
                    try:
                        await websocket.send_json(event)
                    except Exception:
                        pass

    async def send_to_user(self, event: dict, user_id: int):
        if user_id in self.active_connections:
            for websocket in self.active_connections[user_id]:
                try:
                    await websocket.send_json(event)
                except Exception:
                    pass

    async def broadcast_presence(self, user_id: int, is_online: bool, db: AsyncSession):
        event = {"type": "presence", "data": {"user_id": user_id, "is_online": is_online}}

        result = await db.execute(
            select(ConversationParticipant).where(ConversationParticipant.user_id == user_id)
        )
        conversations = result.scalars().all()
        conversation_ids = [c.conversation_id for c in conversations]

        for conv_id in conversation_ids:
            await self.broadcast_to_conversation(event, conv_id, db)


manager = ConnectionManager()
