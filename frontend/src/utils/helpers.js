/**
 * 格式化日期时间
 */
export function formatDateTime(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

/**
 * 格式化日期
 */
export function formatDate(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

/**
 * 脱敏API密钥
 */
export function maskApiKey(key) {
  if (!key || key.length < 8) return key
  return `${key.substring(0, 4)}...${key.substring(key.length - 4)}`
}

/**
 * 脱敏邮箱
 */
export function maskEmail(email) {
  if (!email) return ''
  const [username, domain] = email.split('@')
  if (username.length <= 3) {
    return `${username[0]}***@${domain}`
  }
  return `${username.substring(0, 3)}***@${domain}`
}

/**
 * 文件大小格式化
 */
export function formatFileSize(bytes) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

/**
 * 生成随机颜色
 */
export function randomColor() {
  return '#' + Math.floor(Math.random() * 16777215).toString(16)
}

/**
 * 防抖函数
 */
export function debounce(fn, delay = 300) {
  let timer = null
  return function (...args) {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      fn.apply(this, args)
    }, delay)
  }
}

/**
 * 节流函数
 */
export function throttle(fn, delay = 300) {
  let lastTime = 0
  return function (...args) {
    const now = Date.now()
    if (now - lastTime >= delay) {
      fn.apply(this, args)
      lastTime = now
    }
  }
}

/**
 * 深拷贝
 */
export function deepClone(obj) {
  if (obj === null || typeof obj !== 'object') return obj
  if (obj instanceof Date) return new Date(obj)
  if (obj instanceof Array) return obj.map(item => deepClone(item))
  
  const clonedObj = {}
  for (const key in obj) {
    if (obj.hasOwnProperty(key)) {
      clonedObj[key] = deepClone(obj[key])
    }
  }
  return clonedObj
}

/**
 * 下载文件
 */
export function downloadFile(url, filename) {
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

/**
 * 复制到剪贴板
 */
export async function copyToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch (error) {
    console.error('复制失败:', error)
    return false
  }
}

/**
 * 格式化选择题选项
 * 将不同格式的选项统一转换为数组格式 [{key: 'A', value: '选项内容'}]
 * 
 * @param {Object|Array} options - 选项数据
 * @returns {Array} 格式化后的选项数组
 */
export function formatQuizOptions(options) {
  if (!options) return []
  
  // 如果已经是数组格式 [{key: 'A', value: '选项A'}]
  if (Array.isArray(options)) {
    // 检查数组元素是否已经是对象格式
    if (options.length > 0 && typeof options[0] === 'object' && 'key' in options[0]) {
      return options
    }
    // 如果是简单数组 ['选项A', '选项B']，转换为对象数组
    return options.map((value, index) => ({
      key: String.fromCharCode(65 + index), // A, B, C, D...
      value: String(value)
    }))
  }
  
  // 如果是对象格式 {A: '选项A', B: '选项B'}
  if (typeof options === 'object') {
    return Object.entries(options)
      .sort(([keyA], [keyB]) => keyA.localeCompare(keyB)) // 按key排序
      .map(([key, value]) => ({
        key,
        value: String(value)
      }))
  }
  
  return []
}

/**
 * 将选项数组转换为对象格式
 * [{key: 'A', value: '选项A'}] => {A: '选项A', B: '选项B'}
 * 
 * @param {Array} options - 选项数组
 * @returns {Object} 对象格式的选项
 */
export function optionsArrayToObject(options) {
  if (!Array.isArray(options)) return {}
  
  const result = {}
  options.forEach(option => {
    if (option && typeof option === 'object' && option.key) {
      result[option.key] = option.value
    }
  })
  return result
}
