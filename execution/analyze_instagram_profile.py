"""
Instagram Profile Analyzer

Analyzes an Instagram profile and classifies it into Tier 1-3 based on 7 criteria:
- Audience Size
- Engagement
- Niche
- Content Quality
- Monetization
- Consistency
- Trust/Authority

Usage:
    python analyze_instagram_profile.py <instagram_url>

Example:
    python analyze_instagram_profile.py https://www.instagram.com/username/

Environment Variables (loaded from .env):
    - GEMINI_API_KEY: Google Gemini API key for vision analysis
"""

import os
import sys
import json
import re
import base64
import logging
import tempfile
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

import google.generativeai as genai

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
TMP_DIR = Path(__file__).parent.parent / ".tmp"
TMP_DIR.mkdir(exist_ok=True)

# Scoring criteria for reference
SCORING_CRITERIA = """
Score each criterion from 1 to 5 based on these guidelines:

1. AUDIENCE SIZE
   - Score 1: <10k or >250k followers
   - Score 3: 25k - 75k followers
   - Score 5: 10k - 25k followers (ideal micro-influencer range)

2. ENGAGEMENT (likes/followers ratio)
   - Score 1: <1% engagement rate
   - Score 3: 1-3% engagement rate
   - Score 5: >3% engagement rate with questions in comments

3. NICHE
   - Score 1: Generalist, lifestyle, no clear focus
   - Score 3: Clear niche but competitive
   - Score 5: Specific and "boring" niche (B2B, technical, professional)

4. CONTENT
   - Score 1: Entertainment only, memes, viral content
   - Score 3: Educational but unstructured
   - Score 5: Teaches a clear framework or methodology

5. MONETIZATION
   - Score 1: Sells many products, heavy promotion
   - Score 3: Sells affiliates or merch occasionally
   - Score 5: Sells nothing or almost nothing (untapped potential)

6. CONSISTENCY
   - Score 1: Less than 1 post per week
   - Score 3: 2-3 posts per week
   - Score 5: 4+ posts per week

7. TRUST/AUTHORITY
   - Score 1: Looks like an amateur, low quality
   - Score 3: Known in their niche
   - Score 5: Cited as an expert, professional presence
"""


def extract_username(url: str) -> str:
    """Extract Instagram username from URL."""
    # Handle various URL formats
    url = url.rstrip('/')
    
    # Extract from path
    parsed = urlparse(url)
    path = parsed.path.strip('/')
    
    # Remove any query params or extra path segments
    username = path.split('/')[0] if path else None
    
    if not username:
        raise ValueError(f"Could not extract username from URL: {url}")
    
    return username


def capture_instagram_screenshots(username: str) -> list[Path]:
    """
    Capture screenshots of an Instagram profile.
    Returns list of screenshot file paths.
    
    Requires INSTAGRAM_SESSION_ID cookie to be set in .env for authenticated access.
    """
    from playwright.sync_api import sync_playwright
    
    screenshots = []
    profile_url = f"https://www.instagram.com/{username}/"
    
    logger.info(f"Capturing screenshots for @{username}")
    
    # Check for session cookie
    session_id = os.getenv("INSTAGRAM_SESSION_ID")
    csrf_token = os.getenv("INSTAGRAM_CSRF_TOKEN")
    datr = os.getenv("INSTAGRAM_DATR")
    ig_did = os.getenv("INSTAGRAM_IG_DID")
    mid = os.getenv("INSTAGRAM_MID")
    
    if not session_id:
        logger.warning("INSTAGRAM_SESSION_ID not set - Instagram may block access")
        logger.info("To get your session ID:")
        logger.info("1. Log into Instagram in your browser")
        logger.info("2. Open Developer Tools > Application > Cookies")
        logger.info("3. Copy the 'sessionid' cookie value")
        logger.info("4. Add to .env: INSTAGRAM_SESSION_ID=your_session_id")
    
    with sync_playwright() as p:
        # Launch browser (use non-headless for debugging if needed)
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={'width': 1280, 'height': 900},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        # Build cookies list from environment variables
        cookies = [
            {
                'name': 'ig_nrcb',
                'value': '1',
                'domain': '.instagram.com',
                'path': '/'
            }
        ]
        
        if ig_did:
            cookies.append({
                'name': 'ig_did',
                'value': ig_did,
                'domain': '.instagram.com',
                'path': '/',
                'httpOnly': True,
                'secure': True
            })
        
        if csrf_token:
            cookies.append({
                'name': 'csrftoken',
                'value': csrf_token,
                'domain': '.instagram.com',
                'path': '/',
                'secure': True
            })
        
        if datr:
            cookies.append({
                'name': 'datr',
                'value': datr,
                'domain': '.instagram.com',
                'path': '/',
                'httpOnly': True,
                'secure': True
            })
            
        if mid:
            cookies.append({
                'name': 'mid',
                'value': mid,
                'domain': '.instagram.com',
                'path': '/',
                'secure': True
            })
        
        if session_id:
            cookies.append({
                'name': 'sessionid',
                'value': session_id,
                'domain': '.instagram.com',
                'path': '/',
                'httpOnly': True,
                'secure': True
            })
            logger.info("Using authenticated session")
        
        context.add_cookies(cookies)
        page = context.new_page()
        
        try:
            # Navigate to profile
            page.goto(profile_url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(3)  # Let dynamic content load
            
            # Check if we're on a login page
            page_content = page.content()
            if 'Log into Instagram' in page_content or 'Log in' in page.title():
                if not session_id:
                    raise ValueError(
                        "Instagram requires login. Please set INSTAGRAM_SESSION_ID in .env file.\n"
                        "Instructions:\n"
                        "1. Log into Instagram in your browser\n"
                        "2. Open Developer Tools (F12) > Application > Cookies > instagram.com\n"
                        "3. Copy the 'sessionid' cookie value\n"
                        "4. Add to .env: INSTAGRAM_SESSION_ID=your_session_id"
                    )
                else:
                    raise ValueError("Session expired or invalid. Please update INSTAGRAM_SESSION_ID in .env")
            
            # Try to dismiss any modals
            for _ in range(3):
                try:
                    page.keyboard.press('Escape')
                    time.sleep(0.3)
                except:
                    pass
            
            # Click "Not Now" on notifications prompt if present
            try:
                not_now = page.locator('button:has-text("Not Now")')
                if not_now.count() > 0:
                    not_now.first.click()
                    time.sleep(1)
            except:
                pass
            
            # Check if profile exists / is accessible
            if "Sorry, this page isn't available" in page_content:
                raise ValueError(f"Profile @{username} not found or is private")
            
            # Screenshot 1: Profile header (bio, stats)
            header_path = TMP_DIR / f"{username}_header.png"
            page.screenshot(path=str(header_path), full_page=False)
            screenshots.append(header_path)
            logger.info(f"Captured header screenshot: {header_path}")
            
            # Screenshot 2: Scroll down to show posts grid
            page.evaluate("window.scrollBy(0, 500)")
            time.sleep(1.5)
            
            posts_path = TMP_DIR / f"{username}_posts.png"
            page.screenshot(path=str(posts_path), full_page=False)
            screenshots.append(posts_path)
            logger.info(f"Captured posts screenshot: {posts_path}")
            
        except Exception as e:
            logger.error(f"Error capturing screenshots: {e}")
            raise
        finally:
            browser.close()
    
    return screenshots


def analyze_with_gemini(screenshots: list[Path], username: str) -> dict:
    """
    Send screenshots to Gemini Vision API for analysis.
    Returns structured analysis result.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.0-flash')
    
    # Prepare images
    image_parts = []
    for screenshot_path in screenshots:
        with open(screenshot_path, 'rb') as f:
            image_data = f.read()
        image_parts.append({
            'mime_type': 'image/png',
            'data': base64.b64encode(image_data).decode('utf-8')
        })
    
    prompt = f"""Analyze this Instagram profile (@{username}) and score it for lead qualification.

{SCORING_CRITERIA}

Based on the screenshots provided, analyze the profile and return a JSON response with this exact structure:

{{
    "username": "{username}",
    "metrics": {{
        "followers": "<number or estimate>",
        "following": "<number>",
        "posts_count": "<number>",
        "avg_likes_per_post": "<estimate based on visible posts>",
        "estimated_engagement_rate": "<percentage>",
        "posting_frequency": "<estimate: posts per week>"
    }},
    "scores": {{
        "audience_size": <1-5>,
        "engagement": <1-5>,
        "niche": <1-5>,
        "content": <1-5>,
        "monetization": <1-5>,
        "consistency": <1-5>,
        "authority": <1-5>
    }},
    "reasoning": {{
        "audience_size": "<brief explanation>",
        "engagement": "<brief explanation>",
        "niche": "<brief explanation>",
        "content": "<brief explanation>",
        "monetization": "<brief explanation>",
        "consistency": "<brief explanation>",
        "authority": "<brief explanation>"
    }},
    "total_score": <sum of all scores>,
    "tier": <1, 2, or 3>,
    "tier_explanation": "<why this tier>",
    "niche_identified": "<what niche/industry they're in>",
    "recommendation": "<brief recommendation for outreach>"
}}

TIER CALCULATION:
- Tier 1 (28-35 points): Ideal prospect - high priority
- Tier 2 (18-27 points): Good prospect - worth pursuing  
- Tier 3 (7-17 points): Average prospect - lower priority

Return ONLY the JSON, no markdown formatting or extra text."""

    # Build content with images
    content = [prompt]
    for img in image_parts:
        content.append({
            'inline_data': {
                'mime_type': img['mime_type'],
                'data': img['data']
            }
        })
    
    logger.info("Sending to Gemini for analysis...")
    response = model.generate_content(content)
    
    # Parse JSON from response
    response_text = response.text.strip()
    
    # Clean up response if it has markdown code blocks
    if response_text.startswith('```'):
        response_text = re.sub(r'^```(?:json)?\n?', '', response_text)
        response_text = re.sub(r'\n?```$', '', response_text)
    
    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini response: {response_text}")
        raise ValueError(f"Invalid JSON response from Gemini: {e}")
    
    return result


def analyze_instagram_profile(url: str) -> dict:
    """
    Main function to analyze an Instagram profile.
    
    Args:
        url: Instagram profile URL
        
    Returns:
        dict: Analysis result with tier classification
    """
    try:
        # Extract username
        username = extract_username(url)
        logger.info(f"Analyzing Instagram profile: @{username}")
        
        # Capture screenshots
        screenshots = capture_instagram_screenshots(username)
        
        # Analyze with Gemini
        result = analyze_with_gemini(screenshots, username)
        
        # Add metadata
        result['analyzed_at'] = datetime.now().isoformat()
        result['profile_url'] = f"https://www.instagram.com/{username}/"
        
        # Clean up screenshots
        for screenshot in screenshots:
            try:
                screenshot.unlink()
            except:
                pass
        
        logger.info(f"Analysis complete: Tier {result.get('tier', 'N/A')} ({result.get('total_score', 0)} points)")
        
        return result
        
    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python analyze_instagram_profile.py <instagram_url>")
        print("Example: python analyze_instagram_profile.py https://www.instagram.com/username/")
        sys.exit(1)
    
    url = sys.argv[1]
    result = analyze_instagram_profile(url)
    
    # Pretty print result
    print("\n" + "="*60)
    print("INSTAGRAM PROFILE ANALYSIS")
    print("="*60)
    
    if "error" in result:
        print(f"\n❌ Error: {result['error']}")
        sys.exit(1)
    
    print(f"\n📱 Profile: @{result.get('username', 'N/A')}")
    print(f"🏆 TIER {result.get('tier', 'N/A')} ({result.get('total_score', 0)}/35 points)")
    print(f"🎯 Niche: {result.get('niche_identified', 'N/A')}")
    
    print("\n📊 Scores:")
    scores = result.get('scores', {})
    reasoning = result.get('reasoning', {})
    for criterion, score in scores.items():
        reason = reasoning.get(criterion, '')
        print(f"   {criterion.replace('_', ' ').title()}: {score}/5 - {reason}")
    
    print(f"\n💡 Recommendation: {result.get('recommendation', 'N/A')}")
    
    print("\n" + "-"*60)
    print("Full JSON:")
    print(json.dumps(result, indent=2))
    
    sys.exit(0)


if __name__ == "__main__":
    main()
