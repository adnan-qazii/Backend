from fastapi import Request, HTTPException, status
from collections import defaultdict
from datetime import datetime, timedelta
import asyncio
from typing import Dict

class InMemoryRateLimiter:
    """Simple in-memory rate limiter. For production, use Redis."""
    def __init__(self, requests: int = 100, window: int = 60):
        self.requests = requests
        self.window = window
        self.clients: Dict[str, list] = defaultdict(list)
        self._cleanup_task = None
    
    async def is_allowed(self, client_id: str) -> bool:
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.window)
        
        # Clean old requests
        self.clients[client_id] = [
            req_time for req_time in self.clients[client_id]
            if req_time > cutoff
        ]
        
        # Check limit
        if len(self.clients[client_id]) >= self.requests:
            return False
        
        self.clients[client_id].append(now)
        return True
    
    async def cleanup_old_entries(self):
        """Periodically clean up old client entries."""
        while True:
            await asyncio.sleep(300)  # Every 5 minutes
            cutoff = datetime.utcnow() - timedelta(seconds=self.window * 2)
            self.clients = {
                k: v for k, v in self.clients.items()
                if v and v[-1] > cutoff
            }

# Global rate limiter instances
general_limiter = InMemoryRateLimiter(requests=100, window=60)  # 100 req/min
auth_limiter = InMemoryRateLimiter(requests=5, window=60)  # 5 req/min for auth endpoints

async def rate_limit_middleware(request: Request, limiter: InMemoryRateLimiter):
    """Rate limiting middleware."""
    client_ip = request.client.host if request.client else "unknown"
    
    if not await limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )
