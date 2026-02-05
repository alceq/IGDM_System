from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base

from app.models.account import Account
from app.models.lead import Lead
from app.models.conversation import Conversation
from app.models.campaign import Campaign
from app.models.proxy import Proxy

# Create Tables (in dev only, use Alembic for prod)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Mercury CRM", version="1.0.0")

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}

from app.api.v1 import accounts, proxies, campaigns, leads, inbox

# Include Routers
app.include_router(accounts.router, prefix="/api/v1", tags=["accounts"])
app.include_router(proxies.router, prefix="/api/v1", tags=["proxies"])
app.include_router(campaigns.router, prefix="/api/v1", tags=["campaigns"])
app.include_router(leads.router, prefix="/api/v1", tags=["leads"])
app.include_router(inbox.router, prefix="/api/v1", tags=["inbox"])
