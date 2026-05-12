# ChatFlow PRD — Brief Outline

**Source:** `PRD.md`  
**Date:** 2026-05-12

---

**§1 Overview**
Real-time web chat app with a Python FastAPI backend and vanilla JS frontend. Users register, search others, send/receive messages in conversations, and browse full chat history. Optional AI message suggestions powered by OpenAI.

**§2 Goals**
Speed < 200 ms · Full testability via `/docs` Swagger UI · Zero-config SQLite startup · Clean dark-mode UI with no build step required

**§3 Supported Features**
3 required groups + 10 additional features: user management (register, search, list), messaging (send/receive via REST + WebSocket, history, search, edit, delete), and extras: dark mode toggle, emoji picker, typing indicator, online/offline presence, message edit/delete, AI suggestion, responsive mobile UI, profile pictures.

**§4 User Roles**
- **Guest** — landing page only
- **Registered User** — full messaging, search, and profile access

**§5 Functional Requirements**
- FR-01–06: Register (email, username, bcrypt password), login by email-or-username, JWT `/me`, paginated user list with `is_online`, prefix search, profile PATCH
- FR-07–13: POST /messages (REST + WS broadcast), GET history (50/page), full-text search, edit (PATCH + `edited_at`), soft-delete, conversation list/create
- FR-14–15: Authenticated WebSocket `/ws?token=`; events: `message`, `typing`, `message_deleted`, `presence`; client sends `typing` event
- FR-16: AI suggestion endpoint (`/api/ai/suggest`) — graceful no-op when `OPENAI_API_KEY` absent
- FR-17: File upload endpoint; images ≤ 5 MB; served as static files

**§6 Non-Functional Requirements**
p95 ≤ 200 ms · JWT HS256 7-day · prod blocks if `JWT_SECRET` is default · SQLite dev / PostgreSQL prod · CORS via `ALLOWED_ORIGIN` · 10 MB body limit · `{ detail }` error shape · passwords never returned

**§7 Architecture**
Vanilla JS frontend → FastAPI REST + WebSocket → SQLAlchemy ORM → SQLite (dev) / PostgreSQL (prod) + `./uploads/` static files. In-process WebSocket connection registry. Single-page frontend; no bundler.

**§8 Data Models**
- `User`: id, email (unique), username (unique), password_hash, bio, avatar_url, created_at, is_online
- `Conversation`: id, name (nullable = DM), created_at
- `ConversationParticipant`: conversation_id FK, user_id FK
- `Message`: id, conversation_id FK, sender_id FK, content, type (text|image), is_deleted, edited_at, created_at

**§9 API Contract**
- Public: `POST /api/auth/register` → 201 `{ token, user }` · `POST /api/auth/login` → 200 `{ token, user }`
- JWT-required: GET/PATCH users, GET/POST conversations, GET/POST/PATCH/DELETE messages, message search, AI suggest, file upload, WebSocket `/ws`

**§10 UI Layout**
Header (52 px) → split view: left sidebar (search + user/conversation list) + right panel (message list, typing indicator, input bar). Input bar has emoji button and send button. 640 px breakpoint collapses sidebar.

**§11 Colour System**
CSS custom properties only, no Tailwind. Key dark tokens: `--bg-base #0d0d12`, `--accent #6366f1`, `--error #ef4444`, `--success #22c55e`, `--online #22c55e`. Light tokens toggled via `.light` class on `<body>`.

**§12 Project Structure**
`backend/` (FastAPI + SQLAlchemy, 8 routers + supporting modules) and `frontend/` (single `index.html` + `style.css` + `app.js`, no build step). `uploads/` directory for static files. Root `README.md`.

**§13 Tech Stack**
Vanilla HTML/CSS/JS · FastAPI 0.110+ · SQLAlchemy 2.x async · SQLite/PostgreSQL · python-jose + passlib[bcrypt] · Starlette WebSockets · OpenAI SDK (optional)

**§14 Environment Variables**
`DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRE_DAYS=7`, `ALLOWED_ORIGIN`, `OPENAI_API_KEY` (optional), `PORT=8000` — all in `backend/.env`.

**§15 Startup**
`cd backend && pip install -r requirements.txt && uvicorn main:app --reload` (port 8000) · `open frontend/index.html` or `python -m http.server 5500 --directory frontend` · API docs at `http://localhost:8000/docs`

**§16 Out of Scope (v1)**
Password reset, OAuth, E2E encryption, push notifications, voice/video, message reactions, read receipts, rate limiting, deployment/CI scripts.
