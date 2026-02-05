# Instagram Profile Classifier

Classify Instagram profiles from **Tier 1** (ideal prospects) to **Tier 3** (average) based on 7 weighted criteria for lead qualification.

## Goal
Receive an Instagram profile URL and return a tier classification (1-3) with detailed scoring breakdown and reasoning.

## Inputs
- Instagram profile URL (e.g., `https://www.instagram.com/username/`)

## Tools/Scripts
- `execution/analyze_instagram_profile.py` - Captures profile screenshots and uses AI vision to analyze and score

## Process

1. **Receive Instagram URL**
   - Validate the URL format
   - Extract username from URL

2. **Capture Profile Data**
   - Open profile in browser
   - Take screenshot of profile header (bio, followers, following)
   - Scroll to capture recent posts grid (first 9-12 posts)

3. **AI Analysis**
   - Send screenshots to Gemini Vision API
   - Extract quantitative metrics (followers, avg likes, post frequency)
   - Analyze qualitative factors (niche, content quality, authority)

4. **Score Each Criterion (1-5)**

   | Criteria | Score 1 (Bad) | Score 3 (Good) | Score 5 (Ideal) |
   |----------|---------------|----------------|-----------------|
   | **Audience Size** | <10k or >250k | 25k - 75k | 10k - 25k |
   | **Engagement** | <1% | 1-3% | >3% + question comments |
   | **Niche** | Generalist, lifestyle | Clear niche | Specific & "boring" niche |
   | **Content** | Entertainment only | Educational but unstructured | Teaches a clear framework |
   | **Monetization** | Sells many products | Sells affiliates/merch | Sells nothing or almost nothing |
   | **Consistency** | <1 post/week | 2-3 posts/week | 4+ posts/week |
   | **Trust/Authority** | Looks amateur | Known in niche | Cited as expert |

5. **Calculate Tier**
   - Sum all 7 scores (range: 7-35)
   - **Tier 1** (28-35): Ideal prospect - high priority
   - **Tier 2** (18-27): Good prospect - worth pursuing
   - **Tier 3** (7-17): Average prospect - lower priority

6. **Return Results**
   - Output JSON with tier, total score, individual scores, and reasoning

## Outputs
- JSON object containing:
  ```json
  {
    "username": "example",
    "tier": 1,
    "total_score": 31,
    "scores": {
      "audience_size": 5,
      "engagement": 4,
      "niche": 5,
      "content": 4,
      "monetization": 5,
      "consistency": 4,
      "authority": 4
    },
    "reasoning": {
      "audience_size": "15.2k followers - ideal micro-influencer range",
      ...
    }
  }
  ```

## Edge Cases & Learnings

### Known Limitations
- Private profiles cannot be analyzed
- Very new accounts may not have enough data for accurate scoring
- Engagement rate calculation requires visible like counts

### Common Issues
- **Instagram login wall**: May need to be logged in to view some profiles
- **Rate limiting**: Don't analyze more than 10 profiles in quick succession

### Learnings
- *(Updated after executions)*

---

*Last updated: 2026-02-02*
*Created by: Antigravity Agent*
