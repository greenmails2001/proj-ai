"""
Memory Mode Service - Central routing for dual-mode memory system

This service routes memory operations to the appropriate handler based on
the user's configured memory mode (Basic, Enhanced, or Microservice).

Week 1: Routes to Basic mode (existing implementation)
Week 2: Routes to Enhanced mode when implemented
Week 3: Routes to Microservice mode when implemented
"""

import logging
from typing import Optional, List

from open_webui.models.users import Users, UserModel
from open_webui.models.memories import Memories, MemoryModel
from open_webui.utils.memory_mode import (
    MemoryMode,
    get_default_mode,
    validate_mode,
    is_mode_implemented,
    get_mode_config
)
from open_webui.services.memory_enhanced import enhanced_memory_handler

logger = logging.getLogger(__name__)

# Log Enhanced Memory Handler initialization
logger.info(f"Memory Service: Enhanced handler loaded, Redis client status: {'enabled' if enhanced_memory_handler.redis_client else 'disabled'}")


class MemoryModeService:
    """
    Central service for routing memory operations based on user's memory mode.

    Provides:
    - User memory mode lookup and caching
    - Operation routing to appropriate handler (Basic/Enhanced/Microservice)
    - Graceful fallback to Basic mode for unimplemented modes
    """

    def __init__(self):
        """Initialize the memory mode service."""
        self._mode_cache = {}  # Simple in-memory cache for user modes

    def get_user_memory_mode(self, user_id: str) -> MemoryMode:
        """
        Get the configured memory mode for a user.

        Looks up mode in user.settings.memory.mode with fallback to Basic.
        Results are cached to avoid repeated database queries.

        Args:
            user_id: User ID to look up

        Returns:
            MemoryMode enum (BASIC, ENHANCED, or MICROSERVICE)

        Example:
            >>> mode = service.get_user_memory_mode("user-123")
            >>> print(mode)
            MemoryMode.BASIC
        """
        # Check cache first
        if user_id in self._mode_cache:
            return self._mode_cache[user_id]

        try:
            # Fetch user from database
            user: Optional[UserModel] = Users.get_user_by_id(user_id)

            if not user or not user.settings:
                # No settings found, use default
                default_mode = get_default_mode()
                self._mode_cache[user_id] = default_mode
                return default_mode

            # Extract memory mode from settings
            memory_settings = user.settings.get("memory", {}) if isinstance(user.settings, dict) else {}
            mode_str = memory_settings.get("mode", "basic")

            # Validate and convert to enum
            mode = validate_mode(mode_str)

            if mode is None:
                # Invalid mode string, use default
                logger.warning(f"Invalid memory mode '{mode_str}' for user {user_id}, using default")
                mode = get_default_mode()

            # Cache and return
            self._mode_cache[user_id] = mode
            return mode

        except Exception as e:
            logger.error(f"Error fetching memory mode for user {user_id}: {e}")
            return get_default_mode()

    def invalidate_cache(self, user_id: str):
        """
        Invalidate cached memory mode for a user.

        Call this when admin updates a user's memory mode to ensure
        fresh lookup on next operation.

        Args:
            user_id: User ID to invalidate
        """
        if user_id in self._mode_cache:
            del self._mode_cache[user_id]

    async def save_memory(
        self,
        user_id: str,
        content: str,
        **kwargs
    ) -> Optional[MemoryModel]:
        """
        Save a memory using the appropriate handler for user's mode.

        Routes to:
        - Basic: Memories.insert_new_memory()
        - Enhanced: enhanced_handler.save() (Week 2)
        - Microservice: microservice_handler.save() (Week 3)

        Args:
            user_id: User ID owning the memory
            content: Memory content text
            **kwargs: Additional parameters for future modes

        Returns:
            MemoryModel if saved successfully, None otherwise

        Example:
            >>> memory = await service.save_memory("user-123", "User loves Python")
            >>> print(memory.id)
            "abc-123-def"
        """
        mode = self.get_user_memory_mode(user_id)

        logger.info(f"Saving memory for user {user_id} using mode {mode.value}")

        # Route to appropriate handler based on mode
        if mode == MemoryMode.BASIC:
            return self._save_basic(user_id, content, **kwargs)

        elif mode == MemoryMode.ENHANCED:
            if is_mode_implemented(mode):
                return await self._save_enhanced(user_id, content, **kwargs)
            else:
                # Fallback to basic if not yet implemented
                logger.warning(f"Enhanced mode not implemented, falling back to Basic for user {user_id}")
                return self._save_basic(user_id, content, **kwargs)

        elif mode == MemoryMode.MICROSERVICE:
            if is_mode_implemented(mode):
                return await self._save_microservice(user_id, content, **kwargs)
            else:
                # Fallback to basic if not yet implemented
                logger.warning(f"Microservice mode not implemented, falling back to Basic for user {user_id}")
                return self._save_basic(user_id, content, **kwargs)

        else:
            # Unknown mode, fallback to basic
            logger.error(f"Unknown memory mode {mode}, falling back to Basic")
            return self._save_basic(user_id, content, **kwargs)

    async def get_memories(
        self,
        user_id: str,
        **kwargs
    ) -> List[MemoryModel]:
        """
        Get all memories for a user using the appropriate handler.

        Routes to:
        - Basic: Memories.get_memories_by_user_id()
        - Enhanced: enhanced_handler.get() (Week 2)
        - Microservice: microservice_handler.get() (Week 3)

        Args:
            user_id: User ID to fetch memories for
            **kwargs: Additional parameters for future modes (e.g., filters, pagination)

        Returns:
            List of MemoryModel objects

        Example:
            >>> memories = await service.get_memories("user-123")
            >>> print(len(memories))
            5
        """
        mode = self.get_user_memory_mode(user_id)

        logger.info(f"Fetching memories for user {user_id} using mode {mode.value}")

        # Route to appropriate handler based on mode
        if mode == MemoryMode.BASIC:
            return self._get_basic(user_id, **kwargs)

        elif mode == MemoryMode.ENHANCED:
            if is_mode_implemented(mode):
                return await self._get_enhanced(user_id, **kwargs)
            else:
                logger.warning(f"Enhanced mode not implemented, falling back to Basic for user {user_id}")
                return self._get_basic(user_id, **kwargs)

        elif mode == MemoryMode.MICROSERVICE:
            if is_mode_implemented(mode):
                return await self._get_microservice(user_id, **kwargs)
            else:
                logger.warning(f"Microservice mode not implemented, falling back to Basic for user {user_id}")
                return self._get_basic(user_id, **kwargs)

        else:
            logger.error(f"Unknown memory mode {mode}, falling back to Basic")
            return self._get_basic(user_id, **kwargs)

    async def update_memory(
        self,
        memory_id: str,
        user_id: str,
        content: str,
        **kwargs
    ) -> Optional[MemoryModel]:
        """
        Update an existing memory using the appropriate handler.

        Args:
            memory_id: ID of memory to update
            user_id: User ID (for authorization)
            content: New content
            **kwargs: Additional parameters for future modes

        Returns:
            Updated MemoryModel if successful, None otherwise
        """
        mode = self.get_user_memory_mode(user_id)

        logger.info(f"Updating memory {memory_id} for user {user_id} using mode {mode.value}")

        if mode == MemoryMode.BASIC:
            return self._update_basic(memory_id, user_id, content, **kwargs)

        elif mode == MemoryMode.ENHANCED:
            if is_mode_implemented(mode):
                return await self._update_enhanced(memory_id, user_id, content, **kwargs)
            else:
                logger.warning(f"Enhanced mode not implemented, falling back to Basic")
                return self._update_basic(memory_id, user_id, content, **kwargs)

        elif mode == MemoryMode.MICROSERVICE:
            if is_mode_implemented(mode):
                return await self._update_microservice(memory_id, user_id, content, **kwargs)
            else:
                logger.warning(f"Microservice mode not implemented, falling back to Basic")
                return self._update_basic(memory_id, user_id, content, **kwargs)

        else:
            logger.error(f"Unknown memory mode {mode}, falling back to Basic")
            return self._update_basic(memory_id, user_id, content, **kwargs)

    async def delete_memory(
        self,
        memory_id: str,
        user_id: str,
        **kwargs
    ) -> bool:
        """
        Delete a memory using the appropriate handler.

        Args:
            memory_id: ID of memory to delete
            user_id: User ID (for authorization)
            **kwargs: Additional parameters for future modes

        Returns:
            True if deleted successfully, False otherwise
        """
        mode = self.get_user_memory_mode(user_id)

        logger.info(f"Deleting memory {memory_id} for user {user_id} using mode {mode.value}")

        if mode == MemoryMode.BASIC:
            return self._delete_basic(memory_id, user_id, **kwargs)

        elif mode == MemoryMode.ENHANCED:
            if is_mode_implemented(mode):
                return await self._delete_enhanced(memory_id, user_id, **kwargs)
            else:
                logger.warning(f"Enhanced mode not implemented, falling back to Basic")
                return self._delete_basic(memory_id, user_id, **kwargs)

        elif mode == MemoryMode.MICROSERVICE:
            if is_mode_implemented(mode):
                return await self._delete_microservice(memory_id, user_id, **kwargs)
            else:
                logger.warning(f"Microservice mode not implemented, falling back to Basic")
                return self._delete_basic(memory_id, user_id, **kwargs)

        else:
            logger.error(f"Unknown memory mode {mode}, falling back to Basic")
            return self._delete_basic(memory_id, user_id, **kwargs)

    # ========================================================================
    # BASIC MODE HANDLERS (Week 1 - Implemented)
    # ========================================================================

    def _save_basic(self, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """Save memory using basic mode (existing WebUI implementation)."""
        try:
            return Memories.insert_new_memory(user_id=user_id, content=content)
        except Exception as e:
            logger.error(f"Error saving memory in basic mode: {e}")
            return None

    def _get_basic(self, user_id: str, **kwargs) -> List[MemoryModel]:
        """Get memories using basic mode (existing WebUI implementation)."""
        try:
            result = Memories.get_memories_by_user_id(user_id)
            return result if result is not None else []
        except Exception as e:
            logger.error(f"Error fetching memories in basic mode: {e}")
            return []

    def _update_basic(self, memory_id: str, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """Update memory using basic mode (existing WebUI implementation)."""
        try:
            return Memories.update_memory_by_id_and_user_id(
                id=memory_id,
                user_id=user_id,
                content=content
            )
        except Exception as e:
            logger.error(f"Error updating memory in basic mode: {e}")
            return None

    def _delete_basic(self, memory_id: str, user_id: str, **kwargs) -> bool:
        """Delete memory using basic mode (existing WebUI implementation)."""
        try:
            return Memories.delete_memory_by_id_and_user_id(id=memory_id, user_id=user_id)
        except Exception as e:
            logger.error(f"Error deleting memory in basic mode: {e}")
            return False

    # ========================================================================
    # ENHANCED MODE HANDLERS (Week 2 - Implemented)
    # ========================================================================

    async def _save_enhanced(self, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """
        Save memory using enhanced mode.

        Features:
        - Semantic search integration
        - Auto fact extraction
        - Scope hierarchy (enterprise/project/user)
        - Redis caching
        """
        return await enhanced_memory_handler.save(user_id, content, **kwargs)

    async def _get_enhanced(self, user_id: str, **kwargs) -> List[MemoryModel]:
        """Get memories using enhanced mode with caching and scope filtering."""
        return await enhanced_memory_handler.get(user_id, **kwargs)

    async def _update_enhanced(self, memory_id: str, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """Update memory using enhanced mode with re-categorization."""
        return await enhanced_memory_handler.update(memory_id, user_id, content, **kwargs)

    async def _delete_enhanced(self, memory_id: str, user_id: str, **kwargs) -> bool:
        """Delete memory using enhanced mode with cache invalidation."""
        return await enhanced_memory_handler.delete(memory_id, user_id, **kwargs)

    # ========================================================================
    # MICROSERVICE MODE HANDLERS (Week 3 - To be implemented)
    # ========================================================================

    def _save_microservice(self, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """
        Save memory using microservice mode.

        Week 3 implementation will include:
        - HTTP call to external memory service
        - Cross-service integration
        - Horizontal scaling support
        """
        raise NotImplementedError("Microservice mode will be implemented in Week 3")

    def _get_microservice(self, user_id: str, **kwargs) -> List[MemoryModel]:
        """Get memories using microservice mode (Week 3)."""
        raise NotImplementedError("Microservice mode will be implemented in Week 3")

    def _update_microservice(self, memory_id: str, user_id: str, content: str, **kwargs) -> Optional[MemoryModel]:
        """Update memory using microservice mode (Week 3)."""
        raise NotImplementedError("Microservice mode will be implemented in Week 3")

    def _delete_microservice(self, memory_id: str, user_id: str, **kwargs) -> bool:
        """Delete memory using microservice mode (Week 3)."""
        raise NotImplementedError("Microservice mode will be implemented in Week 3")


# Global singleton instance
memory_mode_service = MemoryModeService()
