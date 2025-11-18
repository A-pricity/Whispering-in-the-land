/**
 * 简单的内存缓存实现
 * 用于缓存 API 响应数据
 */

class CacheManager {
  constructor() {
    this.cache = new Map()
    this.timestamps = new Map()
  }

  /**
   * 设置缓存
   * @param {string} key - 缓存键
   * @param {any} value - 缓存值
   * @param {number} ttl - 过期时间（毫秒），默认 5 分钟
   */
  set(key, value, ttl = 5 * 60 * 1000) {
    this.cache.set(key, value)
    this.timestamps.set(key, Date.now() + ttl)
  }

  /**
   * 获取缓存
   * @param {string} key - 缓存键
   * @returns {any|null} 缓存值或 null
   */
  get(key) {
    const timestamp = this.timestamps.get(key)
    
    // 检查是否过期
    if (!timestamp || Date.now() > timestamp) {
      this.delete(key)
      return null
    }
    
    return this.cache.get(key)
  }

  /**
   * 删除缓存
   * @param {string} key - 缓存键
   */
  delete(key) {
    this.cache.delete(key)
    this.timestamps.delete(key)
  }

  /**
   * 清空所有缓存
   */
  clear() {
    this.cache.clear()
    this.timestamps.clear()
  }

  /**
   * 检查缓存是否存在且未过期
   * @param {string} key - 缓存键
   * @returns {boolean}
   */
  has(key) {
    const timestamp = this.timestamps.get(key)
    if (!timestamp || Date.now() > timestamp) {
      this.delete(key)
      return false
    }
    return this.cache.has(key)
  }

  /**
   * 清理过期缓存
   */
  cleanup() {
    const now = Date.now()
    for (const [key, timestamp] of this.timestamps.entries()) {
      if (now > timestamp) {
        this.delete(key)
      }
    }
  }
}

// 创建全局缓存实例
const cacheManager = new CacheManager()

// 定期清理过期缓存（每 10 分钟）
setInterval(() => {
  cacheManager.cleanup()
}, 10 * 60 * 1000)

export default cacheManager
