# ChatFlow v1 — Task List

**Generated:** 2026-05-12  
**Total tasks:** 24  
**Status:** 0/24 done

---

## Backend (Tasks 1–12)

### #1 · Backend: project scaffold
**Status:** pending

Create `backend/` directory with `requirements.txt` (fastapi, uvicorn[standard], sqlalchemy, aiosqlite, python-jose[cryptography], passlib[bcrypt], python-multipart, python-dotenv, openai, aiofiles). Create `backend/.env` with `DATABASE_URL=sqlite+aiosqlite:///./chatflow.db`, `JWT_SECRET=CHANGE_ME`, `JWT_EXPIRE_DAYS=7`, `ALLOWED_ORIGIN=http://localhost:5500`, `PORT=8000`. Create `.gitignore` excluding `chatflow.db`, `.env`, `uploads/`, `__pycache__/`, `*.pyc`.

---

### #2 · Backend: config + database setup
**Status:** pending

Create `backend/config.py`: load all env vars via `python-dotenv`; refuse to start if `NODE_ENV=production` and `JWT_SECRET == "CHANGE_ME"`. Create `backend/database.py`: async SQLAlchemy engine with `aiosqlite`, `AsyncSession` factory, `Base` declarative base, `get_db` dependency yielding a session, `init_db()` coroutine calling `Base.metadata.create_all`.

---

### #3 · Backend: ORM models
**Status:** pending

Create `backend/models.py` with four SQLAlchemy models:

- `User` — id (PK), email (unique), username (unique), password_hash, bio (nullable), avatar_url (nullable), is_online (bool default False), created_at (server default now)
- `Conversation` — id, name (nullable), created_at
- `ConversationParticipant` — conversation_id FK, user_id FK (composite PK)
- `Message` — id, conversation_id FK, sender_id FK, content (Text), type (Enum: text/image, default text), is_deleted (bool default False), edited_at (nullable DateTime), created_at

Add `relationship` back-references where useful (e.g. `User.messages`, `Conversation.participants`).

---

### #4 · Backend: Pydantic schemas
**Status:** pending

Create `backend/schemas.py`. Define request and response schemas using Pydantic v2:

| Schema | Fields |
|--------|--------|
| `UserCreate` | email, username, password |
| `UserLogin` | login (email or username), password |
| `UserOut` | id, email, username, bio, avatar_url, is_online, created_at |
| `TokenResponse` | token, user: UserOut |
| `ConversationCreate` | participant_ids: list[int], name: str \| None |
| `ConversationOut` | id, name, created_at, last_message: MessageOut \| None |
| `MessageCreate` | conversation_id, content, type |
| `MessageUpdate` | content |
| `MessageOut` | id, conversation_id, sender_id, content, type, is_deleted, edited_at, created_at |
| `AISuggestRequest` | conversation_id, partial_text |
| `AISuggestResponse` | suggestion: str |

---

### #5 · Backend: auth helpers + JWT middleware
**Status:** pending

Create `backend/auth.py`. Export:
- `hash_password(plain)` — `passlib` bcrypt cost 12
- `verify_password(plain, hashed)` — bcrypt compare
- `create_token(user_id)` — HS256 JWT, `sub=str(user_id)`, `exp=now + JWT_EXPIRE_DAYS`
- `decode_token(token)` — verify and return `user_id: int`; raise 401 on failure
- `get_current_user(token, db)` — FastAPI dependency; reads `Authorization: Bearer` header, verifies JWT, fetches `User` from DB, raises 401 if not found

---

### #6 · Backend: auth router
**Status:** pending

Create `backend/routers/auth.py`. Mount at `/api/auth`.

- `POST /register` — validate uniqueness of email and username (409 on conflict), hash password, insert User, return `TokenResponse` (201)
- `POST /login` — accept `login` field (try email first, then username), `verify_password`, return `TokenResponse` (200); 401 on failure
- `GET /me` — `get_current_user` dependency, return `UserOut`

---

### #7 · Backend: users router
**Status:** pending

Create `backend/routers/users.py`. Mount at `/api/users`. All routes require `get_current_user`.

- `GET /` — list users ordered by username; `page` + `limit` (default 20, max 100) query params
- `GET /search?q=` — filter `username` or `email` ILIKE `%q%`; max 20 results
- `PATCH /{id}` — update own `username`, `bio`, `avatar_url`; return updated `UserOut`; 403 if not own profile
- `POST /{id}/avatar` — multipart file upload (jpeg/png/gif/webp ≤ 5 MB); save to `./uploads/avatars/{user_id}.{ext}`; update `User.avatar_url`; return `UserOut`

---

### #8 · Backend: conversations router
**Status:** pending

Create `backend/routers/conversations.py`. Mount at `/api/conversations`. All routes require auth.

- `GET /` — list conversations where current user is a participant; include `last_message` (latest non-deleted message preview); ordered by last activity desc
- `POST /` — create conversation; insert `Conversation` + `ConversationParticipant` rows for all `participant_ids` plus current user; return `ConversationOut` (201)
- `GET /{id}` — fetch by id; 404 if current user is not a participant

---

### #9 · Backend: messages router
**Status:** pending

Create `backend/routers/messages.py`. Mount at `/api/messages`. All routes require auth.

- `GET /?conversation_id=&page=` — verify user is participant; return 50 messages per page ordered by `created_at` desc; exclude soft-deleted (`is_deleted=True`) from content (show placeholder `"[deleted]"`)
- `POST /` — insert Message; broadcast `message` event via `websocket_manager`; return `MessageOut` (201)
- `PATCH /{id}` — verify ownership; update `content` and set `edited_at = now()`; broadcast updated message; return `MessageOut`
- `DELETE /{id}` — verify ownership; set `is_deleted = True`; broadcast `message_deleted` event; return `{ "success": true }`
- `GET /search?q=&conversation_id=` — full-text search on `content` LIKE `%q%`; optional `conversation_id` filter; max 50 results

---

### #10 · Backend: WebSocket manager
**Status:** pending

Create `backend/websocket_manager.py`. `ConnectionManager` class:
- `active_connections: dict[int, list[WebSocket]]` (keyed by `user_id`)
- `async connect(websocket, user_id)` — accept, append, mark `User.is_online = True`, broadcast `presence` event
- `disconnect(websocket, user_id)` — remove; if no more connections, mark offline, broadcast `presence`
- `async broadcast_to_conversation(event, conversation_id, db)` — look up all participant `user_id`s, send JSON to each active connection
- `async send_to_user(event, user_id)` — send to all connections of one user

In `main.py` add `GET /ws` WebSocket endpoint: authenticate via `token` query param, enter `receive_text` loop, dispatch incoming `typing` events to conversation participants.

---

### #11 · Backend: AI suggestion router
**Status:** pending

Create `backend/routers/ai.py`. Mount at `/api/ai`. Requires auth.

- `POST /suggest` — if `OPENAI_API_KEY` is not set, return `{ "suggestion": "" }` immediately. Otherwise, load last 10 messages from `conversation_id`, build a system prompt ("You are a helpful chat assistant. Suggest a short reply continuation."), pass conversation context + `partial_text` to `openai.chat.completions.create` (model `gpt-4o-mini`), return first choice as `{ "suggestion": string }`. Handle `openai.OpenAIError` gracefully (return empty suggestion, log warning).

---

### #12 · Backend: main.py entry point
**Status:** pending

Create `backend/main.py`:
- Instantiate `FastAPI(title="ChatFlow", version="1.0")`
- Add `CORSMiddleware` restricted to `ALLOWED_ORIGIN`
- Mount `/uploads` as `StaticFiles` directory
- Include all six routers with their prefixes
- `@app.on_event("startup")` → call `init_db()`
- `@app.get("/health")` → `{ "status": "ok" }`
- WebSocket route at `/ws`
- `if __name__ == "__main__": uvicorn.run(...)` block

---

## Frontend (Tasks 13–22)

### #13 · Frontend: project scaffold + HTML shell
**Status:** pending

Create `frontend/index.html`. Single HTML file; no build step. Include:
- `<link rel="stylesheet" href="style.css">`
- `<script src="app.js" type="module">`
- Root structure: `#app` div containing `#auth-view` (hidden by default) and `#chat-view` (shown when logged in)
- `#auth-view`: tabbed card (Login / Register) centred on page
- `#chat-view`: three-column flex layout — `#sidebar`, `#conversation-panel`, `#empty-state`
- Meta viewport tag for mobile

---

### #14 · Frontend: CSS design tokens + global styles
**Status:** pending

Create `frontend/style.css` with all CSS custom properties for dark (default) and light (`.light` on `body`) themes. Required tokens:

| Token | Dark | Light |
|-------|------|-------|
| `--bg-base` | `#0d0d12` | `#f5f5f5` |
| `--bg-surface` | `#16161f` | `#ffffff` |
| `--bg-elevated` | `#1e1e2a` | `#f0f0f8` |
| `--bg-hover` | `#252535` | `#e8e8f8` |
| `--border` | `#2a2a3a` | `#d0d0e0` |
| `--text-primary` | `#e0e0f0` | `#1a1a2e` |
| `--text-secondary` | `#8888aa` | `#666688` |
| `--accent` | `#6366f1` | `#6366f1` |
| `--error` | `#ef4444` | `#ef4444` |
| `--success` | `#22c55e` | `#22c55e` |
| `--online` | `#22c55e` | `#22c55e` |

Also include: box-sizing reset, `html/body/#app` height 100%, dark scrollbars, base font (system-ui), sidebar width 280 px, header height 52 px, message input height 56 px, responsive 640 px breakpoint collapsing sidebar.

---

### #15 · Frontend: auth module
**Status:** pending

In `frontend/app.js` create `Auth` module:
- `login(loginField, password)` — POST `/api/auth/login`; store JWT in `localStorage` under `cf_token`; store user object under `cf_user`; call `App.showChat()`
- `register(email, username, password)` — POST `/api/auth/register`; same storage + transition
- `logout()` — clear localStorage; disconnect WebSocket; call `App.showAuth()`
- `getToken()` / `getUser()` — read from localStorage
- `isLoggedIn()` — checks token presence
- Attach form submit handlers for `#login-form` and `#register-form`; show inline `#auth-error` on failure; tab switching between Login and Register panels

---

### #16 · Frontend: API client module
**Status:** pending

Create `Api` module inside `app.js`:
- `request(method, path, body?, isFormData?)` — `fetch` wrapper; injects `Authorization: Bearer <token>` header; throws on non-2xx (reads `detail` from body); returns parsed JSON
- Exported helpers:
  - `getUsers(page)`, `searchUsers(q)`
  - `getConversations()`, `createConversation(participantIds, name?)`
  - `getMessages(conversationId, page)`, `sendMessage(conversationId, content, type?)`, `editMessage(id, content)`, `deleteMessage(id)`, `searchMessages(q, conversationId?)`
  - `getAISuggestion(conversationId, partialText)`
  - `uploadFile(file)`

---

### #17 · Frontend: WebSocket module
**Status:** pending

Create `Socket` module inside `app.js`:
- `connect(token)` — open `ws://localhost:8000/ws?token=<token>`; store reference; set `onopen`, `onmessage`, `onclose`, `onerror` handlers
- `disconnect()` — close cleanly
- `sendTyping(conversationId)` — send `{ type: "typing", conversation_id }` JSON; debounce 500 ms
- `on(eventType, handler)` — register listeners per event type (`message`, `typing`, `message_deleted`, `presence`)
- `onmessage` dispatch: parse JSON, call registered handlers
- Auto-reconnect with 3 s delay on unexpected close

---

### #18 · Frontend: sidebar (users + conversations)
**Status:** pending

Create `Sidebar` module inside `app.js`. Renders into `#sidebar`:
- **Header**: app logo + dark mode toggle button + logout button
- **Search box** (`#user-search`): debounced 300 ms; on input call `Api.searchUsers(q)` and render results; empty query restores conversation list
- **User list section**: clickable rows showing avatar, username, online dot; clicking creates or opens DM conversation via `Api.createConversation([userId])`
- **Conversation list section**: rendered from `Api.getConversations()`; each row shows conversation name (or other participant username for DMs), last message preview, unread badge placeholder
- `refresh()` — re-fetch and re-render conversation list; call on new message received

---

### #19 · Frontend: chat panel (message list + input)
**Status:** pending

Create `ChatPanel` module inside `app.js`. Renders into `#conversation-panel`:
- **Panel header**: conversation name, participant count / online status, search-in-conversation icon
- **Message list** (`#message-list`): infinite-scroll upward (load older page on scroll-to-top); each message bubble shows sender avatar, username, timestamp, content; `[edited]` label if `edited_at` set; soft-deleted messages show `"[message deleted]"` in muted style; own messages right-aligned with context menu (Edit / Delete)
- **Typing indicator**: shown when `Socket.on("typing")` fires for this conversation; hidden after 3 s
- **Input bar**: auto-resize `<textarea>` (max 5 rows), emoji button (opens picker), file attachment button, AI suggest button, send button; `Enter` sends (Shift+Enter new line); `Ctrl+Enter` also sends
- `open(conversationId)` — fetch first page of messages, render, scroll to bottom, mark active in sidebar

---

### #20 · Frontend: emoji picker
**Status:** pending

Create `EmojiPicker` module inside `app.js`. Implement a lightweight inline picker (no external lib):
- Hardcode ~120 commonly used emoji grouped into 6 categories (smileys, gestures, objects, nature, food, symbols)
- Render as a positioned popover above the input bar, toggled by the emoji button
- Clicking an emoji inserts it at cursor position in the textarea
- Filter input inside picker for search
- Close on outside click or Escape key

---

### #21 · Frontend: image upload + inline display
**Status:** pending

Add to `ChatPanel`:
- File attachment button opens `<input type="file">` accepting `image/*`; max 5 MB enforced client-side (show error toast if exceeded)
- On file select, call `Api.uploadFile(file)` → receive `{ url }`; then call `Api.sendMessage(conversationId, url, "image")`
- Messages with `type === "image"` render as `<img>` thumbnails (max 240 px wide) instead of text; clicking opens full-size in a lightbox overlay
- Profile avatar upload in a settings modal reachable from the header username dropdown

---

### #22 · Frontend: AI suggestion UI
**Status:** pending

Add AI suggestion UX to the input bar:
- Suggestion button (✨ icon) calls `Api.getAISuggestion(conversationId, currentInputValue)`; shows loading spinner inside button
- On response, render suggestion as a ghost-text overlay inside the textarea (grey, italic); pressing Tab or clicking the suggestion replaces textarea content with the suggestion
- Pressing Escape or typing dismisses the ghost text
- If backend returns empty suggestion (no API key), show a brief toast "AI suggestions not configured" and disable the button for the session

---

## Integration + Docs (Tasks 23–24)

### #23 · Integration: install deps + smoke test
**Status:** pending

1. `cd backend && pip install -r requirements.txt`
2. `uvicorn main:app --reload --port 8000`; verify `GET /health` returns `{ "status": "ok" }`
3. Open `http://localhost:8000/docs`; test all endpoints via Swagger:
   - Register two users, login as each, verify JWT returned
   - Create a DM conversation between them
   - Send messages, verify history, edit one, delete one
   - Search messages for a keyword
   - Confirm `GET /api/messages` returns 401 without token
4. Serve `frontend/` on port 5500; open in browser, run through the full UI flow:
   - Register → auto-login → see user list → open DM → send message → observe WebSocket delivery
   - Toggle dark/light mode; verify preference persists on reload
   - Upload a profile picture; verify it appears in message list
   - Trigger AI suggestion (if key set); verify ghost text appears

---

### #24 · README.md
**Status:** pending

Create `README.md` at project root with:

```
# ChatFlow

Real-time chat app built with FastAPI + Vanilla JS.

## Features
[full list from PRD §3]

## Tech Stack
[from PRD §13]

## How to Run Locally
[from PRD §15]

## API Docs
http://localhost:8000/docs

## Live Website
[placeholder — fill in after deployment]

## Demo Video
[placeholder — fill in after recording]

## Screenshots
[add screenshots after UI is complete]
```

Include a `## Project Structure` section mirroring PRD §12. Include a `## Environment Variables` table mirroring PRD §14.

---

## Summary

| Group | Tasks | Count |
|-------|-------|-------|
| Backend scaffolding | #1 – #3 | 3 |
| Backend auth & schemas | #4 – #6 | 3 |
| Backend users & conversations | #7 – #8 | 2 |
| Backend messages & WebSocket | #9 – #10 | 2 |
| Backend AI & entry point | #11 – #12 | 2 |
| Frontend scaffolding | #13 – #14 | 2 |
| Frontend auth & API client | #15 – #16 | 2 |
| Frontend WebSocket & sidebar | #17 – #18 | 2 |
| Frontend chat panel & emoji | #19 – #20 | 2 |
| Frontend upload & AI UI | #21 – #22 | 2 |
| Integration & docs | #23 – #24 | 2 |
| **Total** | | **24** |
