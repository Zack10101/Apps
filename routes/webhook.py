import hashlib
import hmac
import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy.orm import Session

from database import get_db
from models import Campaign, ProcessedComment
import instagram

logger = logging.getLogger(__name__)
router = APIRouter()


def _verify_signature(payload: bytes, signature_header: Optional[str]) -> bool:
    """Validate X-Hub-Signature-256 header against app secret."""
    app_secret = os.getenv("FACEBOOK_APP_SECRET", "")
    if not app_secret:
        logger.warning("FACEBOOK_APP_SECRET not set — skipping signature verification")
        return True

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected = "sha256=" + hmac.new(
        app_secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected, signature_header)


@router.get("/webhook/instagram")
async def webhook_verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Respond to Facebook's webhook subscription challenge."""
    verify_token = os.getenv("WEBHOOK_VERIFY_TOKEN", "")
    if hub_mode == "subscribe" and hub_verify_token == verify_token:
        logger.info("Webhook verification successful")
        return int(hub_challenge)
    logger.warning("Webhook verification failed: token mismatch")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook/instagram")
async def webhook_receive(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    """Receive and process Instagram comment webhook events."""
    body = await request.body()

    if not _verify_signature(body, x_hub_signature_256):
        logger.warning("Invalid webhook signature")
        raise HTTPException(status_code=403, detail="Invalid signature")

    payload = await request.json()
    logger.debug("Webhook payload: %s", payload)

    # Process each entry / change
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "comments":
                continue
            _handle_comment_event(change.get("value", {}), db)

    return {"status": "ok"}


def _handle_comment_event(value: dict, db: Session) -> None:
    """Process a single comment change event."""
    comment_id = value.get("id")
    post_id = value.get("media", {}).get("id") or value.get("post_id")
    commenter_id = value.get("from", {}).get("id")
    comment_text = value.get("text", "")

    if not comment_id or not post_id or not commenter_id:
        logger.debug("Incomplete comment event, skipping: %s", value)
        return

    # Deduplication check
    existing = db.query(ProcessedComment).filter_by(comment_id=comment_id).first()
    if existing:
        logger.debug("Comment %s already processed, skipping", comment_id)
        return

    # Find matching active campaign
    campaigns = db.query(Campaign).filter_by(active=True, post_id=post_id).all()
    matched_campaign = None
    for campaign in campaigns:
        keywords = [k.strip().lower() for k in campaign.keywords.split(",") if k.strip()]
        text_lower = comment_text.lower()
        if any(kw in text_lower for kw in keywords):
            matched_campaign = campaign
            break

    if not matched_campaign:
        logger.debug("No campaign matched for post %s comment '%s'", post_id, comment_text)
        return

    logger.info(
        "Matched campaign %d for comment %s on post %s",
        matched_campaign.id, comment_id, post_id,
    )

    # Mark as processed immediately to prevent double-firing
    processed = ProcessedComment(comment_id=comment_id, campaign_id=matched_campaign.id)
    db.add(processed)
    db.commit()

    # Reply to the comment
    try:
        instagram.reply_to_comment(comment_id, matched_campaign.comment_reply)
    except Exception as e:
        logger.error("Failed to reply to comment %s: %s", comment_id, e)

    # Send a DM to the commenter
    try:
        instagram.send_dm(commenter_id, matched_campaign.dm_message)
    except Exception as e:
        logger.error("Failed to send DM to user %s: %s", commenter_id, e)
