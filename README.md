# RxMentor

Pharmacist mentorship platform for Canadian pharmacists. Book 1:1 sessions with licensed OCP pharmacists who've transitioned into MSL, clinical, industry, academia, and more.

## Stack

- **Frontend** — Vanilla HTML/CSS/JS (single page app) served from `public/`
- **Backend** — Node.js + Express
- **Payments** — Stripe Checkout (CAD)
- **Scheduling** — Calendly inline widget

## Quick start

```bash
# 1. Install dependencies
npm install

# 2. Set up environment variables
cp .env.example .env
# Edit .env with your Stripe keys and BASE_URL

# 3. Run the dev server
npm run dev

# 4. Open http://localhost:3000
```

## Stripe setup

1. Create a [Stripe account](https://stripe.com)
2. Get your API keys from the [Stripe dashboard](https://dashboard.stripe.com/apikeys)
3. Add them to `.env`:
   ```
   STRIPE_SECRET_KEY=sk_live_...
   STRIPE_PUBLISHABLE_KEY=pk_live_...
   BASE_URL=https://yourdomain.com
   ```
4. For webhooks (optional), create a webhook endpoint in Stripe pointing to `https://yourdomain.com/api/webhook` and add `STRIPE_WEBHOOK_SECRET` to `.env`

## Calendly setup

Each mentor has a `calendlyUrl` in `public/index.html`. Replace the demo URLs with each mentor's real Calendly scheduling link:

```js
calendlyUrl: 'https://calendly.com/your-mentor/60min',
```

## Deployment

The app is a standard Node.js server. Deploy to any platform that runs Node:

- **Railway** — connect your GitHub repo, set env vars, deploy
- **Render** — same flow, free tier available
- **Heroku** — `heroku create`, set env vars with `heroku config:set`
- **VPS** — run with `npm start`, put behind nginx + Let's Encrypt

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `STRIPE_SECRET_KEY` | Yes | Stripe secret key (sk_live_... or sk_test_...) |
| `STRIPE_PUBLISHABLE_KEY` | No | Stripe publishable key (for future client-side use) |
| `STRIPE_WEBHOOK_SECRET` | No | Stripe webhook signing secret |
| `BASE_URL` | Yes | Full URL of your site (used for Stripe redirects) |
| `PORT` | No | Server port (default: 3000) |
