from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import httpx
from app.models.proxy import Proxy, ProxyStatus
from app.core.security import decrypt_field

class ProxyManager:
    """
    Intelligent Proxy Management with:
    - Dynamic Health Scoring
    - Auto-rotation based on failures
    - Geo-coherence validation
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    async def get_best_proxy_for_account(
        self,
        account_location: str,
        exclude_ids: List[str] = []
    ) -> Optional[Proxy]:
        """
        Selects best proxy:
        - Matches account country (Geo-coherence)
        - Highest Health Score
        - Lowest daily load
        """
        proxies = self.db.query(Proxy).filter(
            Proxy.status.in_([ProxyStatus.ACTIVE, ProxyStatus.DEGRADED]),
            Proxy.location_country == account_location,
            ~Proxy.id.in_(exclude_ids)
        ).order_by(
            Proxy.health_score.desc(),
            Proxy.requests_today.asc()
        ).all()
        
        return proxies[0] if proxies else None
    
    async def check_proxy_health(self, proxy: Proxy) -> dict:
        """
        Performs real-time health check:
        - Latency Logic
        - IP Verification
        - IP Rotation Check
        """
        try:
            proxy_url = self._build_proxy_url(proxy)
            
            start_time = datetime.utcnow()
            async with httpx.AsyncClient(proxies={"http://": proxy_url, "https://": proxy_url}) as client:
                response = await client.get("https://api.ipify.org?format=json", timeout=10.0)
                latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            if response.status_code == 200:
                ip_data = response.json()
                
                # Update Metrics
                proxy.latency_ms = latency
                proxy.last_health_check = datetime.utcnow()
                proxy.consecutive_failures = 0
                
                # Update Score and Status
                proxy.health_score = self._calculate_health_score(proxy)
                
                if proxy.health_score > 70:
                    proxy.status = ProxyStatus.ACTIVE
                elif proxy.health_score > 40:
                    proxy.status = ProxyStatus.DEGRADED
                else:
                    proxy.status = ProxyStatus.CRITICAL
                
                self.db.commit()
                
                return {
                    "success": True,
                    "latency_ms": latency,
                    "ip": ip_data.get("ip"),
                    "health_score": proxy.health_score
                }
        
        except Exception as e:
            proxy.consecutive_failures += 1
            proxy.error_count += 1
            proxy.last_error = datetime.utcnow()
            
            if proxy.consecutive_failures >= 3:
                proxy.status = ProxyStatus.OFFLINE
            
            self.db.commit()
            
            return {
                "success": False,
                "error": str(e)
            }
    
    def _calculate_health_score(self, proxy: Proxy) -> float:
        """
        Score Formula:
        - Latency: 40% impact
        - Success Rate: 40% impact
        - Consecutive Failures: 20% penalty
        """
        # Latency score (Inverse: lower is better)
        latency_score = max(0, 100 - (proxy.latency_ms / 10))
        
        # Success rate score
        success_score = proxy.success_rate
        
        # Failure penalty
        failure_penalty = proxy.consecutive_failures * 10
        
        total_score = (latency_score * 0.4) + (success_score * 0.4) - failure_penalty
        
        return max(0, min(100, total_score))
    
    def _build_proxy_url(self, proxy: Proxy) -> str:
        """Constructs decrypted proxy URL."""
        password = decrypt_field(proxy.password_encrypted)
        if proxy.username and password:
            return f"http://{proxy.username}:{password}@{proxy.host}:{proxy.port}"
        return f"http://{proxy.host}:{proxy.port}"
