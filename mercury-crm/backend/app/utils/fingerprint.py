import random
from typing import Dict, Any

class BrowserFingerprint:
    """
    Generador de fingerprints de navegador realistas
    """
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    ]
    
    SCREEN_RESOLUTIONS = [
        {"width": 1920, "height": 1080},
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
        {"width": 1536, "height": 864},
        {"width": 2560, "height": 1440},
    ]
    
    TIMEZONES = {
        "US": ["America/New_York", "America/Chicago", "America/Los_Angeles"],
        "UK": ["Europe/London"],
        "ES": ["Europe/Madrid"],
        "BR": ["America/Sao_Paulo"],
    }
    
    @classmethod
    def generate(cls, country_code: str = "US") -> Dict[str, Any]:
        """
        Genera un fingerprint coherente para un país
        """
        resolution = random.choice(cls.SCREEN_RESOLUTIONS)
        timezone = random.choice(cls.TIMEZONES.get(country_code, cls.TIMEZONES["US"]))
        
        return {
            "user_agent": random.choice(cls.USER_AGENTS),
            "viewport": resolution,
            "screen": {
                "width": resolution["width"],
                "height": resolution["height"],
                "colorDepth": 24,
                "pixelDepth": 24
            },
            "timezone": timezone,
            "language": cls._get_language_for_country(country_code),
            "platform": "Win32" if "Windows" in random.choice(cls.USER_AGENTS) else "MacIntel",
        }
    
    @staticmethod
    def _get_language_for_country(country_code: str) -> str:
        languages = {
            "US": "en-US",
            "UK": "en-GB",
            "ES": "es-ES",
            "BR": "pt-BR"
        }
        return languages.get(country_code, "en-US")
