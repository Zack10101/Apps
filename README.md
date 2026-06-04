# InstaAutomate — Instagram Comment-to-DM Automation

A self-hosted, ManyChat-style tool that automatically replies to Instagram comments **and** sends a private DM when a commenter uses a trigger keyword. Built with FastAPI, SQLite, and the official Instagram Graph API — no unofficial libraries.

---

## How It Works

1. A user comments "send me the link" on your Instagram post.
2. Facebook sends a webhook event to this app.
3. The app checks whether the post and keyword match any active campaign.
4. If matched, it:
   - Posts a **public reply** to the comment.
   - Sends a **private DM** to the commenter.
5. The comment ID is recorded so it is never processed twice.

---

## Quick Start (Local)

```bash
git clone <this-repo>
cd insta-automate

cp .env.example .env
# Edit .env with your credentials (see setup guide below)

pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000/dashboard to access the dashboard.

---

## Full Instagram API Setup Guide

### Step 1 — Convert to a Business or Creator Account

Instagram's Graph API only works with **Business** or **Creator** accounts.

1. Open the Instagram app → Profile → Menu → Settings → Account.
2. Tap **Switch to Professional Account** → choose **Business** or **Creator**.
3. Connect your Instagram account to a **Facebook Page** (required for API access).

---

### Step 2 — Create a Facebook Developer App

1. Go to https://developers.facebook.com and log in.
2. Click **My Apps** → **Create App**.
3. Choose **Business** as the app type → give it a name → click **Create App**.
4. In the dashboard, click **Add Product** and find **Instagram Graph API** → click **Set Up**.

---

### Step 3 — Add Required Permissions

In your app's left sidebar:

1. Go to **App Review → Permissions and Features**.
2. Request the following permissions:
   - `instagram_manage_comments` — needed to reply to comments.
   - `instagram_manage_messages` — needed to send DMs.
3. For development/testing you can use these in **Development mode** (your own account only). For production, submit for App Review.

---

### Step 4 — Generate a Long-Lived User Access Token

Short-lived tokens expire in 1 hour. You need a **long-lived** token (valid 60 days).

#### 4a. Get a short-lived token via Graph API Explorer

1. Go to https://developers.facebook.com/tools/explorer
2. Select your app from the dropdown.
3. Click **Generate Access Token** — log in and grant all requested permissions.
4. Copy the short-lived token shown.

#### 4b. Exchange for a long-lived token

```bash
curl "https://graph.facebook.com/oauth/access_token\
?grant_type=fb_exchange_token\
&client_id=YOUR_APP_ID\
&client_secret=YOUR_APP_SECRET\
&fb_exchange_token=YOUR_SHORT_LIVED_TOKEN"
```

The response contains `access_token` — your **60-day long-lived token**. Save it as `INSTAGRAM_ACCESS_TOKEN` in `.env`.

#### 4c. Refreshing the token before expiry

Call the exchange endpoint again using your current long-lived token as the `fb_exchange_token`. Each call resets the 60-day clock. Run this every ~45 days.

```bash
curl "https://graph.facebook.com/oauth/access_token\
?grant_type=fb_exchange_token\
&client_id=YOUR_APP_ID\
&client_secret=YOUR_APP_SECRET\
&fb_exchange_token=YOUR_CURRENT_LONG_LIVED_TOKEN"
```

---

### Step 5 — Find Your Page ID and Instagram Business Account ID

```bash
# Get your Pages list
curl "https://graph.facebook.com/me/accounts?access_token=YOUR_TOKEN"

# Get your Instagram Business Account ID
curl "https://graph.facebook.com/YOUR_PAGE_ID?fields=instagram_business_account&access_token=YOUR_TOKEN"
```

Save both IDs in `.env`.

---

### Step 6 — Configure the Webhook

1. In your Facebook Developer App sidebar go to **Webhooks** → **Add Subscription** → choose **Instagram**.
2. Set:
   - **Callback URL**: `https://your-deployed-domain.com/webhook/instagram`
   - **Verify Token**: the value you chose for `WEBHOOK_VERIFY_TOKEN` in `.env`
3. Click **Verify and Save** — the app responds to the challenge automatically.
4. Enable the `comments` subscribed field.

> During development, use ngrok to expose your local server:
> ```bash
> ngrok http 8000
> # Use the HTTPS ngrok URL as your Callback URL
> ```

---

### Step 7 — Find a Post ID

```bash
curl "https://graph.facebook.com/YOUR_IG_ACCOUNT_ID/media\
?fields=id,caption,media_type,timestamp\
&access_token=YOUR_TOKEN"
```

Copy the `id` of the post you want to track and paste it into the **New Campaign** form.

---

## Environment Variables

Copy `.env.example` to `.env` and fill in all values:

| Variable | Description |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | Long-lived User Access Token (60-day, refreshable) |
| `INSTAGRAM_BUSINESS_ACCOUNT_ID` | Your IG Business Account ID (from Step 5) |
| `FACEBOOK_APP_SECRET` | App Secret from Facebook Developer App → Settings → Basic |
| `WEBHOOK_VERIFY_TOKEN` | A random secret you choose — must match what you enter in Facebook's Webhook setup |
| `DATABASE_URL` | SQLite by default (`sqlite:///./app.db`). Use `postgresql://...` for production |

---

## Dashboard

| URL | Purpose |
|---|---|
| `/` | Landing page |
| `/dashboard` | Campaign manager + settings |
| `/health` | Health check (`{"status": "ok"}`) |
| `/api/...` | JSON REST API |
| `/webhook/instagram` | Facebook webhook (GET challenge + POST events) |

---

## API Reference

**Config**
- `GET /api/config` — get saved credentials
- `POST /api/config` — save credentials

**Campaigns**
- `GET /api/campaigns` — list all
- `POST /api/campaigns` — create
- `GET /api/campaigns/{id}` — get one
- `PATCH /api/campaigns/{id}` — update
- `DELETE /api/campaigns/{id}` — delete
- `POST /api/campaigns/{id}/toggle` — toggle active/inactive

**Utilities**
- `GET /api/post-preview?post_id=...` — fetch post thumbnail + caption
- `GET /api/stats` — campaign and comment counts

---

## Deployment

### Railway

1. Push this repo to GitHub.
2. Go to https://railway.app → New Project → Deploy from GitHub.
3. Add env vars in Railway's variable editor.
4. `railway.toml` is read automatically.

### Render

1. Push this repo to GitHub.
2. Go to https://render.com → New Web Service → connect repo.
3. `render.yaml` is read automatically.
4. Add env vars in Render's dashboard.

### Docker

```bash
docker build -t insta-automate .
docker run -p 8000:8000 --env-file .env insta-automate
```

---

## Important Limitations

### DM Permissions

> **The Instagram user must have previously messaged your Business account**, OR your app must have `instagram_manage_messages` approved for **Send Message to Anyone**.

To apply for unrestricted DM access:
1. Facebook Developer App → **App Review → Permissions and Features**.
2. Find `instagram_manage_messages` → **Request Advanced Access**.
3. Complete business verification + use-case description.
4. Approval typically takes 1–4 weeks.

Until approved, public comment replies still work — only DMs are restricted to users who messaged you first.

### Rate Limits

The Graph API enforces rate limits. This app retries with exponential backoff (2s → 4s → 8s) and logs all API responses.

### Official API Only

This tool uses **only** the official Instagram Graph API. No Selenium, no headless browsers, no instagrapi. Unofficial methods violate Instagram's Terms of Service and risk account bans.

---

## Project Structure

```
├── main.py              # FastAPI entry point
├── instagram.py         # Graph API client (reply, DM, post details)
├── models.py            # SQLAlchemy models
├── database.py          # DB engine + session factory
├── routes/
│   ├── webhook.py       # Webhook challenge + event handling
│   ├── dashboard.py     # HTML routes
│   └── api.py           # JSON REST API
├── static/
│   ├── style.css
│   ├── app.js
│   └── dashboard.js
├── templates/
│   ├── base.html
│   ├── index.html
│   └── dashboard.html
├── .env.example
├── Dockerfile
├── railway.toml
├── render.yaml
└── requirements.txt
```
