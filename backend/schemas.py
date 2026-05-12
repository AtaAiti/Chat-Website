from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str


class UserLogin(BaseModel):
    login: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    is_online: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    token: str
    user: UserOut


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    content: str
    type: str
    is_deleted: bool
    edited_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationOut(BaseModel):
    id: int
    name: Optional[str] = None
    created_at: datetime
    last_message: Optional[MessageOut] = None

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    participant_ids: list[int]
    name: Optional[str] = None


class MessageCreate(BaseModel):
    conversation_id: int
    content: str
    type: str = "text"


class MessageUpdate(BaseModel):
    content: str


class AISuggestRequest(BaseModel):
    conversation_id: int
    partial_text: str


class AISuggestResponse(BaseModel):
    suggestion: str
