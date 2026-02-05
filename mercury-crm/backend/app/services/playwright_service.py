from playwright.async_api import async_playwright, Browser, BrowserContext
from app.models.proxy import Proxy
from app.services.proxy_manager import ProxyManager
import random

class PlaywrightService:
    """
    Browser Automation Service with:
    - Smart Proxy Integration
    - Fingerprint Randomization
    - Anti-Detection scripts
    """
    
    def __init__(self):
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
    
    async def create_context_with_proxy(
        self,
        proxy: Proxy,
        account_fingerprint: dict = None
    ) -> BrowserContext:
        """
        Launches a browser context configured with:
        - The specified Proxy
        - A unique or persistent Fingerprint (Viewport, Locale, UA)
        - WebDriver stealth patches
        """
        pw = await async_playwright().start()
        
        # Launch Browser arguments
        launch_args = {
            "headless": True,
            "args": [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox'
            ]
        }
        
        if proxy:
            # In a real app we'd inject DB session here or pass decrypted URL directly
            # For now assuming proxy object is populated or we rebuild it lightly
            proxy_manager = ProxyManager(db=None) 
            proxy_url = proxy_manager._build_proxy_url(proxy)
            
            launch_args["proxy"] = {
                "server": proxy_url,
                "bypass": "localhost,127.0.0.1"
            }
        
        # Launch Browser
        browser = await pw.chromium.launch(**launch_args)
        
        # Determine Fingerprint
        fingerprint = account_fingerprint or self._generate_fingerprint()
        
        context = await browser.new_context(
            user_agent=random.choice(self.user_agents),
            viewport=fingerprint["viewport"],
            locale=fingerprint["locale"],
            timezone_id=(proxy.timezone if proxy else "America/New_York"),
            # Additional stealth capabilities
            java_script_enabled=True,
            ignore_https_errors=True
        )
        
        # Inject Anti-Detect Scripts (stealth.min.js equivalent logic)
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.navigator.chrome = { runtime: {} };
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        """)
        
        return context
    
    def _generate_fingerprint(self) -> dict:
        """Generates a realistic browser fingerprint."""
        viewports = [
            {"width": 1920, "height": 1080},
            {"width": 1366, "height": 768},
            {"width": 1440, "height": 900},
            {"width": 1280, "height": 720}
        ]
        
        locales = ["en-US", "en-GB", "es-ES", "pt-BR", "fr-FR"]
        
        return {
            "viewport": random.choice(viewports),
            "locale": random.choice(locales)
        }
