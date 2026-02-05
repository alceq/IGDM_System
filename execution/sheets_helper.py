"""
Google Sheets Helper

Provides functions to interact with Google Sheets for storing investigation results.

Usage:
    from sheets_helper import SheetsHelper
    
    helper = SheetsHelper()
    helper.append_investigation(result_dict)
"""

import os
import json
from pathlib import Path
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Scopes for Google Sheets API
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# Default spreadsheet name
DEFAULT_SHEET_NAME = "Instagram Investigations"


class SheetsHelper:
    """Helper class for Google Sheets operations."""
    
    def __init__(self):
        self.creds = None
        self.service = None
        self.spreadsheet_id = os.getenv("INSTAGRAM_SHEET_ID")
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API."""
        root_dir = Path(__file__).parent.parent
        token_path = root_dir / "token.json"
        creds_path = root_dir / "credentials.json"
        
        # Load existing token
        if token_path.exists():
            self.creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        
        # Refresh or get new credentials
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not creds_path.exists():
                    raise FileNotFoundError(
                        "credentials.json not found. Please download it from Google Cloud Console:\n"
                        "1. Go to https://console.cloud.google.com/\n"
                        "2. Create a project and enable Google Sheets API\n"
                        "3. Create OAuth 2.0 credentials (Desktop app)\n"
                        "4. Download and save as credentials.json in project root"
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
                self.creds = flow.run_local_server(port=0)
            
            # Save token for future use
            with open(token_path, 'w') as token:
                token.write(self.creds.to_json())
        
        self.service = build('sheets', 'v4', credentials=self.creds)
    
    def create_spreadsheet(self, title: str = DEFAULT_SHEET_NAME) -> str:
        """Create a new spreadsheet and return its ID."""
        spreadsheet = {
            'properties': {'title': title},
            'sheets': [{
                'properties': {
                    'title': 'Investigations',
                    'gridProperties': {'frozenRowCount': 1}
                }
            }]
        }
        
        result = self.service.spreadsheets().create(body=spreadsheet).execute()
        spreadsheet_id = result['spreadsheetId']
        
        # Add headers with product opportunity columns
        headers = [[
            'Username', 'Profile URL', 'Investigated At',
            'Secret Framework', 
            'Pain Point 1', 'Pain Point 2', 'Pain Point 3',
            # Video Course
            'Course Title', 'Course Description', 'Course Fit Score', 'Course Reasoning',
            # Community/Membership  
            'Community Title', 'Community Description', 'Community Fit Score', 'Community Reasoning',
            # Coaching
            'Coaching Title', 'Coaching Description', 'Coaching Fit Score', 'Coaching Reasoning',
            # Best opportunity
            'Best Opportunity',
            # Other fields
            'Tribe Language', 
            'Tone', 'Style', 'Key Phrases',
            'Bio Promise', 'Target Audience', 'Bio Score',
            'Bio Link', 'Link Optimized',
            'Creator Summary', 'Strengths', 'Opportunities', 'Outreach Angle'
        ]]
        
        self.service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range='Investigations!A1:AH1',
            valueInputOption='RAW',
            body={'values': headers}
        ).execute()
        
        print(f"✅ Created spreadsheet: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")
        return spreadsheet_id
    
    def get_or_create_spreadsheet(self) -> str:
        """Get existing spreadsheet ID or create a new one."""
        if self.spreadsheet_id:
            return self.spreadsheet_id
        
        # Create new spreadsheet
        self.spreadsheet_id = self.create_spreadsheet()
        
        # Save ID to .env
        env_path = Path(__file__).parent.parent / ".env"
        with open(env_path, 'a') as f:
            f.write(f"\nINSTAGRAM_SHEET_ID={self.spreadsheet_id}\n")
        
        return self.spreadsheet_id
    
    def append_investigation(self, result: dict) -> bool:
        """Append investigation result to spreadsheet."""
        if "error" in result:
            print(f"⚠️ Cannot save error result to sheet")
            return False
        
        spreadsheet_id = self.get_or_create_spreadsheet()
        
        # Extract data from result
        content = result.get('content_analysis', {})
        audience = result.get('audience_insights', {})
        style = result.get('language_style', {})
        profile = result.get('profile_optimization', {})
        bio = profile.get('bio_analysis', {})
        link = profile.get('bio_link_analysis', {})
        insights = result.get('overall_insights', {})
        
        # Pain points
        pain_points = audience.get('pain_points', ['', '', ''])
        while len(pain_points) < 3:
            pain_points.append('')
        
        # Product opportunities
        products = audience.get('product_opportunities', {})
        vc = products.get('video_course', {})
        cm = products.get('community_membership', {})
        cc = products.get('coaching_consulting', {})
        
        row = [[
            result.get('username', ''),
            result.get('profile_url', ''),
            result.get('investigated_at', ''),
            content.get('secret_framework', ''),
            pain_points[0] if len(pain_points) > 0 else '',
            pain_points[1] if len(pain_points) > 1 else '',
            pain_points[2] if len(pain_points) > 2 else '',
            # Video Course
            vc.get('title', ''),
            vc.get('description', ''),
            str(vc.get('fit_score', '')),
            vc.get('reasoning', ''),
            # Community/Membership
            cm.get('title', ''),
            cm.get('description', ''),
            str(cm.get('fit_score', '')),
            cm.get('reasoning', ''),
            # Coaching
            cc.get('title', ''),
            cc.get('description', ''),
            str(cc.get('fit_score', '')),
            cc.get('reasoning', ''),
            # Best opportunity
            products.get('best_opportunity', ''),
            # Other fields
            ', '.join(audience.get('tribe_language', [])),
            style.get('tone', ''),
            style.get('style', ''),
            ', '.join(style.get('key_phrases', [])),
            bio.get('promise', ''),
            bio.get('target_audience', ''),
            str(bio.get('optimization_score', '')),
            link.get('destination', ''),
            'Yes' if link.get('is_optimized') else 'No',
            insights.get('creator_summary', ''),
            ', '.join(insights.get('strengths', [])),
            ', '.join(insights.get('opportunities', [])),
            insights.get('outreach_angle', '')
        ]]
        
        try:
            self.service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                range='Investigations!A:AH',
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body={'values': row}
            ).execute()
            
            print(f"✅ Saved to Google Sheets: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")
            return True
            
        except HttpError as e:
            print(f"❌ Failed to save to sheets: {e}")
            return False


def main():
    """Test the sheets helper."""
    helper = SheetsHelper()
    sheet_id = helper.get_or_create_spreadsheet()
    print(f"Spreadsheet ID: {sheet_id}")
    print(f"URL: https://docs.google.com/spreadsheets/d/{sheet_id}")


if __name__ == "__main__":
    main()
