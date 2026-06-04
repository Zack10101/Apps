from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from models import Campaign, Config, ProcessedComment

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    config_rows = db.query(Config).all()
    config = {row.key: row.value for row in config_rows}
    campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
    total_processed = db.query(ProcessedComment).count()
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "config": config,
            "campaigns": campaigns,
            "total_processed": total_processed,
        },
    )
