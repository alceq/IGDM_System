"""
Instagram Deep Profile Investigation

Performs comprehensive analysis of an Instagram profile including:
- Content analysis (top 10 popular + 5 recent posts)
- Audience insights (pain points, comments, tribe language)
- Profile optimization (bio, highlights, bio link)

Usage:
    python deep_investigation.py <instagram_url>

Example:
    python deep_investigation.py https://www.instagram.com/username/

Environment Variables (loaded from .env):
    - GEMINI_API_KEY: Google Gemini API key for vision analysis
    - INSTAGRAM_SESSION_ID: Session cookie for authenticated access
    - INSTAGRAM_CSRF_TOKEN, INSTAGRAM_DATR, INSTAGRAM_IG_DID, INSTAGRAM_MID: Additional cookies
"""

import os
import sys
import json
import re
import base64
import logging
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
from playwright.sync_api import sync_playwright

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
TMP_DIR = Path(__file__).parent.parent / ".tmp"
TMP_DIR.mkdir(exist_ok=True)


def extract_username(url: str) -> str:
    """Extract Instagram username from URL."""
    url = url.rstrip('/')
    parsed = urlparse(url)
    path = parsed.path.strip('/')
    username = path.split('/')[0] if path else None
    if not username:
        raise ValueError(f"Could not extract username from URL: {url}")
    return username


def get_instagram_cookies() -> list:
    """Build cookies list from environment variables."""
    cookies = [
        {
            'name': 'ig_nrcb',
            'value': '1',
            'domain': '.instagram.com',
            'path': '/'
        }
    ]
    
    cookie_map = {
        'INSTAGRAM_SESSION_ID': ('sessionid', True),
        'INSTAGRAM_CSRF_TOKEN': ('csrftoken', False),
        'INSTAGRAM_DATR': ('datr', True),
        'INSTAGRAM_IG_DID': ('ig_did', True),
        'INSTAGRAM_MID': ('mid', False),
    }
    
    for env_var, (cookie_name, http_only) in cookie_map.items():
        value = os.getenv(env_var)
        if value:
            cookies.append({
                'name': cookie_name,
                'value': value,
                'domain': '.instagram.com',
                'path': '/',
                'httpOnly': http_only,
                'secure': True
            })
    
    return cookies


def capture_profile_data(username: str) -> dict:
    """
    Capture comprehensive profile data including posts, comments, highlights.
    Returns dict with all captured screenshots and data.
    """
    profile_url = f"https://www.instagram.com/{username}/"
    data = {
        'username': username,
        'screenshots': [],
        'posts': [],
        'comments': [],
        'highlights': [],
        'bio_link_screenshot': None
    }
    
    session_id = os.getenv("INSTAGRAM_SESSION_ID")
    if not session_id:
        raise ValueError("INSTAGRAM_SESSION_ID required for deep investigation")
    
    logger.info(f"Starting deep investigation of @{username}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={'width': 1280, 'height': 900},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        context.add_cookies(get_instagram_cookies())
        page = context.new_page()
        
        try:
            # 1. Navigate to profile and capture header
            logger.info("Capturing profile header...")
            page.goto(profile_url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(3)
            
            # Check for login wall
            if 'Log into Instagram' in page.content():
                raise ValueError("Session expired. Please update INSTAGRAM_SESSION_ID")
            
            # Dismiss modals
            for _ in range(3):
                try:
                    page.keyboard.press('Escape')
                    time.sleep(0.3)
                except:
                    pass
            
            # Capture header/bio
            header_path = TMP_DIR / f"{username}_header.png"
            page.screenshot(path=str(header_path))
            data['screenshots'].append(('header', header_path))
            logger.info("Captured header")
            
            # 2. Get bio link URL
            try:
                bio_link = page.locator('a[href*="l.instagram.com"]').first
                if bio_link.count() > 0:
                    data['bio_link_url'] = bio_link.get_attribute('href')
                    logger.info(f"Found bio link: {data.get('bio_link_url', 'N/A')[:50]}...")
            except:
                pass
            
            # 3. Scroll to load posts grid and capture
            logger.info("Capturing posts grid...")
            page.evaluate("window.scrollBy(0, 400)")
            time.sleep(1.5)
            
            grid_path = TMP_DIR / f"{username}_grid.png"
            page.screenshot(path=str(grid_path))
            data['screenshots'].append(('grid', grid_path))
            
            # 4. Find and capture individual posts (top 10 + 5 recent)
            logger.info("Capturing individual posts...")
            
            # Scroll down to load more posts
            for _ in range(3):
                page.evaluate("window.scrollBy(0, 500)")
                time.sleep(1)
            
            # Scroll back up
            page.evaluate("window.scrollTo(0, 0)")
            time.sleep(1)
            
            # Get all post links - try multiple selectors
            post_urls = []
            
            # Try different selectors for Instagram's ever-changing DOM
            selectors = [
                'a[href*="/p/"]',
                'a[href*="/reel/"]',
                'div[style*="padding-bottom"] a',
                'main a[href*="/p/"]',
                'main a[href*="/reel/"]',
            ]
            
            for selector in selectors:
                try:
                    links = page.locator(selector).all()
                    for link in links:
                        try:
                            href = link.get_attribute('href')
                            if href and ('/p/' in href or '/reel/' in href) and href not in post_urls:
                                post_urls.append(href)
                        except:
                            pass
                except:
                    pass
            
            # Deduplicate
            post_urls = list(dict.fromkeys(post_urls))[:15]
            logger.info(f"Found {len(post_urls)} posts to analyze")
            
            # Capture each post with its comments
            for i, post_url in enumerate(post_urls[:10]):  # Limit to 10 for speed
                try:
                    full_url = f"https://www.instagram.com{post_url}" if post_url.startswith('/') else post_url
                    logger.info(f"Capturing post {i+1}/10: {post_url[:30]}...")
                    
                    page.goto(full_url, wait_until='domcontentloaded', timeout=15000)
                    time.sleep(2)
                    
                    # Dismiss any modals
                    try:
                        page.keyboard.press('Escape')
                    except:
                        pass
                    
                    # Capture post screenshot
                    post_path = TMP_DIR / f"{username}_post_{i+1}.png"
                    page.screenshot(path=str(post_path))
                    data['screenshots'].append((f'post_{i+1}', post_path))
                    
                    # Try to scroll down to load more comments
                    page.evaluate("window.scrollBy(0, 300)")
                    time.sleep(1)
                    
                    # Capture comments area
                    comments_path = TMP_DIR / f"{username}_post_{i+1}_comments.png"
                    page.screenshot(path=str(comments_path))
                    data['screenshots'].append((f'post_{i+1}_comments', comments_path))
                    
                except Exception as e:
                    logger.warning(f"Failed to capture post {i+1}: {e}")
                    continue
            
            # 5. Capture Stories Highlights
            logger.info("Capturing Stories Highlights...")
            page.goto(profile_url, wait_until='domcontentloaded', timeout=15000)
            time.sleep(2)
            
            # Look for highlights
            highlights = page.locator('section ul li button, [aria-label*="Highlight"]').all()
            if highlights:
                logger.info(f"Found {len(highlights)} highlights")
                
                # Capture highlights section
                highlights_path = TMP_DIR / f"{username}_highlights.png"
                page.screenshot(path=str(highlights_path))
                data['screenshots'].append(('highlights', highlights_path))
                
                # Try to click first few highlights
                for i, highlight in enumerate(highlights[:3]):
                    try:
                        highlight.click()
                        time.sleep(2)
                        
                        hl_path = TMP_DIR / f"{username}_highlight_{i+1}.png"
                        page.screenshot(path=str(hl_path))
                        data['screenshots'].append((f'highlight_{i+1}', hl_path))
                        
                        # Close highlight
                        page.keyboard.press('Escape')
                        time.sleep(0.5)
                    except:
                        continue
            
            # 6. Capture bio link destination
            if data.get('bio_link_url'):
                try:
                    logger.info("Capturing bio link destination...")
                    page.goto(data['bio_link_url'], wait_until='domcontentloaded', timeout=10000)
                    time.sleep(2)
                    
                    link_path = TMP_DIR / f"{username}_biolink.png"
                    page.screenshot(path=str(link_path))
                    data['screenshots'].append(('bio_link', link_path))
                    data['bio_link_final_url'] = page.url
                except Exception as e:
                    logger.warning(f"Failed to capture bio link: {e}")
            
        except Exception as e:
            logger.error(f"Error during capture: {e}")
            raise
        finally:
            browser.close()
    
    logger.info(f"Captured {len(data['screenshots'])} screenshots total")
    return data


def analyze_with_gemini(data: dict) -> dict:
    """
    Send all captured data to Gemini for comprehensive analysis.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.0-flash')
    
    # Prepare images (limit to avoid token limits)
    image_parts = []
    screenshots_to_send = data['screenshots'][:20]  # Max 20 images
    
    for label, path in screenshots_to_send:
        try:
            with open(path, 'rb') as f:
                image_data = f.read()
            image_parts.append({
                'label': label,
                'mime_type': 'image/png',
                'data': base64.b64encode(image_data).decode('utf-8')
            })
        except Exception as e:
            logger.warning(f"Failed to read {path}: {e}")
    
    prompt = f"""Analyze this Instagram profile (@{data['username']}) comprehensively and provide a detailed investigation report.

I'm providing screenshots of:
- Profile header/bio
- Posts grid
- Individual posts with descriptions
- Comments sections
- Stories Highlights
- Bio link destination (if available)

Please analyze and return a JSON response with this structure:

{{
    "username": "{data['username']}",
    
    "content_analysis": {{
        "top_posts_summary": "<summary of the content themes across top posts>",
        "recent_posts_summary": "<summary of 5 most recent posts>",
        "content_types": ["<list of content types: educational, entertainment, promotional, etc>"],
        "secret_framework": "<1 paragraph describing the creator's unique methodology, teaching approach, or 'secret sauce' - what makes their content distinctive and valuable>"
    }},
    
    "audience_insights": {{
        "pain_points": [
            "<pain point 1>",
            "<pain point 2>",
            "<pain point 3>"
        ],
        "product_opportunities": {{
            "video_course": {{
                "title": "<specific course title idea>",
                "description": "<what the course would teach>",
                "price_range": "$97-$497",
                "creation_time": "1-2 weeks",
                "fit_score": 7,
                "reasoning": "<why this would/wouldn't work for them - replace 7 above with actual 1-10 score>"
            }},
            "community_membership": {{
                "title": "<community/membership name idea>",
                "description": "<what members would get>",
                "price_range": "$47-$197/month",
                "creation_time": "2-3 weeks",
                "fit_score": 7,
                "reasoning": "<why this would/wouldn't work for them - replace 7 above with actual 1-10 score>"
            }},
            "coaching_consulting": {{
                "title": "<coaching program name>",
                "description": "<what the coaching would include>",
                "price_range": "$997-$5,000",
                "creation_time": "1 week",
                "fit_score": 7,
                "reasoning": "<why this would/wouldn't work for them - replace 7 above with actual 1-10 score>"
            }},
            "best_opportunity": "<which of the 3 models is the BEST fit and why>"
        }},
        "comment_analysis": {{
            "questions_asked": ["<common questions from audience>"],
            "problems_mentioned": ["<problems audience expresses>"],
            "praise_given": ["<what audience praises or loves>"]
        }},
        "tribe_language": ["<specific terms, phrases, or jargon the audience uses>"]
    }},
    
    "language_style": {{
        "tone": "<formal, casual, authoritative, friendly, etc>",
        "style": "<educational, motivational, storytelling, direct, etc>",
        "key_phrases": ["<signature phrases or expressions the creator uses>"],
        "voice_characteristics": "<description of their unique voice>"
    }},
    
    "profile_optimization": {{
        "bio_analysis": {{
            "promise": "<what the bio promises to the audience>",
            "target_audience": "<who the bio is speaking to>",
            "cta_present": true/false,
            "optimization_score": <1-10>
        }},
        "highlights_analysis": {{
            "categories": ["<list of highlight categories>"],
            "key_topics": ["<main topics highlighted>"],
            "completeness": "<assessment of how well highlights showcase the creator>"
        }},
        "bio_link_analysis": {{
            "destination": "<where the link leads>",
            "is_optimized": true/false,
            "recommendation": "<suggestion for improvement>"
        }}
    }},
    
    "overall_insights": {{
        "creator_summary": "<2-3 sentence summary of who this creator is and what they do>",
        "strengths": ["<key strengths>"],
        "opportunities": ["<areas for improvement or untapped potential>"],
        "outreach_angle": "<best approach for reaching out to this creator>"
    }}
}}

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
    
    logger.info(f"Sending {len(image_parts)} screenshots to Gemini for analysis...")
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
        logger.error(f"Failed to parse Gemini response: {response_text[:500]}")
        raise ValueError(f"Invalid JSON response from Gemini: {e}")
    
    return result


def cleanup_screenshots(data: dict):
    """Remove temporary screenshots."""
    for label, path in data.get('screenshots', []):
        try:
            Path(path).unlink()
        except:
            pass


def investigate_profile(url: str) -> dict:
    """
    Main function to perform deep investigation of an Instagram profile.
    """
    try:
        username = extract_username(url)
        
        # Capture all profile data
        data = capture_profile_data(username)
        
        # Analyze with Gemini
        result = analyze_with_gemini(data)
        
        # Add metadata
        result['investigated_at'] = datetime.now().isoformat()
        result['profile_url'] = f"https://www.instagram.com/{username}/"
        
        # Cleanup
        cleanup_screenshots(data)
        
        logger.info("Investigation complete!")
        return result
        
    except Exception as e:
        logger.error(f"Investigation failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


def print_report(result: dict):
    """Print formatted investigation report."""
    if "error" in result:
        print(f"\n❌ Error: {result['error']}")
        return
    
    print("\n" + "="*70)
    print("INSTAGRAM DEEP PROFILE INVESTIGATION")
    print("="*70)
    
    print(f"\n📱 Profile: @{result.get('username', 'N/A')}")
    print(f"🔗 URL: {result.get('profile_url', 'N/A')}")
    
    # Content Analysis
    print("\n" + "-"*70)
    print("📝 CONTENT ANALYSIS")
    print("-"*70)
    content = result.get('content_analysis', {})
    print(f"\nTop Posts: {content.get('top_posts_summary', 'N/A')}")
    print(f"\nRecent Posts: {content.get('recent_posts_summary', 'N/A')}")
    print(f"\n🔮 SECRET FRAMEWORK:")
    print(f"   {content.get('secret_framework', 'N/A')}")
    
    # Audience Insights  
    print("\n" + "-"*70)
    print("👥 AUDIENCE INSIGHTS")
    print("-"*70)
    audience = result.get('audience_insights', {})
    print("\n🎯 Top 3 Pain Points:")
    for i, pain in enumerate(audience.get('pain_points', []), 1):
        print(f"   {i}. {pain}")
    
    # Product Opportunities
    print("\n💡 PRODUCT OPPORTUNITIES:")
    products = audience.get('product_opportunities', {})
    
    # Video Course
    vc = products.get('video_course', {})
    print(f"\n   📹 VIDEO COURSE ({vc.get('price_range', '$97-$497')})")
    print(f"      Title: {vc.get('title', 'N/A')}")
    print(f"      Description: {vc.get('description', 'N/A')}")
    print(f"      Fit Score: {vc.get('fit_score', 'N/A')}/10")
    print(f"      Reasoning: {vc.get('reasoning', 'N/A')}")
    
    # Community/Membership
    cm = products.get('community_membership', {})
    print(f"\n   👥 COMMUNITY/MEMBERSHIP ({cm.get('price_range', '$47-$197/mo')})")
    print(f"      Title: {cm.get('title', 'N/A')}")
    print(f"      Description: {cm.get('description', 'N/A')}")
    print(f"      Fit Score: {cm.get('fit_score', 'N/A')}/10")
    print(f"      Reasoning: {cm.get('reasoning', 'N/A')}")
    
    # Coaching/Consulting
    cc = products.get('coaching_consulting', {})
    print(f"\n   🎯 COACHING/CONSULTING ({cc.get('price_range', '$997-$5,000')})")
    print(f"      Title: {cc.get('title', 'N/A')}")
    print(f"      Description: {cc.get('description', 'N/A')}")
    print(f"      Fit Score: {cc.get('fit_score', 'N/A')}/10")
    print(f"      Reasoning: {cc.get('reasoning', 'N/A')}")
    
    print(f"\n   ⭐ BEST OPPORTUNITY: {products.get('best_opportunity', 'N/A')}")
    
    print("\n💬 Comment Analysis:")
    comments = audience.get('comment_analysis', {})
    print(f"   Questions: {', '.join(comments.get('questions_asked', [])[:3])}")
    print(f"   Problems: {', '.join(comments.get('problems_mentioned', [])[:3])}")
    print(f"   Praise: {', '.join(comments.get('praise_given', [])[:3])}")
    
    print(f"\n🗣️ Tribe Language: {', '.join(audience.get('tribe_language', [])[:5])}")
    
    # Language Style
    print("\n" + "-"*70)
    print("✍️ LANGUAGE & STYLE")
    print("-"*70)
    style = result.get('language_style', {})
    print(f"\nTone: {style.get('tone', 'N/A')}")
    print(f"Style: {style.get('style', 'N/A')}")
    print(f"Key Phrases: {', '.join(style.get('key_phrases', [])[:3])}")
    
    # Profile Optimization
    print("\n" + "-"*70)
    print("🔧 PROFILE OPTIMIZATION")
    print("-"*70)
    profile = result.get('profile_optimization', {})
    bio = profile.get('bio_analysis', {})
    print(f"\nBio Promise: {bio.get('promise', 'N/A')}")
    print(f"Target Audience: {bio.get('target_audience', 'N/A')}")
    print(f"Optimization Score: {bio.get('optimization_score', 'N/A')}/10")
    
    link = profile.get('bio_link_analysis', {})
    print(f"\nBio Link: {link.get('destination', 'N/A')}")
    print(f"Link Optimized: {'✅' if link.get('is_optimized') else '❌'}")
    
    # Overall Insights
    print("\n" + "-"*70)
    print("🎯 OVERALL INSIGHTS")
    print("-"*70)
    insights = result.get('overall_insights', {})
    print(f"\nSummary: {insights.get('creator_summary', 'N/A')}")
    print(f"\nStrengths: {', '.join(insights.get('strengths', []))}")
    print(f"\nOpportunities: {', '.join(insights.get('opportunities', []))}")
    print(f"\n📨 Outreach Angle: {insights.get('outreach_angle', 'N/A')}")
    
    print("\n" + "="*70)


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python deep_investigation.py <instagram_url>")
        print("Example: python deep_investigation.py https://www.instagram.com/username/")
        sys.exit(1)
    
    url = sys.argv[1]
    result = investigate_profile(url)
    
    print_report(result)
    
    # Save full JSON locally
    username = result.get('username', 'unknown')
    output_path = TMP_DIR / f"{username}_investigation.json"
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2)
    print(f"\n📄 Full JSON saved to: {output_path}")
    
    # Auto-save to Google Sheets
    if "error" not in result:
        try:
            from sheets_helper import SheetsHelper
            sheets = SheetsHelper()
            sheets.append_investigation(result)
        except FileNotFoundError as e:
            print(f"\n⚠️ Google Sheets not configured: {e}")
            print("To enable: Add credentials.json from Google Cloud Console")
        except Exception as e:
            print(f"\n⚠️ Could not save to Google Sheets: {e}")
    
    sys.exit(0 if "error" not in result else 1)


if __name__ == "__main__":
    main()
