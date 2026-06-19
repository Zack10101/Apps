require('dotenv').config();
const express = require('express');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;

// Stripe webhook needs raw body — must be registered before express.json()
app.post('/webhook', express.raw({ type: 'application/json' }), (req, res) => {
  if (!process.env.STRIPE_SECRET_KEY) return res.sendStatus(400);
  const stripe = require('stripe')(process.env.STRIPE_SECRET_KEY);
  const sig = req.headers['stripe-signature'];
  let event;
  try {
    event = stripe.webhooks.constructEvent(req.body, sig, process.env.STRIPE_WEBHOOK_SECRET);
  } catch (err) {
    return res.status(400).send(`Webhook Error: ${err.message}`);
  }
  if (event.type === 'checkout.session.completed') {
    const session = event.data.object;
    console.log('Payment completed for session:', session.id, session.metadata);
  }
  res.sendStatus(200);
});

app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

// Create Stripe Checkout session
app.post('/api/create-checkout-session', async (req, res) => {
  if (!process.env.STRIPE_SECRET_KEY) {
    return res.status(500).json({ error: 'Stripe not configured. Add STRIPE_SECRET_KEY to .env' });
  }
  const stripe = require('stripe')(process.env.STRIPE_SECRET_KEY);
  const { mentorName, sessionType, sessionLabel, amountCents, calendlyEventUri, calendlyInviteeUri } = req.body;

  if (!amountCents || !mentorName || !sessionType) {
    return res.status(400).json({ error: 'Missing required fields' });
  }

  const domain = process.env.DOMAIN || `http://localhost:${PORT}`;
  try {
    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      line_items: [{
        price_data: {
          currency: 'cad',
          product_data: {
            name: `${sessionLabel} with ${mentorName}`,
            description: 'RxMentor — Pharmacist Mentorship Session',
          },
          unit_amount: amountCents,
        },
        quantity: 1,
      }],
      mode: 'payment',
      success_url: `${domain}/?booking=success&session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${domain}/?booking=cancelled`,
      metadata: {
        mentorName,
        sessionType,
        calendlyEventUri: calendlyEventUri || '',
        calendlyInviteeUri: calendlyInviteeUri || '',
      },
    });
    res.json({ url: session.url });
  } catch (err) {
    console.error('Stripe error:', err.message);
    res.status(500).json({ error: err.message });
  }
});

// Health check
app.get('/api/config', (req, res) => {
  res.json({
    stripeConfigured: !!process.env.STRIPE_SECRET_KEY,
    stripePublishableKey: process.env.STRIPE_PUBLISHABLE_KEY || null,
  });
});

app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  console.log(`RxMentor running at http://localhost:${PORT}`);
  if (!process.env.STRIPE_SECRET_KEY) {
    console.warn('⚠  STRIPE_SECRET_KEY not set — payment flow will show a message instead of redirecting to Stripe.');
  }
});
