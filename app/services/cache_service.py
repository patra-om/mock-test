"""
Cache Service using Redis for Pymock
"""

import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import redis
from config import Config

logger = logging.getLogger(__name__)

class CacheService:
    """Redis-based cache service for Pymock"""
    
    def __init__(self):
        self.redis_client = None
        self._connect()
    
    def _connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = redis.from_url(
                Config.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # Test connection
            self.redis_client.ping()
            logger.info("Successfully connected to Redis")
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    def health_check(self) -> bool:
        """Check Redis connection health"""
        try:
            self.redis_client.ping()
            return True
        except:
            return False
    
    def create_secure_token(self, exam_params: Dict[str, Any], expiry_hours: int = 24) -> str:
        """Create a secure token for exam access"""
        try:
            token = str(uuid.uuid4())
            
            # Store exam parameters with token
            key = f"exam_token:{token}"
            data = {
                'exam_params': exam_params,
                'created_at': datetime.utcnow().isoformat(),
                'expires_at': (datetime.utcnow() + timedelta(hours=expiry_hours)).isoformat()
            }
            
            self.redis_client.setex(
                key,
                timedelta(hours=expiry_hours),
                json.dumps(data)
            )
            
            logger.info(f"Created secure token {token} for exam")
            return token
            
        except Exception as e:
            logger.error(f"Error creating secure token: {e}")
            raise
    
    def get_exam_params(self, token: str) -> Optional[Dict[str, Any]]:
        """Get exam parameters from secure token"""
        try:
            key = f"exam_token:{token}"
            data = self.redis_client.get(key)
            
            if data:
                parsed_data = json.loads(data)
                return parsed_data.get('exam_params')
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving exam parameters: {e}")
            return None
    
    def cache_exam(self, exam_id: str, exam_data: Dict[str, Any], ttl_hours: int = 24):
        """Cache exam data"""
        try:
            key = f"exam:{exam_id}"
            self.redis_client.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(exam_data, default=str)
            )
            
            logger.info(f"Cached exam {exam_id}")
            
        except Exception as e:
            logger.error(f"Error caching exam: {e}")
    
    def get_cached_exam(self, exam_id: str) -> Optional[Dict[str, Any]]:
        """Get cached exam data"""
        try:
            key = f"exam:{exam_id}"
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached exam: {e}")
            return None
    
    def store_session(self, session_id: str, session_data: Dict[str, Any], ttl_hours: int = 6):
        """Store exam session data"""
        try:
            key = f"session:{session_id}"
            self.redis_client.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(session_data, default=str)
            )
            
            logger.info(f"Stored session {session_id}")
            
        except Exception as e:
            logger.error(f"Error storing session: {e}")
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get exam session data"""
        try:
            key = f"session:{session_id}"
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving session: {e}")
            return None
    
    def update_session(self, session_id: str, updates: Dict[str, Any]):
        """Update specific fields in session data"""
        try:
            session = self.get_session(session_id)
            if session:
                session.update(updates)
                self.store_session(session_id, session)
                
        except Exception as e:
            logger.error(f"Error updating session: {e}")
    
    def cache_syllabus(self, exam_type: str, syllabus_data: Dict[str, Any], ttl_hours: int = 168):  # 7 days
        """Cache syllabus data (longer TTL since it changes less frequently)"""
        try:
            key = f"syllabus:{exam_type}"
            self.redis_client.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(syllabus_data, default=str)
            )
            
            logger.info(f"Cached syllabus for {exam_type}")
            
        except Exception as e:
            logger.error(f"Error caching syllabus: {e}")
    
    def get_cached_syllabus(self, exam_type: str) -> Optional[Dict[str, Any]]:
        """Get cached syllabus data"""
        try:
            key = f"syllabus:{exam_type}"
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached syllabus: {e}")
            return None
    
    def cache_user_data(self, user_id: str, user_data: Dict[str, Any], ttl_hours: int = 24):
        """Cache user data"""
        try:
            key = f"user:{user_id}"
            self.redis_client.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(user_data, default=str)
            )
            
        except Exception as e:
            logger.error(f"Error caching user data: {e}")
    
    def get_cached_user_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get cached user data"""
        try:
            key = f"user:{user_id}"
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached user data: {e}")
            return None
    
    def increment_counter(self, counter_name: str, ttl_hours: int = 24) -> int:
        """Increment a counter (useful for rate limiting, statistics)"""
        try:
            key = f"counter:{counter_name}"
            value = self.redis_client.incr(key)
            
            # Set expiry on first increment
            if value == 1:
                self.redis_client.expire(key, timedelta(hours=ttl_hours))
            
            return value
            
        except Exception as e:
            logger.error(f"Error incrementing counter: {e}")
            return 0
    
    def get_counter(self, counter_name: str) -> int:
        """Get counter value"""
        try:
            key = f"counter:{counter_name}"
            value = self.redis_client.get(key)
            return int(value) if value else 0
            
        except Exception as e:
            logger.error(f"Error getting counter: {e}")
            return 0
    
    def store_rate_limit(self, identifier: str, limit: int, window_minutes: int) -> bool:
        """Store rate limit information"""
        try:
            key = f"rate_limit:{identifier}"
            current = self.redis_client.get(key)
            
            if current is None:
                self.redis_client.setex(key, timedelta(minutes=window_minutes), 1)
                return True
            elif int(current) < limit:
                self.redis_client.incr(key)
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return False
    
    def cache_questions(self, cache_key: str, questions: list, ttl_hours: int = 12):
        """Cache generated questions for reuse"""
        try:
            key = f"questions:{cache_key}"
            self.redis_client.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(questions, default=str)
            )
            
            logger.info(f"Cached questions with key {cache_key}")
            
        except Exception as e:
            logger.error(f"Error caching questions: {e}")
    
    def get_cached_questions(self, cache_key: str) -> Optional[list]:
        """Get cached questions"""
        try:
            key = f"questions:{cache_key}"
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached questions: {e}")
            return None
    
    def invalidate_cache(self, pattern: str):
        """Invalidate cache entries matching pattern"""
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"Invalidated {len(keys)} cache entries")
                
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        try:
            info = self.redis_client.info()
            
            stats = {
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory_human', '0B'),
                'total_commands_processed': info.get('total_commands_processed', 0),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'uptime_in_seconds': info.get('uptime_in_seconds', 0)
            }
            
            # Calculate hit rate
            hits = stats['keyspace_hits']
            misses = stats['keyspace_misses']
            total_requests = hits + misses
            
            if total_requests > 0:
                stats['hit_rate'] = round((hits / total_requests) * 100, 2)
            else:
                stats['hit_rate'] = 0.0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    def cleanup_expired_tokens(self) -> int:
        """Clean up expired tokens (Redis handles this automatically, but useful for monitoring)"""
        try:
            pattern = "exam_token:*"
            keys = self.redis_client.keys(pattern)
            
            expired_count = 0
            for key in keys:
                data = self.redis_client.get(key)
                if data:
                    parsed_data = json.loads(data)
                    expires_at = datetime.fromisoformat(parsed_data['expires_at'])
                    if expires_at < datetime.utcnow():
                        self.redis_client.delete(key)
                        expired_count += 1
            
            if expired_count > 0:
                logger.info(f"Cleaned up {expired_count} expired tokens")
            
            return expired_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired tokens: {e}")
            return 0
    
    def close(self):
        """Close Redis connection"""
        if self.redis_client:
            self.redis_client.close()
            logger.info("Closed Redis connection")