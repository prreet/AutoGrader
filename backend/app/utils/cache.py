"""
Caching Utilities
In-memory cache with optional Redis fallback
"""

from typing import Any, Optional
import pickle
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class InMemoryCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self):
        self.cache: dict = {}
        self.expiry: dict = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        # Check expiry
        if key in self.expiry:
            if datetime.now() > self.expiry[key]:
                # Expired
                del self.cache[key]
                del self.expiry[key]
                return None
        
        return self.cache.get(key)
    
    def set(self, key: str, value: Any, ttl_seconds: int = 3600):
        """Set value in cache with TTL"""
        self.cache[key] = value
        self.expiry[key] = datetime.now() + timedelta(seconds=ttl_seconds)
    
    def delete(self, key: str):
        """Delete key from cache"""
        if key in self.cache:
            del self.cache[key]
        if key in self.expiry:
            del self.expiry[key]
    
    def clear(self):
        """Clear all cache"""
        self.cache.clear()
        self.expiry.clear()
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        return {
            "total_keys": len(self.cache),
            "expired_keys": sum(
                1 for exp in self.expiry.values()
                if datetime.now() > exp
            )
        }


class CacheManager:
    """Unified cache manager"""
    
    def __init__(self, use_redis: bool = False):
        self.use_redis = use_redis
        
        if use_redis:
            try:
                import redis
                from app.config import settings
                self.redis_client = redis.from_url(settings.redis_url)
                logger.info("Redis cache initialized")
            except Exception as e:
                logger.warning(f"Redis initialization failed, using in-memory: {str(e)}")
                self.use_redis = False
                self.memory_cache = InMemoryCache()
        else:
            self.memory_cache = InMemoryCache()
            logger.info("In-memory cache initialized")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if self.use_redis:
            try:
                value = self.redis_client.get(key)
                if value:
                    return pickle.loads(value)
                return None
            except Exception as e:
                logger.error(f"Redis get error: {str(e)}")
                return None
        else:
            return self.memory_cache.get(key)
    
    async def set(self, key: str, value: Any, ttl_seconds: int = 3600):
        """Set value in cache"""
        if self.use_redis:
            try:
                self.redis_client.setex(
                    key,
                    ttl_seconds,
                    pickle.dumps(value)
                )
            except Exception as e:
                logger.error(f"Redis set error: {str(e)}")
        else:
            self.memory_cache.set(key, value, ttl_seconds)
    
    async def delete(self, key: str):
        """Delete key from cache"""
        if self.use_redis:
            try:
                self.redis_client.delete(key)
            except Exception as e:
                logger.error(f"Redis delete error: {str(e)}")
        else:
            self.memory_cache.delete(key)
    
    async def clear(self):
        """Clear all cache"""
        if self.use_redis:
            try:
                self.redis_client.flushdb()
            except Exception as e:
                logger.error(f"Redis clear error: {str(e)}")
        else:
            self.memory_cache.clear()


# Global cache instance
from app.config import settings
cache_manager = CacheManager(use_redis=not settings.use_in_memory_cache)
