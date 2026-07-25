# AI Chatbot Assistant

A working full-stack AI chat application: FastAPI + MongoDB backend,
React + Vite + Tailwind frontend, JWT auth, and streaming AI responses.

This is a **real, runnable core** — not the entire wishlist of features
(voice, admin dashboard, 10+ search integrations, every AI provider, etc.).
It's built so those pieces can be added one at a time without restructuring
anything. See "What's included" and "Extending this" below.

---

## What's included (fully working)

- **Auth**: register/login with JWT, bcrypt password hashing
- **Chat CRUD**: create, rename, pin, delete, list chats
- **Multi-turn memory**: full conversation history sent to the model each turn
- **Streaming responses**: Server-Sent Events from FastAPI → live-typed in the UI
- **Markdown + syntax-highlighted code blocks** in assistant replies
- **Copy message**, **search conversations**, **dark/light mode**
- **Modern UI**: glassmorphism, gradients, Framer Motion animations, responsive layout
- **MongoDB models**: users, chats, messages, with proper indexes
- **Rate limiting** (slowapi), **CORS**, **env-based secrets**, **Dockerized**

## What's stubbed (clear extension points, not implemented)

- Additional AI providers (Claude, Gemini, Ollama, HuggingFace) — see
  `backend/app/services/ai_service.py`, which already routes by model name;
  add a `_stream_anthropic`, `_stream_gemini`, etc. function following the
  same pattern as `_stream_openai`.
- Google/GitHub OAuth login (JWT auth is real; social login needs OAuth app
  registration with each provider, which requires your own client IDs/secrets)
- File upload & document Q&A (PDF/DOCX/CSV/image analysis)
- Voice (speech-to-text / text-to-speech)
- Admin dashboard / analytics
- Search integrations (Wikipedia, arXiv, GitHub, weather, news, maps)
- Redis caching, virtual scrolling for very long chat histories

Each of these is a self-contained feature — happy to build any of them
next as a proper working slice.

---

## Project structure

```
ai-chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, rate limiting, lifespan
│   │   ├── config.py          # env-based settings
│   │   ├── database.py        # MongoDB (Motor) connection + indexes
│   │   ├── models/            # Pydantic schemas
│   │   ├── routers/           # auth.py, chat.py, deps.py
│   │   ├── services/          # auth_service.py, ai_service.py
│   │   └── utils/security.py  # password hashing + JWT
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # Sidebar, ChatWindow, MessageBubble, InputBox
│   │   ├── pages/              # Login, Register, Chat
│   │   ├── context/AuthContext.jsx
│   │   ├── api/axios.js
│   │   ├── App.jsx / main.jsx / index.css
│   ├── package.json
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Local development (without Docker)

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install "bcrypt==4.0.1"
cp .env.example .env
# Edit .env — set SECRET_KEY, MONGO_URI, and OPENAI_API_KEY (at minimum)
uvicorn app.main:app --reload --port 8000
```

Requires a MongoDB instance running locally (or a MongoDB Atlas URI in `.env`).
No Mongo locally? `docker run -d -p 27017:27017 mongo:7`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. Vite proxies `/api` calls to `http://localhost:8000`.

---

## Running with Docker Compose (backend + frontend + MongoDB together)

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with real values (SECRET_KEY, OPENAI_API_KEY, etc.)
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs

---

## Environment variables (backend/.env)

| Variable | Required | Notes |
|---|---|---|
| `SECRET_KEY` | Yes | Long random string, used to sign JWTs |
| `MONGO_URI` | Yes | e.g. `mongodb://localhost:27017` or Atlas connection string |
| `OPENAI_API_KEY` | For AI replies | Without it, the app runs but responses will say no provider is configured |
| `FRONTEND_ORIGIN` | Yes | For CORS, e.g. `http://localhost:5173` |
| `RATE_LIMIT_PER_MINUTE` | No | Defaults to 30 requests/min per IP |

---

## API overview

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account, returns JWT |
| POST | `/api/auth/login` | Login, returns JWT |
| GET | `/api/auth/me` | Current user profile |
| GET | `/api/chats` | List chats (pinned first, most recent first) |
| POST | `/api/chats` | Create a new chat |
| PATCH | `/api/chats/{id}` | Rename a chat |
| PATCH | `/api/chats/{id}/pin` | Toggle pin |
| DELETE | `/api/chats/{id}` | Delete a chat + its messages |
| GET | `/api/chats/{id}/messages` | List messages in a chat |
| POST | `/api/chats/{id}/messages` | Send a message, streams back the AI reply (SSE) |

Full interactive docs at `/docs` once the backend is running (FastAPI's
auto-generated Swagger UI).

---

## Deployment notes

- **Backend** → Render or Railway: point them at `backend/`, set the same
  env vars as `.env.example`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Frontend** → Vercel: point at `frontend/`, framework preset "Vite",
  set `VITE_API_BASE_URL` to your deployed backend URL and update
  `src/api/axios.js`'s `baseURL` accordingly (currently uses a relative
  `/api` path + Vite's dev proxy, which only works locally)
- **Database** → MongoDB Atlas: create a free cluster, whitelist your
  backend host's IP (or `0.0.0.0/0` for simplicity), use the connection
  string as `MONGO_URI`

---

## Security notes already in place

- Passwords hashed with bcrypt (never stored in plaintext)
- JWT-based auth, tokens expire (`ACCESS_TOKEN_EXPIRE_MINUTES`)
- CORS locked to `FRONTEND_ORIGIN`
- Rate limiting on all endpoints (slowapi)
- Pydantic validation on every request body
- MongoDB queries always scoped to the authenticated user's `user_id`
  (no cross-user data leakage)
