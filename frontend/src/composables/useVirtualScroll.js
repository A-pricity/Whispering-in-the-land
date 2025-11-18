import { ref, computed, onMounted, onUnmounted } from 'vue'

/**
 * 虚拟滚动 Composable
 * 用于优化大列表渲染性能
 */
export function useVirtualScroll(items, itemHeight = 100, containerHeight = 600) {
  const scrollTop = ref(0)
  const containerRef = ref(null)
  
  // 计算可见区域
  const visibleCount = computed(() => Math.ceil(containerHeight / itemHeight))
  const startIndex = computed(() => Math.floor(scrollTop.value / itemHeight))
  const endIndex = computed(() => Math.min(startIndex.value + visibleCount.value + 1, items.value.length))
  
  // 可见项目
  const visibleItems = computed(() => {
    return items.value.slice(startIndex.value, endIndex.value).map((item, index) => ({
      ...item,
      _index: startIndex.value + index
    }))
  })
  
  // 总高度
  const totalHeight = computed(() => items.value.length * itemHeight)
  
  // 偏移量
  const offsetY = computed(() => startIndex.value * itemHeight)
  
  // 滚动处理
  function handleScroll(event) {
    scrollTop.value = event.target.scrollTop
  }
  
  return {
    containerRef,
    visibleItems,
    totalHeight,
    offsetY,
    handleScroll
  }
}
