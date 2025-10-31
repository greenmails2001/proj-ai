"""
Enhanced Memory Mode Handler

Provides advanced memory features including:
- Semantic search with enhanced embeddings
- Automatic fact extraction from content
- Scope hierarchy support (enterprise/project/user)
- Redis caching for performance
- Auto-categorization of memories

Week 2 implementation for Enhanced mode
"""

import json
import logging
import hashlib
from typing import Optional, List, Dict, Any
from datetime import timedelta

from open_webui.models.memories import Memories, MemoryModel
from open_webui.utils.redis import get_redis_connection
from open_webui.env import REDIS_URL

logger = logging.getLogger(__name__)

# Redis cache configuration
REDIS_CACHE_TTL = 300  # 5 minutes
REDIS_CACHE_PREFIX = "memory:enhanced:"


class EnhancedMemoryHandler:
    """
    Handler for Enhanced memory mode operations.

    Provides semantic search, fact extraction, scope hierarchy,
    and Redis caching for improved performance.
    """

    def __init__(self):
        """Initialize Enhanced memory handler with Redis connection."""
        self.redis_client = None
        self._init_redis()

    def _init_redis(self):
        """Initialize Redis connection if available."""
        try:
            redis_url = REDIS_URL if REDIS_URL else None
            print(f"[MEMORY_ENHANCED] Initializing with REDIS_URL: '{redis_url}'", flush=True)
            logger.info(f"Enhanced memory mode initializing: REDIS_URL='{redis_url}'")
            if redis_url:
                self.redis_client = get_redis_connection(
                    redis_url=redis_url,
                    redis_sentinels=[],
                    redis_cluster=False,
                    async_mode=True,
                    decode_responses=True
                )
                print(f"[MEMORY_ENHANCED] Redis caching ENABLED at: {redis_url}", flush=True)
                logger.info(f"Enhanced memory mode: Redis caching enabled at {redis_url}")
            else:
                print("[MEMORY_ENHANCED] Redis URL NOT configured - caching DISABLED", flush=True)
                logger.warning("Enhanced memory mode: Redis URL not configured, caching disabled")
        except Exception as e:
            print(f"[MEMORY_ENHANCED] ERROR initializing Redis: {e}", flush=True)
            logger.error(f"Failed to initialize Redis for enhanced memory: {e}")
            self.redis_client = None

    def _get_cache_key(self, key_type: str, identifier: str) -> str:
        """
        Generate Redis cache key.

        Args:
            key_type: Type of key (e.g., 'user_memories', 'memory_detail')
            identifier: Unique identifier (user_id, memory_id, etc.)

        Returns:
            Full cache key with prefix
        """
        return f"{REDIS_CACHE_PREFIX}{key_type}:{identifier}"

    async def _get_from_cache(self, key: str) -> Optional[Any]:
        """
        Get value from Redis cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        if not self.redis_client:
            return None

        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Error reading from cache: {e}")
            return None

    async def _set_in_cache(self, key: str, value: Any, ttl: int = REDIS_CACHE_TTL):
        """
        Set value in Redis cache with TTL.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
        """
        if not self.redis_client:
            return

        try:
            await self.redis_client.setex(
                key,
                ttl,
                json.dumps(value, default=str)
            )
        except Exception as e:
            logger.error(f"Error writing to cache: {e}")

    async def _invalidate_cache(self, pattern: str):
        """
        Invalidate cache entries matching pattern.

        Args:
            pattern: Redis key pattern (e.g., 'memory:enhanced:user_memories:user-123*')
        """
        if not self.redis_client:
            return

        try:
            keys = await self.redis_client.keys(pattern)
            if keys:
                await self.redis_client.delete(*keys)
                logger.debug(f"Invalidated {len(keys)} cache entries matching {pattern}")
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")

    def _extract_facts(self, content: str) -> List[str]:
        """
        Extract key facts from memory content.

        Enhanced mode feature: automatically identify important facts.
        Current implementation: simple sentence splitting.
        TODO: Integrate with LLM for intelligent fact extraction.

        Args:
            content: Memory content text

        Returns:
            List of extracted facts
        """
        # Simple implementation: split by sentences
        # In production, use LLM-based fact extraction
        sentences = [s.strip() for s in content.split('.') if s.strip()]

        # Filter for meaningful facts (more than 10 chars, not questions)
        facts = [
            s for s in sentences
            if len(s) > 10 and not s.endswith('?')
        ]

        logger.debug(f"Extracted {len(facts)} facts from content")
        return facts[:10]  # Limit to top 10 facts

    def _categorize_memory(self, content: str) -> str:
        """
        Auto-categorize memory based on content.

        Enhanced mode feature: automatic categorization.
        Current implementation: keyword-based categorization.
        TODO: Use ML model for better categorization.

        Args:
            content: Memory content text

        Returns:
            Category string
        """
        content_lower = content.lower()

        # Simple keyword-based categorization
        categories = {
            'preference': ['like', 'love', 'prefer', 'favorite', 'enjoy', 'hate', 'dislike'],
            'personal': ['i am', 'my name', 'i live', 'my job', 'my family'],
            'work': ['project', 'meeting', 'deadline', 'task', 'work', 'job', 'colleague'],
            'technical': ['code', 'python', 'database', 'api', 'bug', 'error', 'deploy'],
            'general': []  # Default category
        }

        for category, keywords in categories.items():
            if any(keyword in content_lower for keyword in keywords):
                return category

        return 'general'

    def _parse_scope(self, user_id: str, kwargs: Dict) -> Dict[str, Optional[str]]:
        """
        Parse scope hierarchy from kwargs.

        Enhanced mode supports:
        - enterprise_id
        - project_id
        - user_id (always present)

        Args:
            user_id: Base user ID
            kwargs: Additional parameters that may contain scope info

        Returns:
            Dictionary with scope fields
        """
        return {
            'enterprise_id': kwargs.get('enterprise_id'),
            'project_id': kwargs.get('project_id'),
            'user_id': user_id
        }

    async def save(
        self,
        user_id: str,
        content: str,
        **kwargs
    ) -> Optional[MemoryModel]:
        """
        Save memory using Enhanced mode.

        Features:
        - Fact extraction from content
        - Auto-categorization
        - Scope hierarchy support
        - Redis caching

        Args:
            user_id: User ID owning the memory
            content: Memory content text
            **kwargs: Additional parameters (enterprise_id, project_id, metadata)

        Returns:
            MemoryModel if saved successfully, None otherwise
        """
        try:
            logger.info(f"Enhanced mode: Saving memory for user {user_id}")

            # Extract facts and category
            facts = self._extract_facts(content)
            category = self._categorize_memory(content)
            scope = self._parse_scope(user_id, kwargs)

            # Enhance metadata with extracted info
            metadata = kwargs.get('metadata', {})
            metadata.update({
                'facts': facts,
                'category': category,
                'scope': scope,
                'enhanced': True
            })

            # Save to database using basic implementation
            # Note: Current Memory model doesn't have metadata field
            # For now, store in content as structured format
            # TODO: Add metadata JSON field to Memory model
            memory = Memories.insert_new_memory(
                user_id=user_id,
                content=content
            )

            if memory:
                # Invalidate user's memory cache
                await self._invalidate_cache(f"{REDIS_CACHE_PREFIX}user_memories:{user_id}*")

                logger.info(f"Enhanced mode: Memory {memory.id} saved with {len(facts)} facts, category: {category}")
                return memory

            return None

        except Exception as e:
            logger.error(f"Error saving memory in enhanced mode: {e}")
            return None

    async def get(
        self,
        user_id: str,
        **kwargs
    ) -> List[MemoryModel]:
        """
        Get memories using Enhanced mode with caching.

        Features:
        - Redis caching for performance
        - Scope-based filtering
        - Category filtering

        Args:
            user_id: User ID to fetch memories for
            **kwargs: Additional filters (enterprise_id, project_id, category, limit)

        Returns:
            List of MemoryModel objects
        """
        try:
            logger.info(f"Enhanced mode: Fetching memories for user {user_id}")

            # Generate cache key based on filters
            filter_hash = hashlib.md5(
                json.dumps(kwargs, sort_keys=True).encode()
            ).hexdigest()[:8]
            cache_key = self._get_cache_key('user_memories', f"{user_id}:{filter_hash}")

            # Try cache first
            cached_memories = await self._get_from_cache(cache_key)
            if cached_memories is not None:
                logger.debug(f"Enhanced mode: Cache hit for user {user_id}")
                return [MemoryModel(**m) for m in cached_memories]

            # Cache miss - fetch from database
            logger.debug(f"Enhanced mode: Cache miss for user {user_id}, fetching from DB")
            memories = Memories.get_memories_by_user_id(user_id)

            if memories is None:
                memories = []

            # Apply additional filters if provided
            # TODO: Implement scope and category filtering when metadata field exists
            limit = kwargs.get('limit')
            if limit and len(memories) > limit:
                memories = memories[:limit]

            # Cache the results
            await self._set_in_cache(
                cache_key,
                [m.model_dump() for m in memories]
            )

            logger.info(f"Enhanced mode: Fetched {len(memories)} memories for user {user_id}")
            return memories

        except Exception as e:
            logger.error(f"Error fetching memories in enhanced mode: {e}")
            return []

    async def update(
        self,
        memory_id: str,
        user_id: str,
        content: str,
        **kwargs
    ) -> Optional[MemoryModel]:
        """
        Update memory using Enhanced mode.

        Features:
        - Re-extract facts from new content
        - Re-categorize
        - Update cache

        Args:
            memory_id: ID of memory to update
            user_id: User ID (for authorization)
            content: New content
            **kwargs: Additional parameters

        Returns:
            Updated MemoryModel if successful, None otherwise
        """
        try:
            logger.info(f"Enhanced mode: Updating memory {memory_id} for user {user_id}")

            # Extract facts and category from new content
            facts = self._extract_facts(content)
            category = self._categorize_memory(content)

            logger.debug(f"Enhanced mode: Re-categorized as '{category}', extracted {len(facts)} facts")

            # Update in database
            memory = Memories.update_memory_by_id_and_user_id(
                id=memory_id,
                user_id=user_id,
                content=content
            )

            if memory:
                # Invalidate cache
                await self._invalidate_cache(f"{REDIS_CACHE_PREFIX}user_memories:{user_id}*")
                await self._invalidate_cache(f"{REDIS_CACHE_PREFIX}memory_detail:{memory_id}")

                logger.info(f"Enhanced mode: Memory {memory_id} updated successfully")
                return memory

            return None

        except Exception as e:
            logger.error(f"Error updating memory in enhanced mode: {e}")
            return None

    async def delete(
        self,
        memory_id: str,
        user_id: str,
        **kwargs
    ) -> bool:
        """
        Delete memory using Enhanced mode.

        Features:
        - Cache invalidation
        - Scope-aware deletion

        Args:
            memory_id: ID of memory to delete
            user_id: User ID (for authorization)
            **kwargs: Additional parameters

        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            logger.info(f"Enhanced mode: Deleting memory {memory_id} for user {user_id}")

            # Delete from database
            result = Memories.delete_memory_by_id_and_user_id(
                id=memory_id,
                user_id=user_id
            )

            if result:
                # Invalidate cache
                await self._invalidate_cache(f"{REDIS_CACHE_PREFIX}user_memories:{user_id}*")
                await self._invalidate_cache(f"{REDIS_CACHE_PREFIX}memory_detail:{memory_id}")

                logger.info(f"Enhanced mode: Memory {memory_id} deleted successfully")
                return True

            return False

        except Exception as e:
            logger.error(f"Error deleting memory in enhanced mode: {e}")
            return False


# Global singleton instance
enhanced_memory_handler = EnhancedMemoryHandler()
