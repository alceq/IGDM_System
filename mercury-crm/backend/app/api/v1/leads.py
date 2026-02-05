from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.lead_scraper import IntelligentLeadScraper, ScraperSource
from app.services.lead_scorer import AILeadScorer
from app.models.lead import Lead, LeadStatus
from pydantic import BaseModel
from typing import List, Optional, Dict

router = APIRouter()

class ScrapeRequest(BaseModel):
    source: ScraperSource
    target: str  # URL, hashtag, username, etc.
    max_leads: int = 500
    auto_score: bool = True
    filters: dict = {}

from app.workers.scraper_worker import execute_scraper_task

@router.post("/leads/scrape")
async def scrape_leads(
    request: ScrapeRequest,
    # background_tasks: BackgroundTasks, # Use Celery instead
    db: Session = Depends(get_db)
):
    """
    Escanea leads desde múltiples fuentes y los puntúa con IA
    """
    # Trigger Celery Task
    task = execute_scraper_task.delay(
        source_str=request.source.value,
        target=request.target,
        max_leads=request.max_leads,
        account_id="current_user_account", # Replace with real user account ID
        auto_score=request.auto_score
    )
    
    return {
        "success": True,
        "message": f"Scraping task {task.id} queued for {request.source}",
        "task_id": str(task.id)
    }

@router.get("/leads/top-quality")
async def get_top_quality_leads(
    limit: int = 50,
    min_score: float = 80.0,
    db: Session = Depends(get_db)
):
    """
    Retorna los mejores leads basado en AI scoring
    """
    leads = db.query(Lead).filter(
        Lead.conversion_score >= min_score,
        Lead.status == LeadStatus.NEW
    ).order_by(Lead.conversion_score.desc()).limit(limit).all()
    
    return leads

@router.get("/leads")
async def list_leads(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List all leads.
    """
    return db.query(Lead).offset(skip).limit(limit).all()

class GenerateMessageRequest(BaseModel):
    campaign_goal: str
    brand_voice: str

@router.post("/leads/{lead_id}/generate-message")
async def generate_personalized_message(
    lead_id: str,
    request: GenerateMessageRequest,
    db: Session = Depends(get_db)
):
    """
    Genera mensaje personalizado con IA para un lead específico
    """
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    scorer = AILeadScorer()
    message = await scorer.generate_personalized_message(
        lead_profile=lead.__dict__,
        campaign_goal=request.campaign_goal,
        brand_voice=request.brand_voice
    )
    
    return {
        "lead_username": lead.instagram_username,
        "personalized_message": message,
        "conversion_score": lead.conversion_score
    }
