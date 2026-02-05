from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.campaign import Campaign, CampaignStatus
import uuid

router = APIRouter()

# Pydantic Schemas
class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    template_message: str
    daily_limit: int = 50

class CampaignResponse(BaseModel):
    id: str
    name: str
    status: CampaignStatus
    sent_count: int
    reply_count: int
    total_leads: int
    
    class Config:
        orm_mode = True

@router.get("/campaigns", response_model=List[CampaignResponse])
async def list_campaigns(db: Session = Depends(get_db)):
    """List all campaigns"""
    return db.query(Campaign).all()

@router.post("/campaigns", response_model=CampaignResponse)
async def create_campaign(campaign: CampaignCreate, db: Session = Depends(get_db)):
    """Create a new campaign"""
    db_campaign = Campaign(
        id=str(uuid.uuid4()),
        name=campaign.name,
        description=campaign.description,
        template_message=campaign.template_message,
        daily_limit=campaign.daily_limit,
        status=CampaignStatus.DRAFT
    )
    db.add(db_campaign)
    db.commit()
    db.refresh(db_campaign)
    return db_campaign

@router.post("/campaigns/{campaign_id}/start")
async def start_campaign(campaign_id: str, db: Session = Depends(get_db)):
    """Start (activate) a campaign"""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign.status = CampaignStatus.ACTIVE
    db.commit()
    return {"status": "active"}

@router.post("/campaigns/{campaign_id}/pause")
async def pause_campaign(campaign_id: str, db: Session = Depends(get_db)):
    """Pause a campaign"""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign.status = CampaignStatus.PAUSED
    db.commit()
    return {"status": "paused"}

from app.models.lead import Lead, LeadStatus
from app.models.account import Account
from app.workers.sender_worker import send_dm_with_rate_limiting

class AddLeadsRequest(BaseModel):
    lead_ids: List[str]

@router.post("/campaigns/{campaign_id}/leads")
async def add_leads_to_campaign(
    campaign_id: str, 
    request: AddLeadsRequest, 
    db: Session = Depends(get_db)
):
    """Add leads to a campaign"""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
        
    leads_count = 0
    for lead_id in request.lead_ids:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if lead:
            lead.campaign_id = campaign_id
            lead.status = LeadStatus.QUEUED
            leads_count += 1
            
    campaign.total_leads += leads_count
    db.commit()
    return {"message": f"Added {leads_count} leads to campaign"}

@router.post("/campaigns/{campaign_id}/dispatch")
async def dispatch_campaign(
    campaign_id: str, 
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Manually dispatch pending leads in this campaign.
    In production, this would be a background cron job.
    """
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
        
    if campaign.status != CampaignStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Campaign is not ACTIVE")
        
    # Find queued leads
    leads = db.query(Lead).filter(
        Lead.campaign_id == campaign_id,
        Lead.status == LeadStatus.QUEUED
    ).limit(limit).all()
    
    tasks = []
    first_account = db.query(Account).first()
    account_id = first_account.id if first_account else "mock_account_id"
        
    for lead in leads:
        # Queue the Celery task
        task = send_dm_with_rate_limiting.delay(
            account_id=account_id,
            recipient_username=lead.instagram_username,
            message_content=campaign.template_message, 
            campaign_id=campaign.id
        )
        tasks.append(str(task.id))
        
        # Update status tentatively
        lead.status = LeadStatus.CONTACTED 
        # Note: Ideally status updates on worker success, but for dispatch logic we mark as handed off
        
    db.commit()
    
    return {
        "dispatched_count": len(tasks),
        "task_ids": tasks
    }
