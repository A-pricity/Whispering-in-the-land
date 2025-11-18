/**
 * 性能监控工具
 */

// 测量函数执行时间
export function measureTime(fn, label = 'Function') {
  return async function(...args) {
    const start = performance.now()
    const result = await fn.apply(this, args)
    const end = performance.now()
    console.log(`[Performance] ${label} took ${(end - start).toFixed(2)}ms`)
    return result
  }
}

// 节流函数（用于滚动、resize等高频事件）
export function throttle(fn, delay = 100) {
  let lastCall = 0
  return function(...args) {
    const now = Date.now()
    if (now - lastCall >= delay) {
      lastCall = now
      return fn.apply(this, args)
    }
  }
}

// 请求空闲回调（在浏览器空闲时执行）
export function requestIdleCallback(callback, options = {}) {
  if ('requestIdleCallback' in window) {
    return window.requestIdleCallback(callback, options)
  }
  // 降级方案
  return setTimeout(callback, 1)
}

// 取消空闲回调
export function cancelIdleCallback(id) {
  if ('cancelIdleCallback' in window) {
    return window.cancelIdleCallback(id)
  }
  return clearTimeout(id)
}
