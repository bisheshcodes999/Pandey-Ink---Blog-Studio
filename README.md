# PandeyInk — Blog Studio

A local, multi-agent blog-writing studio. Give it a topic and it researches, plans, drafts, fact-checks, illustrates and repurposes a full blog post — running on your own machine through [Ollama](https://ollama.com) and local Stable Diffusion, with no API billing required.

- **React web app** with user accounts: sign up, write posts, and find everything you've written in **My Blogs**.
- **Live progress** while it works: each pipeline step, the sources it found, the outline, and the draft streaming in section by section.
- **Improve an existing draft**: upload a `.md`, `.txt` or `.docx` file and say what to change.
- **Export** as Markdown, Word, or a zip with images; or copy as Markdown/HTML.

Built with [LangGraph](https://github.com/langchain-ai/langgraph) (agents), [FastAPI](https://fastapi.tiangolo.com) (API), [React](https://react.dev) + [Vite](https://vitejs.dev) (web app) and SQLite (accounts and saved posts). The original [Streamlit](https://streamlit.io) UI still works too.

---

## Quick start (Windows)

You need **Python 3.10+**, **Node.js 18+** and **[Ollama](https://ollama.com)**.

**1. Pull the model** (once):

```powershell
ollama pull qwen3:8b
```

**2. Install the Python packages** (from the project root):

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

**3. Install the web app's packages** (once):

```powershell
npm --prefix frontend install
```

**4. Create your `.env`** and fill in what you need (a blank one works; add `TAVILY_API_KEY` for web research):

```powershell
Copy-Item .env.example .env
```

**5. Run it** — three things at once, each in its own terminal:

| Terminal | Command | What it is |
|---|---|---|
| 1 | `ollama serve` *(skip if the Ollama app is already in your tray)* | the local LLM |
| 2 | `.\venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000` | the API (creates the database on first start) |
| 3 | `npm --prefix frontend run dev` | the web app |

Then open **http://localhost:5173**, choose **Create an account**, and write your first post.

> On macOS/Linux use `venv/bin/python` instead of `.\venv\Scripts\python.exe`.

The first run with images turned on downloads the local image model (one time) from Hugging Face. Turn **Include images** off in the settings panel for faster runs.

### Better, faster images on an NVIDIA GPU

`pip install -r requirements.txt` installs the **CPU** build of PyTorch, so images use the small `sd-turbo` model on the CPU. With an NVIDIA GPU (8 GB+), install the CUDA build and switch to SDXL-Turbo:

```powershell
.env\Scripts\python.exe -m pip install --force-reinstall --no-deps --index-url https://download.pytorch.org/whl/cu130 torch torchvision
```

Then add to `.env`:

```
LOCAL_IMAGE_MODEL=stabilityai/sdxl-turbo
LOCAL_IMAGE_CACHE_DIR=D:\pandeyink\hf-models
```

The app detects the GPU automatically. Before generating images it unloads Ollama's model from video memory (`LOCAL_IMAGE_UNLOAD_OLLAMA=1`); Ollama reloads it on the next text step.

---

## How it works

```
router → (research?) → orchestrator → [worker, worker, ...] → reducer
```

`reducer` is itself a subgraph:

```
merge_content → fact_check → critic → decide_images → generate_and_place_images → repurpose
```

| Stage | What it does |
|---|---|
| **Router** | Classifies the topic as closed_book (evergreen), hybrid, or open_book (news/volatile), and writes search queries if research is needed. |
| **Research** | Runs Tavily searches and normalises results into sources; falls back to closed_book if nothing useful comes back. |
| **Orchestrator** | Builds the outline — title, audience, tone, structure, and a section list with word targets — using your format, length, tone, audience and citation settings. |
| **Workers** | Drafts every section in parallel, each with only the context it needs. |
| **Merge** | Stitches sections back together in outline order. |
| **Fact-check** | Flags claims the sources don't clearly support. |
| **Critic** | An adversarial pass for overgeneralisations, logical gaps and weak evidence — runs even with no sources. |
| **Images** | Picks the sections that deserve an illustration, generates them locally (Stable Diffusion, CPU) and places each one under its section's heading. |
| **Repurpose** | Turns the finished post into a Twitter/X thread, a LinkedIn post and a newsletter blurb. |

### Architecture

```
React app (frontend/, port 5173)
   │  /api/...  (Vite dev proxy, same-origin, HttpOnly session cookie)
   ▼
FastAPI (api/, port 8000) ──► SQLite: users, sessions, blogs (pandeyink.db)
   │
   ▼
pipeline.py ──► LangGraph pipeline (backend/) ──► Ollama / hosted LLM, Tavily, Stable Diffusion
```

Generation runs on a background thread per job; progress reaches the browser over Server-Sent Events. Each run executes the graph exactly once — the final post comes from the same streamed run that drives the progress view.

---

## Accounts and saved posts

- **Sign up** with name, email and password. Emails are unique (case-insensitive); passwords need at least 8 characters.
- **Passwords** are hashed with **Argon2id**; plain-text passwords are never stored.
- **Sessions** are random server-side tokens in an **HttpOnly, SameSite=Lax** cookie, so JavaScript can't read them. Only a SHA-256 of each token is stored. **Sign out** deletes the session on the server, so the cookie stops working immediately. Sessions last 14 days by default.
- **Forgot password?** on the sign-in page emails a link to choose a new password (see [Password reset emails](#password-reset-emails)). The link works once, for 30 minutes, and only the newest one is valid. Changing the password signs you out on every device. The reply never says whether an email has an account.
- **Every generated or improved post is saved automatically** to your account and listed under **My Blogs**, newest first. Open one to read or export it again.
- **Privacy:** every API query is filtered by the signed-in user. Another user's post, job or download link returns *404 Not Found*.
- **Hardening:** repeated failed sign-ins are throttled (5 per 15 minutes per email and IP), state-changing requests from unknown origins are rejected, and API responses are sent with `Cache-Control: no-store`.

### Database

SQLite by default (`pandeyink.db` in the project root, gitignored). The schema is managed by [Alembic](https://alembic.sqlalchemy.org) and **migrations run automatically when the API starts**.

| Table | Columns |
|---|---|
| `users` | id, name, email (unique), password_hash, created_at, updated_at |
| `auth_sessions` | id, user_id → users, token_hash (unique), created_at, expires_at, user_agent |
| `password_reset_tokens` | id, user_id → users, token_hash (unique), created_at, expires_at, used_at |
| `blogs` | id, user_id → users, title, topic, content (Markdown), kind (`generate` \| `revise`), sources_json, word_count, created_at |

Deleting a user deletes their sessions, reset links and blogs. To use PostgreSQL instead, set `DATABASE_URL` — no code changes.

Run or create migrations by hand:

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
.\venv\Scripts\python.exe -m alembic revision --autogenerate -m "describe the change"
```

### Password reset emails

With no SMTP settings, nothing is sent: the API prints the email, link included, in its console, so you can test the flow locally. To send real emails, add an SMTP account to `.env` and restart the API.

**Gmail:**

1. Turn on **2-Step Verification** for the Google account.
2. Create an **App Password** at <https://myaccount.google.com/apppasswords>. Google rejects your normal password over SMTP.
3. Add to `.env`:

```env
APP_BASE_URL=http://localhost:5173
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_USERNAME=you@gmail.com
SMTP_PASSWORD=the16charapppassword
SMTP_FROM_NAME=PandeyInk
```

**Any other provider** (Outlook, Zoho, SendGrid, Mailgun, Amazon SES, Brevo…): use its SMTP host, port and credentials. Use `SMTP_SECURITY=ssl` for port 465. A transactional service is better than a personal Gmail once real users sign up, since Gmail caps daily sends.

`APP_BASE_URL` must be the address users open the app at, because the emailed link points there.

---

## Configuration

All settings come from environment variables (or `.env`); see [`.env.example`](.env.example). Nothing is required for local use.

| Variable | Default | Purpose |
|---|---|---|
| `TAVILY_API_KEY` | — | Web research. Without it, posts use the model's own knowledge. |
| `LLM_PROVIDER` | `ollama` | `ollama` (local) or `hosted` (OpenAI-compatible API). |
| `OLLAMA_MODEL` | `qwen3:8b` | Local model; must be pulled first. |
| `OLLAMA_REASONING` / `OLLAMA_NUM_CTX` / `OLLAMA_KEEP_ALIVE` | `false` / `8192` / `30m` | Ollama speed and memory tuning. |
| `HOSTED_MODEL` / `HOSTED_BASE_URL` / `HOSTED_API_KEY` | `deepseek-chat` / DeepSeek / — | Used when `LLM_PROVIDER=hosted`. |
| `DEFAULT_INCLUDE_IMAGES` | `1` | Whether "Include images" starts on. |
| `LOCAL_IMAGE_MODEL` / `LOCAL_IMAGE_SIZE` | `stabilityai/sd-turbo` / `512` | Local image model. Use `stabilityai/sdxl-turbo` on an NVIDIA GPU. |
| `LOCAL_IMAGE_CACHE_DIR` | Hugging Face default | Where image-model weights are stored (models are 2–7 GB). |
| `LOCAL_IMAGE_UNLOAD_OLLAMA` | `1` | Unload Ollama's model from the GPU before images, so both fit. |
| `MAX_RUNS_PER_DAY` | `0` | Daily generation cap (0 = unlimited). |
| `DATABASE_URL` | SQLite in project root | Accounts and saved posts. |
| `SESSION_COOKIE_SECURE` | `false` | **Set `true` in production** (requires HTTPS). |
| `SESSION_TTL_DAYS` | `14` | How long a sign-in lasts. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Frontend origins allowed to call the API. |
| `LOGIN_MAX_FAILURES` / `LOGIN_WINDOW_SECONDS` | `5` / `900` | Sign-in throttle. |
| `APP_BASE_URL` | `http://localhost:5173` | Frontend address used in password reset links. |
| `PASSWORD_RESET_TTL_MINUTES` | `30` | How long a reset link works. |
| `RESET_MAX_REQUESTS` / `RESET_WINDOW_SECONDS` | `3` / `900` | Reset-email throttle per email and IP. |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_SECURITY` | — / `587` / `starttls` | Mail server. Blank host = print emails to the console. |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | — | Mail login (a Gmail App Password for Gmail). |
| `SMTP_FROM` / `SMTP_FROM_NAME` | username / `PandeyInk` | Sender shown on emails. |
| `VITE_API_BASE_URL` *(frontend/.env)* | — | API origin for a production build; leave unset in dev. |

---

## Project structure

```
api/                    FastAPI layer for the React app
  main.py               app, middleware, router wiring; runs migrations on startup
  settings.py           env-driven DB/auth settings
  db.py, models.py      SQLAlchemy engine and models (users, sessions, reset links, blogs)
  auth.py               Argon2id hashing, sessions, current_user dependency, throttle
  routes_auth.py        /api/auth: signup, login, logout, me
  routes_password.py    /api/auth: forgot-password, reset-password
  mailer.py             SMTP email (or console output when SMTP isn't set)
  routes_blogs.py       /api/blogs: My Blogs list and reopen
  routes_generate.py    /api/generate: start, SSE stream, result
  routes_downloads.py   Markdown / Word / zip exports
  routes_library.py     /api/revise: improve an uploaded draft
  job_manager.py        background generation jobs (owner-scoped)
  blog_store.py         saves finished posts to the database
migrations/             Alembic migrations
frontend/               React + Vite web app
  src/pages/            Home (studio), Sign in, Sign up, Forgot/Reset password, My Blogs, Account
  src/components/       layout, forms, progress, article view, auth
  src/context/          app, auth and toast state
backend/                LangGraph pipeline
  config.py             tunable constants and option → prompt maps
  graph.py, state.py    builds the pipeline; shared state
  schemas.py            Pydantic schemas for structured LLM output
  llm_client.py         Ollama / hosted client
  local_image_gen.py    local Stable Diffusion (sd-turbo)
  revise.py             "improve my draft" call
  nodes/                router, research, orchestrator, worker
  reducer/              merge, fact_check, critic, images, repurpose, formatting
pipeline.py             runs the graph once, with live progress callbacks
ui/, bwa_frontend.py    original Streamlit app
evals/                  quality evals for generation and revise (see evals/README.md)
tests/                  unit and API tests
```

---

## Testing

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

No model or network needed: the pipeline is stubbed. The suite covers image placement and post formatting, the single-run streaming pipeline, and the API end to end against a throwaway SQLite database (sign-up validation, duplicate emails, sign-in and throttling, logout revocation, protected endpoints, and that users can't see each other's posts).

Quality evals that call the real model live in [`evals/`](evals/README.md):

```powershell
.\venv\Scripts\python.exe -m evals.run_evals --suite all
```

---

## Original Streamlit UI

Still supported and runs alongside the React app (no accounts; it reads and writes `.md` files in the project folder):

```powershell
.\venv\Scripts\python.exe -m streamlit run bwa_frontend.py
```

Both UIs write each finished post to `<slug>.md` in the project root as well; the React app additionally saves it to the signed-in user's account.

---

## Deploying

Local use runs on Ollama and local Stable Diffusion, which typical hosting can't run. For a real deployment:

1. **Use a hosted LLM:** set `LLM_PROVIDER=hosted` plus `HOSTED_MODEL`, `HOSTED_BASE_URL` and `HOSTED_API_KEY` for any OpenAI-compatible API (DeepSeek, Groq, Together, Fireworks…). The pipeline relies on structured output, so check that your provider supports it.
2. **Turn off local images:** set `DEFAULT_INCLUDE_IMAGES=0` and leave out `torch`/`diffusers` if your host is short on RAM. Image generation fails gracefully with a visible note if someone re-enables it.
3. **Secure the accounts:** serve over **HTTPS**, set `SESSION_COOKIE_SECURE=true`, set `CORS_ORIGINS` and `APP_BASE_URL` to your frontend's real origin, and configure SMTP so reset emails go out. For more than a handful of simultaneous users, point `DATABASE_URL` at PostgreSQL.
4. **Build the frontend** with `npm --prefix frontend run build` and serve `frontend/dist/`; set `VITE_API_BASE_URL` if the API is on a different origin.
5. **Cap spending:** `MAX_RUNS_PER_DAY` is a courtesy limit; also set a hard spend cap on your provider's dashboard.

The API keeps running jobs in memory and throttles sign-ins and reset emails in memory, so run it as a **single worker process**, or move those to shared storage (e.g. Redis) first.

---

## Notes

- **Image licence:** `stabilityai/sd-turbo` ships under Stability AI's non-commercial research licence. Check it before using generated images commercially.
- **Not yet built:** password reset and email verification (the app doesn't send email).
- **Old posts:** `.md` files written before accounts existed aren't imported into anyone's My Blogs.
