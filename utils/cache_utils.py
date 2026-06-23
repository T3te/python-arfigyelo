# utils/cache_utils.py
"""
Egyszerű memória cache autocomplete eredményekhez és tokenekhez.
"""
import time
from typing import Optional, Dict, Any
from threading import Lock

# Global cache store
_cache: Dict[str, Dict[str, Any]] = {}
_cache_lock = Lock()


def get_cached(key: str, ttl: int = 300) -> Optional[Any]:
    """
    Visszaad egy cache-elt értéket, ha létezik és nem járt le.
    
    Args:
        key: Cache kulcs
        ttl: Time-to-live másodpercben (default: 5 perc)
    
    Returns:
        Cache-elt érték vagy None ha nincs/lejárt
    """
    with _cache_lock:
        if key in _cache:
            entry = _cache[key]
            if time.time() - entry['timestamp'] < ttl:
                return entry['value']
            else:
                # Lejárt, töröljük
                del _cache[key]
    return None


def set_cached(key: str, value: Any) -> None:
    """
    Eltárol egy értéket a cache-ben.
    
    Args:
        key: Cache kulcs
        value: Eltárolandó érték
    """
    with _cache_lock:
        _cache[key] = {
            'value': value,
            'timestamp': time.time()
        }


def clear_cache() -> None:
    """Törli az összes cache-t."""
    with _cache_lock:
        _cache.clear()


def get_cache_stats() -> Dict[str, int]:
    """Cache statisztika."""
    with _cache_lock:
        return {
            'entries': len(_cache),
            'keys': list(_cache.keys())
        }
