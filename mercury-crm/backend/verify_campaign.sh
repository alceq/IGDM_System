#!/bin/bash

# 1. Create a Test Campaign
echo "Creating Campaign..."
response=$(curl -s -X POST "http://localhost:8000/api/v1/campaigns" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Verification Campaign",
    "template_message": "Hey {username}, testing the Mercury system!",
    "daily_limit": 10
  }')
campaign_id=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
echo "Campaign ID: $campaign_id"

# 2. Start (Activate) Campaign
echo "Starting Campaign..."
curl -s -X POST "http://localhost:8000/api/v1/campaigns/$campaign_id/start"

# 3. Get existing Lead ID (assuming we have one from previous scrape)
echo "Fetching a Lead..."
# This assumes at least one lead exists in DB. If not, scrape first.
lead_id=$(curl -s "http://localhost:8000/api/v1/leads" | python3 -c "import sys, json; print(json.load(sys.stdin)[0]['id'])")
echo "Lead ID: $lead_id"

# 4. Add Lead to Campaign
echo "Adding Lead to Campaign..."
curl -s -X POST "http://localhost:8000/api/v1/campaigns/$campaign_id/leads" \
  -H "Content-Type: application/json" \
  -d "{\"lead_ids\": [\"$lead_id\"]}"

# 5. Dispatch
echo "Dispatching Campaign..."
curl -s -X POST "http://localhost:8000/api/v1/campaigns/$campaign_id/dispatch"
