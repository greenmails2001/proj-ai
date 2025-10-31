"""
Memory Mode Configuration and Utilities

This module defines memory modes for the 3-mode memory system and provides
utilities for working with memory mode configurations.

Week 1: BASIC mode implemented ✅
Week 2: ENHANCED mode implemented ✅
Week 3: MICROSERVICE mode to be implemented
"""

from enum import Enum
from typing import Dict, List, Optional


class MemoryMode(str, Enum):
    """
    Memory mode enumeration.

    Uses str mixin for JSON serialization compatibility.
    """
    BASIC = "basic"
    ENHANCED = "enhanced"
    MICROSERVICE = "microservice"


class MemoryModeConfig:
    """
    Configuration metadata for each memory mode.

    Provides feature flags, descriptions, and implementation status
    for each memory mode.
    """

    BASIC = {
        "name": "Basic",
        "description": "Simple memory storage with basic vector search",
        "icon": "📋",
        "features": [
            "crud",
            "basic_search",
            "per_user_storage"
        ],
        "implemented": True,
        "min_users": 0,
        "max_users": 50,
        "recommended_for": [
            "Small teams",
            "Personal use",
            "Development/testing"
        ]
    }

    ENHANCED = {
        "name": "Enhanced",
        "description": "Advanced memory with semantic search and fact extraction",
        "icon": "🚀",
        "features": [
            "crud",
            "semantic_search",
            "fact_extraction",
            "scope_hierarchy",
            "auto_categorization",
            "redis_caching"
        ],
        "implemented": True,  # Week 2 ✅
        "min_users": 10,
        "max_users": 100,
        "recommended_for": [
            "Medium teams",
            "Project-based work",
            "Knowledge management"
        ]
    }

    MICROSERVICE = {
        "name": "Microservice",
        "description": "External memory service for cross-service integration",
        "icon": "☁️",
        "features": [
            "all_enhanced_features",
            "cross_service_integration",
            "horizontal_scaling",
            "advanced_analytics",
            "multi_tenant_support",
            "high_availability"
        ],
        "implemented": False,  # Week 3
        "min_users": 50,
        "max_users": None,  # Unlimited with scaling
        "recommended_for": [
            "Large organizations",
            "Enterprise deployments",
            "200+ concurrent users",
            "Cross-service workflows"
        ]
    }

    @classmethod
    def get_all_modes(cls) -> Dict[str, dict]:
        """Get all mode configurations as a dictionary."""
        return {
            "basic": cls.BASIC,
            "enhanced": cls.ENHANCED,
            "microservice": cls.MICROSERVICE
        }

    @classmethod
    def get_implemented_modes(cls) -> List[str]:
        """Get list of implemented mode names."""
        return [
            mode for mode, config in cls.get_all_modes().items()
            if config.get("implemented", False)
        ]


def get_mode_config(mode: MemoryMode) -> dict:
    """
    Get configuration for a specific memory mode.

    Args:
        mode: MemoryMode enum value

    Returns:
        Configuration dictionary for the mode

    Example:
        >>> config = get_mode_config(MemoryMode.BASIC)
        >>> print(config["name"])
        "Basic"
    """
    mode_configs = {
        MemoryMode.BASIC: MemoryModeConfig.BASIC,
        MemoryMode.ENHANCED: MemoryModeConfig.ENHANCED,
        MemoryMode.MICROSERVICE: MemoryModeConfig.MICROSERVICE
    }
    return mode_configs.get(mode, MemoryModeConfig.BASIC)


def is_mode_implemented(mode: MemoryMode) -> bool:
    """
    Check if a memory mode is implemented.

    Args:
        mode: MemoryMode enum value

    Returns:
        True if mode is implemented, False otherwise

    Example:
        >>> is_mode_implemented(MemoryMode.BASIC)
        True
        >>> is_mode_implemented(MemoryMode.ENHANCED)
        False
    """
    config = get_mode_config(mode)
    return config.get("implemented", False)


def get_default_mode() -> MemoryMode:
    """
    Get the default memory mode.

    Returns:
        MemoryMode.BASIC (always the default)
    """
    return MemoryMode.BASIC


def validate_mode(mode_str: str) -> Optional[MemoryMode]:
    """
    Validate and convert a mode string to MemoryMode enum.

    Args:
        mode_str: String representation of mode (e.g., "basic", "enhanced")

    Returns:
        MemoryMode enum if valid, None if invalid

    Example:
        >>> mode = validate_mode("basic")
        >>> print(mode)
        MemoryMode.BASIC
        >>> invalid = validate_mode("invalid")
        >>> print(invalid)
        None
    """
    try:
        return MemoryMode(mode_str.lower())
    except (ValueError, AttributeError):
        return None


def get_recommended_mode(user_count: int) -> MemoryMode:
    """
    Get recommended memory mode based on user count.

    Args:
        user_count: Number of concurrent users

    Returns:
        Recommended MemoryMode

    Example:
        >>> get_recommended_mode(25)
        MemoryMode.BASIC
        >>> get_recommended_mode(75)
        MemoryMode.ENHANCED
        >>> get_recommended_mode(250)
        MemoryMode.MICROSERVICE
    """
    if user_count >= 50:
        return MemoryMode.MICROSERVICE
    elif user_count >= 10:
        return MemoryMode.ENHANCED
    else:
        return MemoryMode.BASIC


def mode_supports_feature(mode: MemoryMode, feature: str) -> bool:
    """
    Check if a memory mode supports a specific feature.

    Args:
        mode: MemoryMode enum value
        feature: Feature name to check (e.g., "semantic_search")

    Returns:
        True if mode supports the feature, False otherwise

    Example:
        >>> mode_supports_feature(MemoryMode.BASIC, "semantic_search")
        False
        >>> mode_supports_feature(MemoryMode.ENHANCED, "semantic_search")
        True
    """
    config = get_mode_config(mode)
    features = config.get("features", [])

    # Check direct feature match
    if feature in features:
        return True

    # Check if mode has "all_enhanced_features"
    if "all_enhanced_features" in features:
        enhanced_features = MemoryModeConfig.ENHANCED.get("features", [])
        return feature in enhanced_features

    return False
