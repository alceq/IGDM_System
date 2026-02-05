import asyncio
import time
import uuid
import requests
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models.account import Account, AccountStatus
from app.models.conversation import Message, Conversation, MessageType
from app.models.lead import Lead, LeadStatus
from app.models.proxy import Proxy # Required for Account relationship
from app.models.campaign import Campaign # Required for Lead relationship

# Setup data for test
def setup_test_data(db: Session):
    # 1. Create Account
    try:
        account = Account(
            id=str(uuid.uuid4()), username="realtime_tester", email="rt@test.com", password_encrypted="pw",
            status=AccountStatus.ACTIVE
        )
        db.add(account)
    except Exception:
        db.rollback()
        account = db.query(Account).filter_by(username="realtime_tester").first()

    # 2. Create Lead
    lead = Lead(id=str(uuid.uuid4()), instagram_username="rt_lead", status=LeadStatus.NEW)
    db.add(lead)
    
    # 3. Create Conversation
    conv = Conversation(
        id=str(uuid.uuid4()),
        account_id=account.id,
        lead_id=lead.id,
        status="unread",
        created_at=datetime.utcnow(),
        last_message_at=datetime.utcnow()
    )
    db.add(conv)
    db.commit()
    return conv.id

def verify_realtime_polling():
    db = SessionLocal()
    conversation_id = setup_test_data(db)
    base_url = "http://localhost:8000/api/v1/inbox"
    
    print(f"--- Real-Time Poll Verification (Conv: {conversation_id}) ---")
    
    # Step 1: Initial Poll
    print("[Poll 1] Fetching conversation...")
    resp = requests.get(f"{base_url}/conversations/{conversation_id}")
    if resp.status_code != 200:
        print(f"❌ API Error: {resp.text}")
        return
    
    data = resp.json()
    initial_count = len(data.get("messages", []))
    print(f"✅ Initial Message Count: {initial_count}")
    
    # Step 2: Simulate "External Agent" sending a message (e.g. Incoming DM from Instagram)
    print("... Simulating Incoming Message (Real-Time Event) ...")
    time.sleep(1) 
    
    new_msg = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        type=MessageType.RECEIVED,
        content="Hello from Real-Time!",
        created_at=datetime.utcnow(),
        is_read=False
    )
    db.add(new_msg)
    db.commit()
    print("✅ Message inserted into DB.")
    
    # Step 3: Fast Follow Poll (Simulating the 3s interval)
    time.sleep(1) # React hook waits 3s, we verify API sees it immediately
    print("[Poll 2] Fetching conversation again...")
    
    resp2 = requests.get(f"{base_url}/conversations/{conversation_id}")
    data2 = resp2.json()
    new_count = len(data2.get("messages", []))
    
    print(f"✅ New Message Count: {new_count}")
    
    if new_count == initial_count + 1:
        print("🎉 SUCCESS: Polling endpoint detected the new message immediately.")
        print("This confirms the frontend will update within 3 seconds.")
    else:
        print("❌ FAILURE: API did not return new message.")

    # Cleanup
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    db.query(Conversation).filter(Conversation.id == conversation_id).delete()
    db.commit()
    db.close()

if __name__ == "__main__":
    verify_realtime_polling()
