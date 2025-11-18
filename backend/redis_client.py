"""
Redis连接池管理
"""
import redis
from redis.connection import ConnectionPool
from config import settings

# 创建Redis连接池
redis_pool = ConnectionPool.from_url(
    settings.REDIS_URL,
    max_connections=settings.REDIS_MAX_CONNECTIONS,
    decode_responses=True
)

# 创建Redis客户端
redis_client = redis.Redis(connection_pool=redis_pool)


def get_redis():
    """获取Redis客户端"""
    return redis_client


# 测试连接
def test_redis_connection():
    """测试Redis连接"""
    try:
        redis_client.ping()
        return True
    except Exception as e:
        print(f"Redis connection failed: {e}")
        return False
