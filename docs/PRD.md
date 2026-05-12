# ChatFlow — Product Requirements Document

**Version:** 1.0  
**Date:** 2026-05-12  
**Status:** Final

---

## §1 Overview

ChatFlow is a real-time web chat application built with a Python FastAPI backend and a modern HTML/CSS/JS frontend. Users can register, search for other users, send and receive messages, and browse full chat histories. The product is designed to be fast to build, easy to deploy, and straightforward to extend with AI-powered features.

---

## §2 Goals

- **Speed:** API responses under 200 ms for standard operations.
- **Completeness:** All five required feature groups (user management, messaging, frontend, backend, additional features) must be present and functional.
- **Testability:** Every endpoint is reachable via FastAPI's built-in `/docs` (Swagger UI) with no additional tooling.
- **Simplicity:** Zero-config startup with a single `uvicorn` command; data persists in SQLite by default.

---

## §3 Supported Features

### 3.1 Required

| # | Feature | Notes |
|---|---------|-------|
| 1 | User registration | Email + username + password (bcrypt) |
| 2 | User search | Full-text search on username / email |
| 3 | User list | Paginated, shows online status |
| 4 | Send message | REST endpoint + WebSocket broadcast |
| 5 | Receive message | WebSocket push to connected clients |
| 6 | Chat history | Ordered by timestamp, paginated 50/page |
| 7 | Search messages | Full-text across content field |
| 8 | Messages by user / conversation | Filter by sender_id or conversation_id |
| 9 | Simple frontend | Single-page app, no build step required |
| 10 | Input box | Auto-resize textarea, Enter to send |
| 11 | User list / search UI | Left sidebar with live search |
| 12 | Chat window | Auto-scrolls to latest message |
| 13 | Clean design | Dark mode by default, CSS variables |

### 3.2 Additional (v1)

| # | Feature | Implementation |
|---|---------|---------------|
| A1 | Dark mode toggle | CSS custom properties, `localStorage` preference |
| A2 | Emoji picker | Native emoji keyboard + shortcode autocomplete |
| A3 | Typing indicator | WebSocket `typing` event, 3 s timeout |
| A4 | Online / offline status | WebSocket connection lifecycle, presence map |
| A5 | Delete message | Soft-delete flag, hidden in UI |
| A6 | Edit message | PATCH endpoint, `edited_at` timestamp shown |
| A7 | AI message suggestion | Calls `/api/ai/suggest` (OpenAI-compatible) |
| A8 | Responsive / mobile UI | Flexbox layout, breakpoint at 640 px |
| A9 | Profile pictures | Upload to `/api/users/{id}/avatar`, served as static |
| A10 | README + docs | Full README.md with setup, links, screenshots |

---

## §4 User Roles

| Role | Permissions |
|------|-------------|
| **Guest** | View landing page only |
| **Registered User** | Full access to messaging, search, profile |

No admin role in v1. All users have equal permissions.

---

## §5 Functional Requirements

### 5.1 User Management

- **FR-01** `POST /api/auth/register` — accept `email`, `username`, `password`; validate uniqueness; store `passwordHash` (bcrypt cost 12); return JWT + user object (201).
- **FR-02** `POST /api/auth/login` — accept `email` or `username` + `password`; return JWT + user object.
- **FR-03** `GET /api/auth/me` — requires JWT; return current user profile.
- **FR-04** `GET /api/users` — list users (`page`, `limit` query params, default 20); include `is_online` field.
- **FR-05** `GET /api/users/search?q=` — filter by username or email prefix; return max 20 results.
- **FR-06** `PATCH /api/users/{id}` — update own profile (username, bio, avatar URL); ownership enforced.

### 5.2 Messaging

- **FR-07** `POST /api/messages` — body: `{ conversation_id, content, type }` (type: `text | image`); broadcast via WebSocket to all participants.
- **FR-08** `GET /api/messages?conversation_id=&page=` — return 50 messages per page, newest first.
- **FR-09** `GET /api/messages/search?q=&conversation_id=` — full-text search on `content`; optional conversation scope.
- **FR-10** `PATCH /api/messages/{id}` — edit own message; set `edited_at`.
- **FR-11** `DELETE /api/messages/{id}` — soft-delete own message; broadcast `message_deleted` event.
- **FR-12** `GET /api/conversations` — list conversations for current user, with last message preview.
- **FR-13** `POST /api/conversations` — create DM or group; body `{ participant_ids[], name? }`.

### 5.3 WebSocket

- **FR-14** `WS /ws?token=` — authenticated WebSocket; server sends JSON events:
  - `{ type: "message", data: Message }`
  - `{ type: "typing", data: { user_id, conversation_id } }`
  - `{ type: "message_deleted", data: { message_id } }`
  - `{ type: "presence", data: { user_id, is_online } }`
- **FR-15** Client sends `{ type: "typing", conversation_id }` to trigger indicator.

### 5.4 AI Features

- **FR-16** `POST /api/ai/suggest` — body `{ conversation_id, partial_text }`; calls OpenAI Chat Completions (if `OPENAI_API_KEY` set) with last 10 messages as context; returns `{ suggestion: string }`. Graceful no-op if key absent.

### 5.5 File Upload

- **FR-17** `POST /api/upload` — multipart form; accepts image files ≤ 5 MB (jpeg, png, gif, webp); stores in `./uploads/`; returns `{ url }` for use in messages.

---

## §6 Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | p95 API latency ≤ 200 ms (excluding AI calls) |
| NFR-02 | JWT HS256, 7-day expiry, secret from `JWT_SECRET` env var |
| NFR-03 | Refuse startup in production if `JWT_SECRET` is default value |
| NFR-04 | SQLite default; `DATABASE_URL` env var overrides to PostgreSQL |
| NFR-05 | CORS restricted to `ALLOWED_ORIGIN` env var |
| NFR-06 | Request body limit 10 MB (file uploads via `/api/upload`) |
| NFR-07 | `dev.db` and `.env` excluded from git |
| NFR-08 | All error responses use `{ detail: string }` shape (FastAPI default) |
| NFR-09 | Passwords never returned in any API response |

---

## §7 Architecture

```
Browser (HTML/CSS/JS)
    │  REST + WebSocket
    ▼
FastAPI (Python 3.11+)
    ├── Routers: auth · users · messages · conversations · ai · upload
    ├── WebSocket manager (in-process connection registry)
    ├── JWT middleware
    └── SQLAlchemy ORM
            │
            ▼
     SQLite (dev) / PostgreSQL (prod)
            +
     ./uploads/ (static files)
```

---

## §8 Data Models

### User
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | Auto-increment |
| email | String UNIQUE | |
| username | String UNIQUE | |
| password_hash | String | bcrypt |
| bio | String nullable | |
| avatar_url | String nullable | |
| created_at | DateTime | server default now |
| is_online | Boolean | updated on WS connect/disconnect |

### Conversation
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | |
| name | String nullable | null = DM |
| created_at | DateTime | |

### ConversationParticipant
| Field | Type | Notes |
|-------|------|-------|
| conversation_id | FK → Conversation | |
| user_id | FK → User | |

### Message
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | |
| conversation_id | FK → Conversation | |
| sender_id | FK → User | |
| content | Text | |
| type | Enum | `text`, `image` |
| is_deleted | Boolean | default false |
| edited_at | DateTime nullable | |
| created_at | DateTime | |

---

## §9 API Contract Summary

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/auth/register` | — | Register user |
| POST | `/api/auth/login` | — | Login |
| GET | `/api/auth/me` | JWT | Current user |
| GET | `/api/users` | JWT | List users |
| GET | `/api/users/search` | JWT | Search users |
| PATCH | `/api/users/{id}` | JWT | Update profile |
| POST | `/api/users/{id}/avatar` | JWT | Upload avatar |
| GET | `/api/conversations` | JWT | List conversations |
| POST | `/api/conversations` | JWT | Create conversation |
| GET | `/api/messages` | JWT | Get messages |
| POST | `/api/messages` | JWT | Send message |
| PATCH | `/api/messages/{id}` | JWT | Edit message |
| DELETE | `/api/messages/{id}` | JWT | Delete message |
| GET | `/api/messages/search` | JWT | Search messages |
| POST | `/api/ai/suggest` | JWT | AI suggestion |
| POST | `/api/upload` | JWT | Upload file |
| WS | `/ws` | JWT (query) | WebSocket |

---

## §10 UI Layout

```
┌─────────────────────────────────────────────────┐
│  Header: ChatFlow logo · username · logout       │  52 px
├──────────────┬──────────────────────────────────┤
│              │  Conversation header + status     │  52 px
│  Sidebar     ├──────────────────────────────────┤
│  ─────────   │                                  │
│  Search box  │   Message list (scrollable)      │  flex-1
│  User list   │                                  │
│  Conv list   ├──────────────────────────────────┤
│              │  Typing indicator                 │  24 px
│              ├──────────────────────────────────┤
│              │  Input bar + emoji + send button  │  56 px
└──────────────┴──────────────────────────────────┘
```

---

## §11 Colour System

CSS custom properties only. No Tailwind or utility framework.

| Token | Light | Dark |
|-------|-------|------|
| `--bg-base` | `#f5f5f5` | `#0d0d12` |
| `--bg-surface` | `#ffffff` | `#16161f` |
| `--bg-elevated` | `#f0f0f8` | `#1e1e2a` |
| `--border` | `#d0d0e0` | `#2a2a3a` |
| `--text-primary` | `#1a1a2e` | `#e0e0f0` |
| `--text-secondary` | `#666688` | `#8888aa` |
| `--accent` | `#6366f1` | `#6366f1` |
| `--accent-hover` | `#4f52d4` | `#7c7ff5` |
| `--error` | `#ef4444` | `#ef4444` |
| `--success` | `#22c55e` | `#22c55e` |
| `--online` | `#22c55e` | `#22c55e` |

---

## §12 Project Structure

```
chatflow/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Settings from env vars
│   ├── database.py              # SQLAlchemy engine + session
│   ├── models.py                # ORM models
│   ├── schemas.py               # Pydantic request/response schemas
│   ├── auth.py                  # JWT helpers + bcrypt
│   ├── websocket_manager.py     # In-process WS connection registry
│   ├── routers/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── conversations.py
│   │   ├── messages.py
│   │   ├── ai.py
│   │   └── upload.py
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── index.html               # Single HTML file
│   ├── style.css                # All CSS with custom properties
│   └── app.js                   # Vanilla JS, no build step
├── uploads/                     # User-uploaded files (git-ignored)
├── .gitignore
└── README.md
```

---

## §13 Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Web framework | FastAPI 0.110+ |
| ORM | SQLAlchemy 2.x (async) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Auth | python-jose (JWT) + passlib[bcrypt] |
| WebSocket | FastAPI native (Starlette) |
| AI | OpenAI Python SDK (optional) |
| Frontend | Vanilla HTML + CSS + JavaScript |
| File serving | FastAPI StaticFiles |

---

## §14 Environment Variables

All in `backend/.env`:

| Variable | Default | Required |
|----------|---------|----------|
| `DATABASE_URL` | `sqlite:///./chatflow.db` | No |
| `JWT_SECRET` | `CHANGE_ME` | Yes in prod |
| `JWT_EXPIRE_DAYS` | `7` | No |
| `ALLOWED_ORIGIN` | `http://localhost:5500` | No |
| `OPENAI_API_KEY` | — | No (AI features) |
| `PORT` | `8000` | No |

---

## §15 Startup

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (no build step — open directly or use Live Server)
open frontend/index.html
# or: python -m http.server 5500 --directory frontend
```

API docs available at `http://localhost:8000/docs`.

---

## §16 Out of Scope (v1)

- Password reset / forgot password
- OAuth (Google, GitHub)
- End-to-end encryption
- Push notifications (mobile)
- Voice / video calls
- Message reactions
- Read receipts
- Rate limiting
- Deployment scripts / CI pipeline
- Light theme as default (dark is default; toggle available)
