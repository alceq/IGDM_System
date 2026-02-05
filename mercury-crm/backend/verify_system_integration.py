import sys
import os
import asyncio
import requests
import uuid
import time
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models.account import Account, AccountStatus
from app.models.lead import Lead, LeadStatus
from app.models.campaign import Campaign, CampaignStatus
from app.models.conversation import Message, Conversation
from app.models.proxy import Proxy
from app.workers.sender_worker import send_dm_with_rate_limiting

# Setup Data for Grand Unified Test
def setup_integration_data(db: Session):
    # 1. Campaign with Template
    campaign = Campaign(
        id=str(uuid.uuid4()),
        name="Grand Integration Test",
        template_message="Hello, I am {{account.role}} of {{account.company}}.",
        status=CampaignStatus.ACTIVE
    )
    db.add(campaign)
    
    # 2. Two Accounts with different Configs (Simulating Scale + Customization)
    acct1 = Account(
        id=str(uuid.uuid4()), username="sys_test_1", email="s1@test.com", password_encrypted="pw",
        status=AccountStatus.ACTIVE,
        configuration={"role": "CEO", "company": "Alpha Corp"}
    )
    acct2 = Account(
        id=str(uuid.uuid4()), username="sys_test_2", email="s2@test.com", password_encrypted="pw",
        status=AccountStatus.ACTIVE,
        configuration={"role": "CTO", "company": "Beta Inc"}
    )
    db.add_all([acct1, acct2])
    
    # 3. Two Leads (Targets)
    lead1 = Lead(id=str(uuid.uuid4()), instagram_username="target_sys_1", status=LeadStatus.NEW)
    lead2 = Lead(id=str(uuid.uuid4()), instagram_username="target_sys_2", status=LeadStatus.NEW)
    db.add_all([lead1, lead2])
    
    db.commit()
    return campaign, acct1, acct2, lead1, lead2

def verify_system_integration():
    db = SessionLocal()
    print("🚀 Starting Grand System Integration Test...")
    
    try:
        # Cleanup
        db.query(Message).delete()
        db.query(Conversation).delete()
        db.query(Lead).delete()
        db.query(Account).delete()
        db.query(Campaign).delete()
        db.commit()

        campaign, acct1, acct2, lead1, lead2 = setup_integration_data(db)
        print(f"✅ Setup Complete: 1 Campaign, 2 Accounts, 2 Leads.")
        
        # Step 1: Dispatch (Simulating Campaign Engine or Manual Trigger)
        # We manually trigger the worker for these pairings to ensure coverage
        print("\n--- Phase 1: Dispatch & Execution (Concurrency + Customization) ---")
        
        # Task 1: CEO -> Target 1
        task1 = send_dm_with_rate_limiting.apply(kwargs={
            "account_id": acct1.id,
            "recipient_username": lead1.instagram_username,
            "message_content": campaign.template_message,
            "campaign_id": campaign.id,
            "jitter_applied": True # Skip wait for test speed
        })
        
        # Task 2: CTO -> Target 2
        task2 = send_dm_with_rate_limiting.apply(kwargs={
            "account_id": acct2.id,
            "recipient_username": lead2.instagram_username,
            "message_content": campaign.template_message,
            "campaign_id": campaign.id,
            "jitter_applied": True
        })
        
        if task1.state == "SUCCESS" and task2.state == "SUCCESS":
            print("✅ Workers Executed Successfully.")
        else:
            print(f"❌ Worker Failure: {task1.state}, {task2.state}")
            return
            
        # Step 2: DB Verification (Persistence)
        print("\n--- Phase 2: Database Persistence Verification ---")
        msgs = db.query(Message).all()
        if len(msgs) != 2:
            print(f"❌ Expected 2 messages, found {len(msgs)}")
            return
            
        msg1 = next((m for m in msgs if "CEO" in m.content), None)
        msg2 = next((m for m in msgs if "CTO" in m.content), None)
        
        if msg1:
            print(f"✅ Msg 1 Verified: '{msg1.content}' (CEO of Alpha Corp)")
        else:
            print("❌ Msg 1 Content Error")
            
        if msg2:
            print(f"✅ Msg 2 Verified: '{msg2.content}' (CTO of Beta Inc)")
        else:
            print("❌ Msg 2 Content Error")
            
        # Step 3: API Verification (Real-Time Inbox)
        print("\n--- Phase 3: Inbox API Verification (Real-Time Visibility) ---")
        # Simulating Frontend Polling
        api_url = "http://localhost:8000/api/v1/inbox/conversations"
        try:
            resp = requests.get(api_url)
            if resp.status_code == 200:
                data = resp.json()
                # We expect at least these 2 conversations
                found = 0
                for conv in data:
                    if conv['lead_username'] in ["target_sys_1", "target_sys_2"]:
                        found += 1
                
                if found >= 2:
                    print(f"✅ API returned {found} relevant conversations.")
                    print("✅ System is READY. All modules Integration Confirmed.")
                else:
                    print(f"❌ API missing conversations. Found {found}/2.")
            else:
                print(f"❌ API Error: {resp.status_code}")
        except Exception as e:
            print(f"❌ API Connection Failed: {e}")

    except Exception as e:
        print(f"❌ Critical Test Failure: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    verify_system_integration()
