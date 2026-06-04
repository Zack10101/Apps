import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import Campaign, Config, ProcessedComment
import instagram

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


# ---------- Pydantic schemas ----------

class ConfigUpdate(BaseModel):
    access_token: str
    page_id: str
    instagram_account_id: str


class CampaignCreate(BaseModel):
    post_id: str
    keywords: str
    comment_reply: str
    dm_message: str
    active: bool = True


class CampaignUpdate(BaseModel):
    post_id: Optional[str] = None
    keywords: Optional[str] = None
    comment_reply: Optional[str] = None
    dm_message: Optional[str] = None
    active: Optional[bool] = None


class CampaignOut(BaseModel):
    id: int
    post_id: str
    post_caption: Optional[str]
    post_thumbnail_url: Optional[str]
    keywords: str
    comment_reply: str
    dm_message: str
    active: bool

    class Config:
        from_attributes = True


# ---------- Config endpoints ----------

@router.get("/config")
def get_config(db: Session = Depends(get_db)):
    rows = db.query(Config).all()
    return {row.key: row.value for row in rows}


@router.post("/config")
def save_config(data: ConfigUpdate, db: Session = Depends(get_db)):
    _set_config(db, "access_token", data.access_token)
    _set_config(db, "page_id", data.page_id)
    _set_config(db, "instagram_account_id", data.instagram_account_id)
    db.commit()

    # Persist to environment for the current process lifetime
    import os
    if data.access_token:
        os.environ["INSTAGRAM_ACCESS_TOKEN"] = data.access_token
    if data.instagram_account_id:
        os.environ["INSTAGRAM_BUSINESS_ACCOUNT_ID"] = data.instagram_account_id

    return {"status": "saved"}


def _set_config(db: Session, key: str, value: str):
    row = db.query(Config).filter_by(key=key).first()
    if row:
        row.value = value
    else:
        db.add(Config(key=key, value=value))


# ---------- Campaign endpoints ----------

@router.get("/campaigns", response_model=List[CampaignOut])
def list_campaigns(db: Session = Depends(get_db)):
    return db.query(Campaign).order_by(Campaign.created_at.desc()).all()


@router.post("/campaigns", response_model=CampaignOut)
def create_campaign(data: CampaignCreate, db: Session = Depends(get_db)):
    post_info = instagram.get_post_details(data.post_id)
    campaign = Campaign(
        post_id=data.post_id,
        keywords=data.keywords,
        comment_reply=data.comment_reply,
        dm_message=data.dm_message,
        active=data.active,
        post_caption=post_info.get("caption", ""),
        post_thumbnail_url=post_info.get("thumbnail_url", ""),
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("/campaigns/{campaign_id}", response_model=CampaignOut)
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter_by(id=campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return c


@router.patch("/campaigns/{campaign_id}", response_model=CampaignOut)
def update_campaign(campaign_id: int, data: CampaignUpdate, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter_by(id=campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")

    updates = data.model_dump(exclude_none=True)
    for field, val in updates.items():
        setattr(c, field, val)

    # If post_id changed, refresh preview
    if "post_id" in updates:
        post_info = instagram.get_post_details(c.post_id)
        c.post_caption = post_info.get("caption", "")
        c.post_thumbnail_url = post_info.get("thumbnail_url", "")

    db.commit()
    db.refresh(c)
    return c


@router.delete("/campaigns/{campaign_id}")
def delete_campaign(campaign_id: int, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter_by(id=campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    db.delete(c)
    db.commit()
    return {"status": "deleted"}


@router.post("/campaigns/{campaign_id}/toggle")
def toggle_campaign(campaign_id: int, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter_by(id=campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    c.active = not c.active
    db.commit()
    return {"id": campaign_id, "active": c.active}


# ---------- Post preview endpoint ----------

@router.get("/post-preview")
def post_preview(post_id: str):
    """Fetch post thumbnail + caption for display in the dashboard."""
    details = instagram.get_post_details(post_id)
    if not details:
        raise HTTPException(status_code=404, detail="Post not found or API error")
    return details


# ---------- Stats ----------

@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    total_campaigns = db.query(Campaign).count()
    active_campaigns = db.query(Campaign).filter_by(active=True).count()
    total_processed = db.query(ProcessedComment).count()
    return {
        "total_campaigns": total_campaigns,
        "active_campaigns": active_campaigns,
        "total_processed_comments": total_processed,
    }
