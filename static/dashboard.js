// =================== Settings form ===================
document.getElementById('settings-form')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const form = e.target;
  const msg = document.getElementById('settings-msg');
  const btn = form.querySelector('[type="submit"]');

  btn.disabled = true;
  btn.textContent = 'Saving…';

  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        access_token: form.access_token.value.trim(),
        page_id: form.page_id.value.trim(),
        instagram_account_id: form.instagram_account_id.value.trim(),
      }),
    });
    const data = await res.json();
    if (res.ok) {
      showMsg(msg, 'Settings saved successfully!', 'success');
    } else {
      showMsg(msg, data.detail || 'Failed to save settings.', 'error');
    }
  } catch (err) {
    showMsg(msg, 'Network error. Please try again.', 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Save Settings';
  }
});

// =================== Campaign form ===================
document.getElementById('campaign-form')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const form = e.target;
  const msg = document.getElementById('campaign-msg');
  const btn = document.getElementById('save-campaign-btn');
  const id = document.getElementById('campaign-id').value;

  btn.disabled = true;
  btn.textContent = 'Saving…';

  const payload = {
    post_id: form.post_id.value.trim(),
    keywords: form.keywords.value.trim(),
    comment_reply: form.comment_reply.value.trim(),
    dm_message: form.dm_message.value.trim(),
    active: form.active.checked,
  };

  try {
    const url = id ? `/api/campaigns/${id}` : '/api/campaigns';
    const method = id ? 'PATCH' : 'POST';
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (res.ok) {
      showMsg(msg, id ? 'Campaign updated!' : 'Campaign created!', 'success');
      setTimeout(() => location.reload(), 700);
    } else {
      showMsg(msg, data.detail || 'Failed to save campaign.', 'error');
    }
  } catch (err) {
    showMsg(msg, 'Network error. Please try again.', 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Save Campaign';
  }
});

// =================== Post preview ===================
async function fetchPostPreview() {
  const postId = document.getElementById('post_id').value.trim();
  const box = document.getElementById('post-preview-box');
  const thumb = document.getElementById('preview-thumb');
  const caption = document.getElementById('preview-caption');

  if (!postId) return;

  try {
    const res = await fetch(`/api/post-preview?post_id=${encodeURIComponent(postId)}`);
    const data = await res.json();
    if (res.ok && data.thumbnail_url) {
      thumb.src = data.thumbnail_url;
      caption.textContent = data.caption ? data.caption.slice(0, 200) : '(no caption)';
      box.classList.remove('hidden');
    } else {
      caption.textContent = data.detail || 'Could not fetch post. Check the Post ID and your access token in Settings.';
      thumb.src = '';
      box.classList.remove('hidden');
    }
  } catch {
    caption.textContent = 'Error fetching post preview.';
    box.classList.remove('hidden');
  }
}

// Auto-preview when user leaves the post_id field
document.getElementById('post_id')?.addEventListener('blur', fetchPostPreview);

// =================== Campaign actions ===================
async function toggleCampaign(id, currentlyActive) {
  try {
    const res = await fetch(`/api/campaigns/${id}/toggle`, { method: 'POST' });
    if (res.ok) location.reload();
  } catch {}
}

async function deleteCampaign(id) {
  if (!confirm('Delete this campaign? This cannot be undone.')) return;
  try {
    const res = await fetch(`/api/campaigns/${id}`, { method: 'DELETE' });
    if (res.ok) {
      document.getElementById(`campaign-${id}`)?.remove();
      refreshStats();
    }
  } catch {}
}

async function editCampaign(id) {
  try {
    const res = await fetch(`/api/campaigns/${id}`);
    const c = await res.json();
    if (!res.ok) return;

    document.getElementById('modal-title').textContent = 'Edit Campaign';
    document.getElementById('campaign-id').value = c.id;
    document.getElementById('post_id').value = c.post_id;
    document.getElementById('keywords').value = c.keywords;
    document.getElementById('comment_reply').value = c.comment_reply;
    document.getElementById('dm_message').value = c.dm_message;
    document.getElementById('campaign_active').checked = c.active;

    // Show existing preview if available
    const box = document.getElementById('post-preview-box');
    if (c.post_thumbnail_url) {
      document.getElementById('preview-thumb').src = c.post_thumbnail_url;
      document.getElementById('preview-caption').textContent = c.post_caption || '';
      box.classList.remove('hidden');
    } else {
      box.classList.add('hidden');
    }

    document.getElementById('campaign-msg').classList.add('hidden');
    openModal('add-campaign-modal');
  } catch {}
}

// Reset form when opening for new campaign
const addModal = document.getElementById('add-campaign-modal');
if (addModal) {
  const origOpen = window.openModal;
  window.openModal = (id) => {
    if (id === 'add-campaign-modal') {
      const existingId = document.getElementById('campaign-id').value;
      if (!existingId) {
        // Fresh form
        document.getElementById('campaign-form')?.reset();
        document.getElementById('post-preview-box')?.classList.add('hidden');
        document.getElementById('campaign-msg')?.classList.add('hidden');
        document.getElementById('modal-title').textContent = 'New Campaign';
        document.getElementById('campaign-id').value = '';
      }
    }
    origOpen(id);
  };
}

// =================== Stats refresh ===================
async function refreshStats() {
  try {
    const res = await fetch('/api/stats');
    const data = await res.json();
    document.getElementById('stat-total').textContent = data.total_campaigns;
    document.getElementById('stat-active').textContent = data.active_campaigns;
    document.getElementById('stat-processed').textContent = data.total_processed_comments;
  } catch {}
}

// =================== Webhook URL copy ===================
function copyWebhookUrl() {
  const url = document.getElementById('webhook-url')?.textContent;
  if (!url) return;
  navigator.clipboard.writeText(url).then(() => {
    const btn = event.target;
    const orig = btn.textContent;
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = orig; }, 1500);
  });
}

// =================== Helpers ===================
function showMsg(el, text, type) {
  el.textContent = text;
  el.className = `form-msg ${type}`;
  setTimeout(() => { el.classList.add('hidden'); }, 4000);
}
