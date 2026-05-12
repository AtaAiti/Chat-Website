import os
import logging
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, Query, Depends, HTTPException, status, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

from config import ALLOWED_ORIGIN, PORT
from database import init_db, get_db
from auth import decode_token, get_current_user
from websocket_manager import manager
from models import User
from routers import auth, users, conversations, messages, ai

logger = logging.getLogger(__name__)

def _dbg(event: dict):
    try:
        import json, time
        path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "debug-1ee71b.log"))
        payload = {
            "sessionId": "1ee71b",
            "runId": "pre-fix",
            "timestamp": int(time.time() * 1000),
            **event,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception as e:
        try:
            logger.warning(f"DBG_WRITE_FAIL {type(e).__name__}: {str(e)[:120]}")
        except Exception:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    _dbg({
        "hypothesisId": "H0",
        "location": "backend/main.py:lifespan",
        "message": "Backend lifespan started",
        "data": {"cwd": os.getcwd()},
    })
    yield


app = FastAPI(title="ChatFlow", version="1.0", lifespan=lifespan)

@app.middleware("http")
async def debug_request_logger(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception as e:
        _dbg({
            "hypothesisId": "H6",
            "location": "backend/main.py:middleware",
            "message": "HTTP request exception",
            "data": {"method": request.method, "path": request.url.path, "error": str(e)[:200]},
        })
        raise

    if request.url.path.startswith("/api/"):
        has_auth = "authorization" in request.headers
        logger.warning(f"DBG_API {request.method} {request.url.path} -> {response.status_code} auth={has_auth}")
        _dbg({
            "hypothesisId": "H6",
            "location": "backend/main.py:middleware",
            "message": "HTTP request",
            "data": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "hasAuth": has_auth,
            },
        })
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads/avatars", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(conversations.router)
app.include_router(messages.router)
app.include_router(ai.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...), db=Depends(get_db)):
    try:
        user_id = decode_token(token)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token")
        return

    user = await db.get(User, user_id)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="User not found")
        return

    await manager.connect(websocket, user_id, db)

    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                continue

            if message.get("type") == "typing":
                event = {
                    "type": "typing",
                    "data": {
                        "user_id": user_id,
                        "conversation_id": message.get("conversation_id"),
                    },
                }
                await manager.broadcast_to_conversation(
                    event, message.get("conversation_id"), db
                )

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket, user_id)
        await manager.disconnect_and_mark_offline(user_id, db)


@app.post("/api/upload")
async def upload_file(
    file: UploadFile = None,
    current_user: User = Depends(get_current_user),
):
    if not file:
        raise HTTPException(status_code=400, detail="No file provided")

    allowed_types = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")

    from fastapi import UploadFile

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 5 MB)")

    os.makedirs("uploads", exist_ok=True)

    import uuid

    filename = f"{uuid.uuid4()}.{file.filename.split('.')[-1].lower()}"
    filepath = f"uploads/{filename}"

    with open(filepath, "wb") as f:
        f.write(contents)

    return {"url": f"/uploads/{filename}"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT, reload=True)
