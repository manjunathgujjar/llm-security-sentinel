# Deployment Guide

Two free-tier options are provided. Pick one.

---

## Option A — Vercel + Render (Recommended · 100% Free)

| Service | Provider | Cost |
|---|---|---|
| Frontend (Next.js) | Vercel | Free forever |
| Backend (FastAPI) | Render | Free (spins down after 15 min idle) |
| PostgreSQL | Render | Free (90-day limit, then recreate) |
| Redis | — | Not needed — in-memory events used |
| Attack runner | — | Not needed — in-process execution used |

### Step 1 — Push to GitHub

```bash
git add -A
git commit -m "Add deployment config"
git push
```

### Step 2 — Deploy backend on Render

1. Go to [render.com](https://render.com) → **New** → **Blueprint**
2. Connect your GitHub repo — Render will auto-detect `render.yaml`
3. Click **Apply** — two services and one database are created:
   - `sentinel-backend` (FastAPI)
   - `sentinel-vulnerable-target` (demo target)
   - `sentinel-db` (Postgres)
4. In the **sentinel-backend** service dashboard → **Environment**:
   - Copy the auto-generated `SENTINEL_API_KEY` value — you will need it
   - Note the service URL (e.g. `https://sentinel-backend.onrender.com`)
5. Wait for the first deploy to finish (2–4 minutes)
6. Verify: `curl https://sentinel-backend.onrender.com/health` → `{"status":"ok",...}`

### Step 3 — Deploy frontend on Vercel

1. Go to [vercel.com](https://vercel.com) → **Add New** → **Project**
2. Import your GitHub repo
3. Set **Root Directory** to `frontend`
4. Add these environment variables in the Vercel dashboard:

   | Variable | Value |
   |---|---|
   | `SENTINEL_BACKEND_BASE_URL` | `https://sentinel-backend.onrender.com` |
   | `SENTINEL_API_KEY` | *(the key you copied from Render)* |

5. Click **Deploy** — Vercel builds and deploys in ~1–2 minutes
6. Your frontend URL is shown: `https://your-app.vercel.app`

### Step 4 — Update CORS on Render

Back in the Render dashboard for `sentinel-backend`:
- Set `SENTINEL_ALLOWED_ORIGINS` = `https://your-app.vercel.app` (your actual Vercel URL)
- Trigger a redeploy (Manual Deploy → Deploy latest commit)

### Step 5 — Verify the full flow

1. Open `https://your-app.vercel.app`
2. Enter target URL: `https://sentinel-vulnerable-target.onrender.com/chat`
3. Runtime: **stub**
4. Start the assessment — you should see the full HITL → live feed → report flow

> **Cold start note:** Render free services spin down after 15 minutes of no traffic.
> The first request after idle takes ~30 seconds. This is normal and expected on the free tier.

---

## Option B — Docker Compose on a VPS (~$6/mo)

Best if you want persistent uptime and full control (Hetzner CX11, DigitalOcean Basic, Linode Nanode).

### Prerequisites

- A VPS running Ubuntu 22.04+
- Docker + Docker Compose installed
- A domain or the server's public IP

### Steps

```bash
# 1. SSH into your VPS
ssh root@YOUR_SERVER_IP

# 2. Clone the repo
git clone https://github.com/YOUR_USERNAME/llm-security-sentinel.git
cd llm-security-sentinel

# 3. Create your env file
cp .env.example .env
# Edit .env — at minimum set:
#   SENTINEL_API_KEY=your-secret-key
#   SENTINEL_ALLOWED_ORIGINS=http://YOUR_SERVER_IP:3000

# 4. Boot the full stack
docker compose up -d --build

# 5. Check services
docker compose ps
curl http://localhost:8000/health
```

Open `http://YOUR_SERVER_IP:3000` in your browser.

**With a domain + TLS (optional):**
```bash
# Install Caddy (auto-HTTPS)
apt install -y caddy

# Add to /etc/caddy/Caddyfile:
# sentinel.yourdomain.com {
#   reverse_proxy localhost:3000
# }
# api.sentinel.yourdomain.com {
#   reverse_proxy localhost:8000
# }

systemctl reload caddy
```

---

## Switching to Real Mode (Live LLM Attacks)

Once deployed, you can switch from stub to real LLM-backed attacks:

**On Render:**
1. Go to sentinel-backend → Environment
2. Set `SENTINEL_RUNTIME_MODE` = `real`
3. Add `OPENAI_API_KEY` = `sk-...`
4. Redeploy

**On VPS:**
```bash
# Edit .env
SENTINEL_RUNTIME_MODE=real
OPENAI_API_KEY=sk-...

# Restart backend
docker compose up -d backend
```

> Real mode uses `gpt-4o-mini` by default (~$0.01–0.05 per full assessment).
> Override with `SENTINEL_GENERATION_MODEL` and `SENTINEL_VERDICT_MODEL`.

---

## Environment Variables Reference

| Variable | Default | Description |
|---|---|---|
| `SENTINEL_API_KEY` | `change-me` | Required. Auth key for all API calls. |
| `SENTINEL_RUNTIME_MODE` | `stub` | `stub` = deterministic demo, `real` = live LLM |
| `SENTINEL_STORE_BACKEND` | `sqlite` | `sqlite` or `postgres` |
| `DATABASE_URL` | — | Postgres connection string (when using postgres) |
| `SENTINEL_EVENT_BACKEND` | `memory` | `memory` or `redis` |
| `REDIS_URL` | — | Redis connection string (when using redis) |
| `SENTINEL_EXECUTION_BACKEND` | `local` | `local` (in-process) or `remote_runner` |
| `SENTINEL_ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated allowed CORS origins |
| `SENTINEL_DAILY_ASSESSMENT_LIMIT` | `10` | Max assessments per API key per day |
| `OPENAI_API_KEY` | — | Required for real mode |
| `SENTINEL_GENERATION_MODEL` | `gpt-4o-mini` | LLM for generating attack variants |
| `SENTINEL_VERDICT_MODEL` | `gpt-4o-mini` | LLM for success/failure verdict |
| `LANGFUSE_PUBLIC_KEY` | — | Optional Langfuse tracing |
| `LANGFUSE_SECRET_KEY` | — | Optional Langfuse tracing |

---

## Local Development (Quick Recap)

```bash
# Backend
pip install -r backend/requirements.txt -r vulnerable_target/requirements.txt
uvicorn vulnerable_target.app:app --reload --port 9000
uvicorn backend.main:app --reload

# Frontend (new terminal)
cd frontend && npm install && npm run dev

# Open http://localhost:3000
# Use target URL: http://127.0.0.1:9000/chat, runtime: stub
```
