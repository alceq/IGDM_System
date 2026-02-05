from app.workers.celery_app import app as celery_app
from app.services.lead_scraper import IntelligentLeadScraper, ScraperSource
from app.services.lead_scorer import AILeadScorer
from app.core.database import SessionLocal
import asyncio
import logging

logger = logging.getLogger(__name__)

@celery_app.task(name="execute_scraper_task")
def execute_scraper_task(
    source_str: str,
    target: str,
    max_leads: int,
    account_id: str,
    auto_score: bool = True
):
    """
    Background Task to execute Playwright scraping.
    """
    import asyncio
    
    async def _async_scrape():
        db = SessionLocal()
        try:
            # Convert string back to Enum
            source = ScraperSource(source_str)
            
            scraper = IntelligentLeadScraper(db, account_id)
            logger.info(f"Starting scrape job: {source} -> {target}")
            
            leads = await scraper.scrape_from_source(
                source=source,
                target=target,
                max_leads=max_leads
            )
            
            logger.info(f"Scraped {len(leads)} leads")
            
            if auto_score and leads:
                scorer = AILeadScorer()
                for lead in leads:
                   if not lead.conversion_score: # Only score if not already scored
                        result = await scorer.score_lead(lead.__dict__)
                        lead.conversion_score = result.get("conversion_score", 0.0)
                        lead.quality_tier = result.get("quality_tier")
                        lead.ai_reasoning = result.get("reasoning")
                db.commit()
                logger.info("Auto-scoring complete")
                
        except Exception as e:
            logger.exception(f"Detailed scraper error: {e}")
        finally:
            db.close()

    # Create new event loop for this thread if needed, or use run
    asyncio.run(_async_scrape())
