"""
Model caching for improved performance.

This module provides session-based caching of model lists fetched from
provider APIs. Reduces API calls and improves UI responsiveness.

Classes:
    ModelCache: In-memory cache for model lists
"""

import time
from typing import Dict, List, Optional, Tuple
from tavern_cli.models.model_info import ModelInfo
from tavern_cli.api.model_fetcher import fetch_models, ModelFetchError


class ModelCache:
    """
    In-memory cache for fetched model lists.

    Caches model lists per provider with configurable expiry time.
    Reduces redundant API calls during a session.

    Attributes:
        cache_duration: Time in seconds before cache expires (default: 3600)
        _cache: Internal storage of cached models

    Example:
        >>> cache = ModelCache(cache_duration=3600)
        >>> models = await cache.get_models("openai", api_key="sk-...")
        >>> # Second call uses cache, no API request
        >>> models = await cache.get_models("openai", api_key="sk-...")
    """

    def __init__(self, cache_duration: int = 3600):
        """
        Initialize model cache.

        Args:
            cache_duration: Seconds before cache expires (default: 1 hour)
        """
        self.cache_duration = cache_duration
        # Cache format: {provider: (models, timestamp)}
        self._cache: Dict[str, Tuple[List[ModelInfo], float]] = {}

    def get_models(
        self,
        provider: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        force_refresh: bool = False
    ) -> Optional[List[ModelInfo]]:
        """
        Get cached models for a provider.

        Returns cached models if available and not expired.
        Returns None if cache miss or expired.

        Args:
            provider: Provider name
            api_key: API key (for cache key)
            endpoint: Endpoint URL (for cache key)
            force_refresh: If True, ignore cache and return None

        Returns:
            Cached model list or None if not cached/expired

        Example:
            >>> models = cache.get_models("openai", api_key="sk-...")
            >>> if models is None:
            ...     models = await fetch_models("openai", api_key="sk-...")
            ...     cache.set_models("openai", models, api_key="sk-...")
        """
        if force_refresh:
            return None

        # Create cache key from provider and auth info
        cache_key = self._make_cache_key(provider, api_key, endpoint)

        if cache_key not in self._cache:
            return None

        models, timestamp = self._cache[cache_key]

        # Check if cache expired
        if time.time() - timestamp > self.cache_duration:
            # Expired, remove from cache
            del self._cache[cache_key]
            return None

        return models

    def set_models(
        self,
        provider: str,
        models: List[ModelInfo],
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None
    ) -> None:
        """
        Store models in cache.

        Args:
            provider: Provider name
            models: List of ModelInfo objects to cache
            api_key: API key (for cache key)
            endpoint: Endpoint URL (for cache key)

        Example:
            >>> models = await fetch_models("openai", api_key="sk-...")
            >>> cache.set_models("openai", models, api_key="sk-...")
        """
        cache_key = self._make_cache_key(provider, api_key, endpoint)
        self._cache[cache_key] = (models, time.time())

    async def get_or_fetch(
        self,
        provider: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        force_refresh: bool = False
    ) -> List[ModelInfo]:
        """
        Get models from cache or fetch from API.

        Convenience method that handles cache logic and fetching.

        Args:
            provider: Provider name
            api_key: API key for authentication
            endpoint: Endpoint URL (for compatible provider)
            force_refresh: If True, bypass cache and force fetch

        Returns:
            List of ModelInfo objects

        Raises:
            ModelFetchError: If fetching fails

        Example:
            >>> cache = ModelCache()
            >>> models = await cache.get_or_fetch("openai", api_key="sk-...")
            >>> # Uses cache on second call
            >>> models = await cache.get_or_fetch("openai", api_key="sk-...")
        """
        # Try cache first
        if not force_refresh:
            cached = self.get_models(provider, api_key, endpoint)
            if cached is not None:
                return cached

        # Cache miss or refresh requested, fetch from API
        models = await fetch_models(provider, api_key, endpoint)

        # Store in cache
        self.set_models(provider, models, api_key, endpoint)

        return models

    def clear(self, provider: Optional[str] = None) -> None:
        """
        Clear cached models.

        Args:
            provider: If specified, clear only this provider's cache.
                     If None, clear entire cache.

        Example:
            >>> cache.clear("openai")  # Clear OpenAI models only
            >>> cache.clear()          # Clear all cached models
        """
        if provider is None:
            self._cache.clear()
        else:
            # Remove all cache entries for this provider
            keys_to_remove = [
                key for key in self._cache.keys()
                if key.startswith(f"{provider}:")
            ]
            for key in keys_to_remove:
                del self._cache[key]

    def is_cached(
        self,
        provider: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None
    ) -> bool:
        """
        Check if models are cached for a provider.

        Args:
            provider: Provider name
            api_key: API key (for cache key)
            endpoint: Endpoint URL (for cache key)

        Returns:
            True if cached and not expired, False otherwise

        Example:
            >>> if cache.is_cached("openai", api_key="sk-..."):
            ...     print("Models are cached")
        """
        return self.get_models(provider, api_key, endpoint) is not None

    def _make_cache_key(
        self,
        provider: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None
    ) -> str:
        """
        Create cache key from provider and auth info.

        Args:
            provider: Provider name
            api_key: API key
            endpoint: Endpoint URL

        Returns:
            Cache key string
        """
        # Include last 8 chars of API key for uniqueness
        # (different keys might have different model access)
        key_suffix = ""
        if api_key:
            key_suffix = f":{api_key[-8:]}"
        elif endpoint:
            key_suffix = f":{endpoint}"

        return f"{provider}{key_suffix}"


# Global cache instance for easy access
_global_cache: Optional[ModelCache] = None


def get_global_cache() -> ModelCache:
    """
    Get the global model cache instance.

    Creates a singleton cache on first call.

    Returns:
        Global ModelCache instance

    Example:
        >>> cache = get_global_cache()
        >>> models = await cache.get_or_fetch("openai", api_key="sk-...")
    """
    global _global_cache
    if _global_cache is None:
        _global_cache = ModelCache()
    return _global_cache
