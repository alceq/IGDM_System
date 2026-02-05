import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

# Get Redis Config
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Initialize Celery
app = Celery("mercury_tasks", broker=REDIS_URL, backend=REDIS_URL)

# Configure Celery
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.workers.sender_worker.send_campaign_message": {"queue": "outreach_queue"},
    },
)

# Auto-discover tasks in packages
app.autodiscover_tasks(["app.workers.sender_worker", "app.workers.scraper_worker"])
