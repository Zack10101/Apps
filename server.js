require('dotenv').config();
const express = require('express');
const path = require('path');

const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const STRIPE_SECRET_KEY = process.env.STRIPE_SECRET_KEY || '';
const STRIPE_PUBLISHABLE_KEY = process.env.STRIPE_PUBLISHABLE_KEY || '';
const BASE_URL = process.env.BASE_URL || 'http://localhost:3000';

let stripe = null;
if (STRIPE_SECRET_KEY) {
  stripe = require('stripe')(STRIPE_SECRET_KEY);
}

// ── Config endpoint ──────────────────────────────────────────
app.get('/api/config', (req, res) => {
  res.json({
    stripeConfigured: !!stripe,
    publishableKey: STRIPE_PUBLISHABLE_KEY,
  });
});

// ── Create Stripe Checkout Session ───────────────────────────
app.post('/api/create-checkout-session', async (req, res) => {
  const {
    mentorName,
    sessionType,
    sessionLabel,
    amountCents,
    calendlyEventUri,
    calendlyInviteeUri,
  } = req.body;

  if (!stripe) {
    return res.status(503).json({ error: 'Stripe is not configured. Add STRIPE_SECRET_KEY to .env' });
  }

  if (!amountCents || amountCents < 50) {
    return res.status(400).json({ error: 'Invalid amount' });
  }

  try {
    const metadata = {
      mentorName,
      sessionType,
      sessionLabel,
    };
    if (calendlyEventUri) metadata.calendlyEventUri = calendlyEventUri;
    if (calendlyInviteeUri) metadata.calendlyInviteeUri = calendlyInviteeUri;

    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      mode: 'payment',
      line_items: [
        {
          price_data: {
            currency: 'cad',
            unit_amount: amountCents,
            product_data: {
              name: `${sessionLabel} with ${mentorName}`,
              description: sessionType === 'video'
                ? 'Live 1:1 video call via Zoom. A calendar invite and link will be sent to your email.'
                : sessionType === 'cv-review'
                ? 'Async written feedback delivered within 48 hours to your email.'
                : 'Monthly messaging access — up to 10 messages per week.',
            },
          },
          quantity: 1,
        },
      ],
      metadata,
      success_url: `${BASE_URL}/?booking=success&session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${BASE_URL}/?booking=cancelled`,
    });

    res.json({ url: session.url });
  } catch (err) {
    console.error('Stripe error:', err.message);
    res.status(500).json({ error: err.message });
  }
});

// ── Stripe Webhook (optional) ─────────────────────────────────
// Verifies payment completion — wire up with your Stripe dashboard
app.post('/api/webhook', express.raw({ type: 'application/json' }), (req, res) => {
  const sig = req.headers['stripe-signature'];
  const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET;

  if (!stripe || !webhookSecret) return res.sendStatus(200);

  let event;
  try {
    event = stripe.webhooks.constructEvent(req.body, sig, webhookSecret);
  } catch (err) {
    return res.status(400).send(`Webhook error: ${err.message}`);
  }

  if (event.type === 'checkout.session.completed') {
    const session = event.data.object;
    console.log('Payment confirmed:', {
      mentor: session.metadata.mentorName,
      type: session.metadata.sessionType,
      amount: session.amount_total,
      customer: session.customer_details?.email,
    });
    // TODO: send confirmation email, notify mentor, etc.
  }

  res.sendStatus(200);
});

// ── Serve frontend for all other routes ──────────────────────
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`RxMentor running at http://localhost:${PORT}`);
  if (!stripe) {
    console.warn('⚠  Stripe not configured — add STRIPE_SECRET_KEY to .env to enable payments');
  }
});
