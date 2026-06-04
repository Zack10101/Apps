import os
import time
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


def _get_token() -> str:
    token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    if not token:
        raise ValueError("INSTAGRAM_ACCESS_TOKEN is not set")
    return token


def _make_request(method: str, url: str, max_retries: int = 3, **kwargs) -> dict:
    """Make a Graph API request with exponential backoff on rate limit errors."""
    backoff = 2
    for attempt in range(max_retries):
        try:
            resp = requests.request(method, url, timeout=30, **kwargs)
            data = resp.json()

            if resp.status_code == 429 or (
                "error" in data and data["error"].get("code") in (4, 17, 32, 613)
            ):
                wait = backoff ** (attempt + 1)
                logger.warning("Rate limit hit, retrying in %ds (attempt %d)", wait, attempt + 1)
                time.sleep(wait)
                continue

            if not resp.ok:
                logger.error("Graph API error [%d]: %s", resp.status_code, data)

            logger.debug("Graph API %s %s -> %d", method, url, resp.status_code)
            return data

        except requests.RequestException as e:
            wait = backoff ** (attempt + 1)
            logger.error("Request failed (attempt %d): %s. Retrying in %ds", attempt + 1, e, wait)
            if attempt < max_retries - 1:
                time.sleep(wait)

    logger.error("All %d attempts failed for %s %s", max_retries, method, url)
    return {}


def reply_to_comment(comment_id: str, message: str) -> dict:
    """Post a public reply to an Instagram comment."""
    token = _get_token()
    url = f"{GRAPH_API_BASE}/{comment_id}/replies"
    result = _make_request(
        "POST", url,
        params={"access_token": token},
        json={"message": message},
    )
    logger.info("Replied to comment %s: %s", comment_id, result)
    return result


def send_dm(instagram_user_id: str, message: str) -> dict:
    """
    Send a private DM to an Instagram user via Messenger API.

    NOTE: The Instagram user must have previously messaged the business,
    OR your app must have the instagram_manage_messages permission approved
    for the send_message capability. See README for details.
    """
    token = _get_token()
    ig_account_id = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
    url = f"{GRAPH_API_BASE}/{ig_account_id}/messages"
    payload = {
        "recipient": {"id": instagram_user_id},
        "message": {"text": message},
    }
    result = _make_request(
        "POST", url,
        params={"access_token": token},
        json=payload,
    )
    logger.info("DM sent to user %s: %s", instagram_user_id, result)
    return result


def get_post_details(post_id: str) -> dict:
    """Fetch post caption and thumbnail URL from the Graph API."""
    token = _get_token()
    url = f"{GRAPH_API_BASE}/{post_id}"
    result = _make_request(
        "GET", url,
        params={
            "fields": "id,caption,thumbnail_url,media_url,media_type,permalink",
            "access_token": token,
        },
    )
    if "error" in result:
        logger.error("Failed to fetch post %s: %s", post_id, result["error"])
        return {}

    # Reels use thumbnail_url; images use media_url
    thumbnail = result.get("thumbnail_url") or result.get("media_url", "")
    return {
        "id": result.get("id", post_id),
        "caption": result.get("caption", ""),
        "thumbnail_url": thumbnail,
        "media_type": result.get("media_type", ""),
        "permalink": result.get("permalink", ""),
    }


def get_ig_user_info(ig_user_id: str) -> dict:
    """Fetch basic info about an Instagram user (for display purposes)."""
    token = _get_token()
    url = f"{GRAPH_API_BASE}/{ig_user_id}"
    return _make_request(
        "GET", url,
        params={"fields": "id,username", "access_token": token},
    )
