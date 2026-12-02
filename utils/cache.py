import os
import json
import redis

# connect to Upstash Redis using the URL from the environment (REDIS_URL on Render)
# the timeouts make sure a dead Redis fails fast instead of hanging the whole site
try:
    redis_client = redis.from_url(
        os.getenv("REDIS_URL"),
        decode_responses=True,        # returns strings instead of bytes
        socket_connect_timeout=2,     # give up connecting after 2 seconds
        socket_timeout=2,             # give up on a slow reply after 2 seconds
    )
except Exception:
    # if the URL is missing or invalid, run without a cache instead of crashing
    redis_client = None


def cache_set(key, value, expiry=300):
    """
    Save data to Redis cache.
    key    → unique identifier e.g. "items:page:1"
    value  → any Python dict or list (we convert to JSON string)
    expiry → how long to keep in seconds (default 5 minutes)
    If Redis is down, we silently skip caching so the site keeps working.
    """
    try:
        redis_client.setex(key, expiry, json.dumps(value))
    except Exception:
        pass


def cache_get(key):
    """
    Get data from Redis cache.
    Returns the data if found, None if not found, expired, or Redis is down.
    Returning None makes the app fall back to reading from the database.
    """
    try:
        data = redis_client.get(key)
        if data:
            return json.loads(data)      # convert JSON string back to Python dict
    except Exception:
        pass
    return None


def cache_delete(key):
    """
    Delete a specific cache entry.
    Used when data changes — e.g. new item posted, delete items cache
    so next request gets fresh data from database.
    """
    try:
        redis_client.delete(key)
    except Exception:
        pass


def cache_delete_pattern(pattern):
    """
    Delete all cache keys matching a pattern.
    e.g. cache_delete_pattern("items:*") deletes all item caches
    """
    try:
        keys = redis_client.keys(pattern)
        if keys:
            redis_client.delete(*keys)
    except Exception:
        pass
