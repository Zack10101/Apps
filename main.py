import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

from database import Base, SessionLocal, engine
from models import Config  # noqa: F401 — ensure model is registered
import models  # noqa: F401
from routes import api, dashboard, webhook

# Create tables
Base.metadata.create_all(bind=engine)

# Seed in-DB config into env vars on startup
def _load_db_config_into_env():
    db = SessionLocal()
    try:
        rows = db.query(Config).all()
        mapping = {r.key: r.value for r in rows}
        if mapping.get("access_token"):
            os.environ.setdefault("INSTAGRAM_ACCESS_TOKEN", mapping["access_token"])
        if mapping.get("instagram_account_id"):
            os.environ.setdefault(
                "INSTAGRAM_BUSINESS_ACCOUNT_ID", mapping["instagram_account_id"]
            )
    finally:
        db.close()


_load_db_config_into_env()

app = FastAPI(
    title="Instagram Comment-to-DM Automation",
    description="ManyChat-style automation for Instagram comments and DMs",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(dashboard.router)
app.include_router(webhook.router)
app.include_router(api.router)


@app.get("/health")
def health():
    return {"status": "ok"}
