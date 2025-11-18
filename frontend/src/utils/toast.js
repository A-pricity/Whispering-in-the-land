import { ElMessage, ElNotification } from 'element-plus'

/**
 * 显示成功消息
 * @param {string} message - 消息内容
 * @param {number} duration - 显示时长（毫秒）
 */
export function showSuccess(message, duration = 2000) {
  ElMessage({
    message,
    type: 'success',
    duration,
    showClose: true,
    grouping: true
  })
}

/**
 * 显示错误消息
 * @param {string} message - 消息内容
 * @param {number} duration - 显示时长（毫秒）
 */
export function showError(message, duration = 3000) {
  ElMessage({
    message,
    type: 'error',
    duration,
    showClose: true,
    grouping: true
  })
}

/**
 * 显示警告消息
 * @param {string} message - 消息内容
 * @param {number} duration - 显示时长（毫秒）
 */
export function showWarning(message, duration = 2500) {
  ElMessage({
    message,
    type: 'warning',
    duration,
    showClose: true,
    grouping: true
  })
}

/**
 * 显示信息消息
 * @param {string} message - 消息内容
 * @param {number} duration - 显示时长（毫秒）
 */
export function showInfo(message, duration = 2000) {
  ElMessage({
    message,
    type: 'info',
    duration,
    showClose: true,
    grouping: true
  })
}

/**
 * 显示加载消息
 * @param {string} message - 消息内容
 * @returns {object} 消息实例，可调用 close() 关闭
 */
export function showLoading(message = '加载中...') {
  return ElMessage({
    message,
    type: 'info',
    duration: 0,
    showClose: false,
    icon: 'Loading'
  })
}

/**
 * 显示通知
 * @param {object} options - 通知选项
 */
export function showNotification(options) {
  const defaultOptions = {
    duration: 4000,
    showClose: true,
    position: 'top-right'
  }
  
  ElNotification({
    ...defaultOptions,
    ...options
  })
}

/**
 * 从错误对象中提取错误消息
 * @param {object} error - 错误对象
 * @param {string} defaultMessage - 默认错误消息
 * @returns {string} 错误消息
 */
export function getErrorMessage(error, defaultMessage = '操作失败，请稍后重试') {
  if (error.response?.data?.detail) {
    return error.response.data.detail
  }
  if (error.response?.data?.message) {
    return error.response.data.message
  }
  if (error.message) {
    return error.message
  }
  return defaultMessage
}

/**
 * 显示 API 错误消息
 * @param {object} error - 错误对象
 * @param {string} defaultMessage - 默认错误消息
 */
export function showApiError(error, defaultMessage = '操作失败，请稍后重试') {
  const message = getErrorMessage(error, defaultMessage)
  showError(message)
}

export default {
  success: showSuccess,
  error: showError,
  warning: showWarning,
  info: showInfo,
  loading: showLoading,
  notification: showNotification,
  apiError: showApiError,
  getErrorMessage
}
