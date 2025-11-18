/**
 * API密钥检查 Composable
 * 用于检查用户是否配置了必要的API密钥
 */
import { ref } from 'vue'
import { ElMessageBox } from 'element-plus'
import { useRouter } from 'vue-router'
import api from '@/utils/api'

export function useApiKeyCheck() {
  const router = useRouter()
  const checking = ref(false)

  /**
   * 检查API密钥状态
   * @param {string} functionType - 功能类型 ('text_generation' 或 'image_generation')
   * @param {boolean} showDialog - 是否显示提示对话框
   * @returns {Promise<boolean>} - 是否已配置
   */
  async function checkApiKey(functionType = 'text_generation', showDialog = true) {
    checking.value = true
    
    try {
      const response = await api.get('/api-keys/check/status')
      const status = response.data
      
      const isConfigured = status[functionType]?.configured || false
      
      if (!isConfigured && showDialog) {
        await ElMessageBox.confirm(
          `检测到您还未配置${functionType === 'text_generation' ? '文本生成' : '图像生成'}功能的API密钥。\n\n使用AI功能需要先配置API密钥，是否现在去配置？`,
          '需要配置API密钥',
          {
            confirmButtonText: '去配置',
            cancelButtonText: '稍后配置',
            type: 'warning',
            center: true
          }
        )
        
        // 用户点击了"去配置"
        router.push({ name: 'ApiKeys' })
        return false
      }
      
      return isConfigured
      
    } catch (error) {
      if (error !== 'cancel') {
        console.error('检查API密钥状态失败:', error)
      }
      return false
    } finally {
      checking.value = false
    }
  }

  /**
   * 检查文本生成API密钥
   */
  async function checkTextGenerationKey(showDialog = true) {
    return await checkApiKey('text_generation', showDialog)
  }

  /**
   * 检查图像生成API密钥
   */
  async function checkImageGenerationKey(showDialog = true) {
    return await checkApiKey('image_generation', showDialog)
  }

  /**
   * 获取已配置的服务商列表
   * @param {string} functionType - 功能类型
   * @returns {Promise<string[]>} - 已配置的服务商列表
   */
  async function getConfiguredProviders(functionType = 'image_generation') {
    try {
      const response = await api.get('/api-keys')
      const keys = response.data.keys || []
      
      // 将 functionType 转换为大写以匹配数据库格式
      const functionTypeUpper = functionType.toUpperCase()
      
      // 筛选出指定功能类型且已激活的密钥
      const configuredProviders = keys
        .filter(key => key.function_type === functionTypeUpper && key.is_active)
        .map(key => key.provider.toLowerCase())
      
      return configuredProviders
    } catch (error) {
      console.error('获取已配置服务商失败:', error)
      return []
    }
  }

  /**
   * 检查多个API密钥状态
   * @returns {Promise<Object>} - 各功能类型的配置状态
   */
  async function checkApiKeys() {
    try {
      const response = await api.get('/api-keys/check/status')
      return response.data
    } catch (error) {
      console.error('检查API密钥状态失败:', error)
      return {}
    }
  }

  return {
    checking,
    checkApiKey,
    checkApiKeys,
    checkTextGenerationKey,
    checkImageGenerationKey,
    getConfiguredProviders
  }
}
