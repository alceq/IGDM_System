from playwright.async_api import Page, TimeoutError
from app.models.account import Account
import logging
import asyncio

logger = logging.getLogger(__name__)

class InstagramAuthService:
    """
    Handles login flow for Instagram Accounts via Playwright.
    """
    
    async def login(self, page: Page, account: Account) -> bool:
        """
        Logs into Instagram using the provided account credentials.
        Returns True if successful, False otherwise.
        """
        try:
            logger.info(f"Navigating to login page for {account.username}")
            await page.goto("https://www.instagram.com/accounts/login/", timeout=60000)
            
            # Wait for username input
            await page.wait_for_selector("input[name='username']", timeout=10000)
            
            # Type credentials (simulating human typing)
            await self._simulate_typing(page, "input[name='username']", account.username)
            await self._simulate_typing(page, "input[name='password']", "MOCK_DECRYPTED_PASSWORD") # Replace with real decryption logic
            
            # Click Login
            await page.click("button[type='submit']")
            await page.wait_for_load_state("networkidle")
            
            # Check for 2FA or suspicious entry or success
            # Success indicator: Element specific to logged-in home (e.g. Search, Profile icon)
            try:
                # Wait for either home indicator or error
                # This selector looks for nav icons (Search, Explore, etc.)
                await page.wait_for_selector("svg[aria-label='Search']", timeout=15000)
                logger.info(f"Login successful for {account.username}")
                return True
            except TimeoutError:
                # Check for "Save Login Info" modal which often appears after login
                if await page.query_selector("text=Save your login info?"):
                    await page.click("button:has-text('Not Now')")
                    return True
                
                # Check for errors
                error_msg = await page.content()
                if "Incorrect password" in error_msg:
                    logger.error(f"Login failed: Incorrect password for {account.username}")
                elif "Suspicious Login Attempt" in error_msg:
                    logger.error(f"Login failed: Challenge required for {account.username}")
                else:
                    logger.error(f"Login failed: Unknown error for {account.username}")
                    
                return False

        except Exception as e:
            logger.exception(f"Login process error for {account.username}: {e}")
            return False

    async def _simulate_typing(self, page: Page, selector: str, text: str):
        """Types text into a field with random delays to mimic human behavior."""
        import random
        await page.focus(selector)
        for char in text:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.05, 0.2))
