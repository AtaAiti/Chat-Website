# ChatFlow

Real-time chat application built with **FastAPI** + **Vanilla JavaScript**.

## Features

### Core Features (Required)
- ✅ User registration with email, username, and bcrypt-hashed passwords
- ✅ User search and discovery with online status
- ✅ Paginated user list with online indicators
- ✅ Send and receive messages via REST API + WebSocket
- ✅ Full chat history with pagination (50 messages per page)
- ✅ Full-text search across messages
- ✅ Message filtering by user and conversation
- ✅ Single-page application with no build step
- ✅ Auto-resizing textarea input
- ✅ User list and search in left sidebar
- ✅ Chat window with auto-scroll
- ✅ Dark mode by default with CSS custom properties

### Additional Features (v1)
- ✅ Dark/Light mode toggle with persistent preference
- ✅ Inline emoji picker with search (120+ emojis)
- ✅ Real-time typing indicators (3s timeout)
- ✅ Online/offline presence indicators
- ✅ Delete messages (soft-delete, hidden in UI)
- ✅ Edit messages with `[edited]` timestamp
- ✅ AI-powered message suggestions (OpenAI integration, graceful fallback)
- ✅ Responsive design (mobile-friendly, 640px breakpoint)
- ✅ Profile picture upload with static file serving
- ✅ Complete documentation and setup guide

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Vanilla HTML5 + CSS3 (custom properties) + JavaScript (ES6 modules) |
| **Backend** | Python 3.11–3.13 |
| **Web Framework** | FastAPI 0.115+ |
| **Database ORM** | SQLAlchemy 2.0+ (async) |
| **Database** | SQLite (development) / PostgreSQL (production) |
| **Authentication** | JWT (HS256, python-jose) |
| **Password Hashing** | bcrypt (pyca/bcrypt) |
| **Real-time** | WebSocket (Starlette/FastAPI native) |
| **AI** | OpenAI Python SDK (optional) |

## How to Run Locally

### Prerequisites
- Python 3.11–3.13
- pip (Python package manager)
- A terminal/command line

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn main:app --reload --port 8000
```

The backend will start on `http://localhost:8000`. API documentation is available at `http://localhost:8000/docs` (Swagger UI).

### Frontend Setup

```bash
# In a new terminal, navigate to frontend directory
cd frontend

# Start a simple HTTP server on port 5500
python -m http.server 5500

# Or use any other HTTP server (Live Server in VS Code, etc.)
```

Open `http://localhost:5500` in your browser.

## API Documentation

Full interactive API documentation is available at:
**`http://localhost:8000/docs`** (Swagger UI)

All endpoints require JWT authentication (except `/api/auth/register` and `/api/auth/login`).

### Key Endpoints

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/auth/register` | — | Register new user |
| POST | `/api/auth/login` | — | Login with email or username |
| GET | `/api/auth/me` | ✅ | Get current user profile |
| GET | `/api/users` | ✅ | List all users (paginated) |
| GET | `/api/users/search?q=` | ✅ | Search users by username/email |
| PATCH | `/api/users/{id}` | ✅ | Update profile |
| POST | `/api/users/{id}/avatar` | ✅ | Upload profile picture |
| GET | `/api/conversations` | ✅ | List user's conversations |
| POST | `/api/conversations` | ✅ | Create new conversation |
| GET | `/api/messages` | ✅ | Get messages from conversation |
| POST | `/api/messages` | ✅ | Send message (broadcasts via WebSocket) |
| PATCH | `/api/messages/{id}` | ✅ | Edit message |
| DELETE | `/api/messages/{id}` | ✅ | Delete message (soft-delete) |
| GET | `/api/messages/search?q=` | ✅ | Search messages |
| POST | `/api/ai/suggest` | ✅ | Get AI message suggestion |
| WS | `/ws?token=` | ✅ | WebSocket for real-time messaging |

## Project Structure

```
Chat Website/
├── backend/                     # Python FastAPI backend
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Environment configuration
│   ├── database.py             # SQLAlchemy setup
│   ├── models.py               # ORM models (User, Message, Conversation)
│   ├── schemas.py              # Pydantic request/response schemas
│   ├── auth.py                 # JWT and password helpers
│   ├── websocket_manager.py    # WebSocket connection management
│   ├── routers/                # API route handlers
│   │   ├── auth.py            # Authentication endpoints
│   │   ├── users.py           # User management
│   │   ├── conversations.py   # Conversation management
│   │   ├── messages.py        # Message operations
│   │   └── ai.py              # AI suggestions
│   ├── requirements.txt         # Python dependencies
│   └── .env                    # Environment variables
│
├── frontend/                    # Vanilla JS frontend
│   ├── index.html              # Single HTML file
│   ├── style.css               # CSS with design tokens
│   └── app.js                  # JavaScript modules (Auth, Api, Socket, etc.)
│
├── uploads/                     # User-uploaded files (git-ignored)
│   └── avatars/               # Profile pictures
│
├── docs/                        # Documentation
│   ├── PRD.md                  # Full product requirements
│   ├── PRD-SUMMARY.md          # Executive summary
│   └── TASKS.md                # Implementation task breakdown
│
├── .gitignore                   # Git ignore rules
├── README.md                    # This file
└── .git/                        # Git repository

```

## Environment Variables

All backend configuration is in `backend/.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./chatflow.db` | Database connection string |
| `JWT_SECRET` | `CHANGE_ME` | JWT signing secret (required in production) |
| `JWT_EXPIRE_DAYS` | `7` | JWT token expiration in days |
| `ALLOWED_ORIGINS` | `http://localhost:5500,http://127.0.0.1:5500` | Comma-separated CORS origins for frontend |
| `OPENAI_API_KEY` | (empty) | OpenAI API key for AI suggestions (optional) |
| `PORT` | `8000` | Backend server port |

### Production Setup

For production deployment, update `backend/.env`:
```
NODE_ENV=production
JWT_SECRET=<your-secure-secret>
DATABASE_URL=postgresql://user:pass@host/dbname
ALLOWED_ORIGINS=https://yourdomain.com
OPENAI_API_KEY=<your-openai-key>
PORT=8000
```

The backend will refuse to start in production if `JWT_SECRET` is not changed from the default.

## Data Models

### User
- `id`: Unique identifier
- `email`: Email address (unique)
- `username`: Display name (unique)
- `password_hash`: bcrypt-hashed password
- `bio`: Optional biography
- `avatar_url`: Optional profile picture URL
- `is_online`: Online status
- `created_at`: Account creation timestamp

### Conversation
- `id`: Unique identifier
- `name`: Optional conversation name (null = DM)
- `created_at`: Conversation creation timestamp

### Message
- `id`: Unique identifier
- `conversation_id`: Parent conversation
- `sender_id`: Message author
- `content`: Message text or image URL
- `type`: `text` or `image`
- `is_deleted`: Soft-delete flag
- `edited_at`: Edit timestamp (null if unedited)
- `created_at`: Message creation timestamp

## Live Website

Coming soon...

## Demo Video

Coming soon...

## Screenshots

Coming soon...

---

## Development Notes

### No Build Step
The frontend is a single HTML file with vanilla JavaScript. No bundler, transpiler, or build process required. It runs directly in the browser using ES6 modules.

### Zero-Config Backend
The backend starts with a single `uvicorn` command. SQLite is used by default for instant setup, with easy migration to PostgreSQL via the `DATABASE_URL` env var.

### Real-time WebSocket
Messages are broadcast to connected clients in real-time via authenticated WebSocket connections. The backend maintains an in-process connection registry.

## Compatibility Notes

### Python 3.13 Support
This project is fully compatible with Python 3.11–3.13. The codebase has been updated to address Python 3.13 breaking changes:

- **datetime.utcnow() removal**: Migrated to `datetime.now(timezone.utc)` (Python 3.13 removes utcnow)
- **SQLAlchemy updates**: Uses SQLAlchemy 2.0+ with removed `future=True` parameter
- **FastAPI updates**: FastAPI 0.115+ with corrected import paths (HTTPAuthorizationCredentials)
- **Email validation**: Added `email-validator` dependency for Pydantic v2 EmailStr support

If running on Python 3.13, ensure all dependencies are up-to-date by running:
```bash
pip install -r requirements.txt
```

### Graceful Degradation
If `OPENAI_API_KEY` is not set, AI suggestions gracefully return empty without errors. The UI disables the suggestion button and shows a helpful message.

### Soft-Delete Messaging
Messages are soft-deleted (marked as deleted, not removed from database) to preserve conversation history and audit trails.

---

## Troubleshooting

### Backend fails to start
- Ensure Python 3.11+ is installed: `python --version`
- Verify all dependencies: `pip install -r backend/requirements.txt`
- Check that port 8000 is not in use: Windows: `netstat -ano | findstr :8000` or macOS/Linux: `lsof -i :8000`

### Frontend can't connect to backend
- Ensure backend is running on port 8000
- Check CORS origins in `backend/.env` (for local dev use `http://localhost:5500,http://127.0.0.1:5500`)
- Verify frontend is served on port 5500
- Check browser console for errors

### WebSocket connection fails
- Ensure WebSocket URL is correct: `ws://localhost:8000/ws?token=<token>`
- Verify JWT token is valid
- Check that `--reload` flag is used for local development

### AI suggestions not working
- Set `OPENAI_API_KEY` in `backend/.env`
- Verify API key is valid (create one at https://platform.openai.com/api-keys)
- Check backend logs for OpenAI errors

---

## License

See LICENSE file for details.

---

**ChatFlow v1.0** - Built with ❤️ for real-time communication.
