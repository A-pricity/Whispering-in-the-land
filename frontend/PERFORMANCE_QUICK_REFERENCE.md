# 性能优化快速参考

## 快速开始

### 1. 使用缓存

```javascript
import cacheManager from '@/utils/cache'

// 设置缓存（5分钟）
cacheManager.set('my-key', data, 5 * 60 * 1000)

// 获取缓存
const cachedData = cacheManager.get('my-key')
if (cachedData) {
  // 使用缓存数据
}

// 清除所有缓存
cacheManager.clear()
```

### 2. 使用防抖

```javascript
import { debounce } from '@/utils/debounce'

// 搜索防抖（500ms）
const debouncedSearch = debounce((query) => {
  fetchSearchResults(query)
}, 500)

// 在输入事件中使用
<input @input="debouncedSearch($event.target.value)" />
```

### 3. 使用节流

```javascript
import { throttle } from '@/utils/debounce'

// 滚动节流（100ms）
const throttledScroll = throttle(() => {
  handleScroll()
}, 100)

window.addEventListener('scroll', throttledScroll)
```

### 4. 性能监控

```javascript
import { measureTime } from '@/utils/performance'

// 测量函数执行时间
const optimizedFetch = measureTime(fetchData, 'Fetch Data')
await optimizedFetch()
// 控制台输出: [Performance] Fetch Data took 123.45ms
```

## 常用模式

### API 请求缓存

```javascript
async function fetchWithCache(url, cacheKey, ttl = 5 * 60 * 1000) {
  // 尝试从缓存获取
  const cached = cacheManager.get(cacheKey)
  if (cached) return cached
  
  // 请求数据
  const response = await api.get(url)
  const data = response.data
  
  // 缓存结果
  cacheManager.set(cacheKey, data, ttl)
  
  return data
}
```

### 搜索防抖

```javascript
import { debounce } from '@/utils/debounce'

const searchQuery = ref('')

const debouncedSearch = debounce(() => {
  fetchResults(searchQuery.value)
}, 500)

watch(searchQuery, () => {
  debouncedSearch()
})
```

### 编辑器自动保存

```javascript
import { debounce } from '@/utils/debounce'

const content = ref('')

const debouncedSave = debounce(() => {
  localStorage.setItem('draft', content.value)
}, 3000)

watch(content, () => {
  debouncedSave()
})
```

## 最佳实践

### 缓存策略

| 数据类型 | TTL | 说明 |
|---------|-----|------|
| 列表数据 | 5分钟 | 频繁变化的数据 |
| 详情数据 | 10分钟 | 相对稳定的数据 |
| 配置数据 | 30分钟 | 很少变化的数据 |

### 防抖延迟

| 场景 | 延迟 | 说明 |
|------|------|------|
| 搜索输入 | 500ms | 等待用户输入完成 |
| 编辑器更新 | 100ms | 快速响应但避免过度更新 |
| 自动保存 | 3000ms | 避免频繁写入存储 |

### 节流间隔

| 场景 | 间隔 | 说明 |
|------|------|------|
| 滚动事件 | 100ms | 平衡性能和响应 |
| Resize事件 | 200ms | 避免频繁重绘 |
| 鼠标移动 | 50ms | 需要更快响应 |

## 性能检查清单

- [ ] API 请求是否使用了缓存？
- [ ] 搜索输入是否使用了防抖？
- [ ] 编辑器更新是否使用了防抖？
- [ ] 滚动事件是否使用了节流？
- [ ] 大列表是否考虑虚拟滚动？
- [ ] Markdown 渲染是否缓存结果？
- [ ] 修改操作是否清除相关缓存？

## 调试技巧

### 1. 查看缓存状态

```javascript
// 在浏览器控制台
import cacheManager from '@/utils/cache'

// 查看所有缓存键
console.log([...cacheManager.cache.keys()])

// 查看缓存大小
console.log(cacheManager.cache.size)
```

### 2. 测量性能

```javascript
// 使用 Performance API
const start = performance.now()
await someFunction()
const end = performance.now()
console.log(`执行时间: ${end - start}ms`)
```

### 3. Chrome DevTools

- Performance 面板：记录和分析性能
- Network 面板：查看请求缓存
- Memory 面板：检查内存使用

## 常见问题

### Q: 缓存何时清除？
A: 
- 自动：TTL 过期后自动清除
- 手动：修改/删除操作后调用 `cacheManager.clear()`
- 定期：每 10 分钟自动清理过期缓存

### Q: 防抖和节流的区别？
A:
- 防抖：延迟执行，多次触发只执行最后一次
- 节流：限制频率，固定时间间隔内只执行一次

### Q: 虚拟滚动何时使用？
A: 当列表项超过 100 条时考虑使用虚拟滚动

### Q: 如何测试性能优化效果？
A: 
1. 使用 Chrome DevTools Performance 面板
2. 使用 Lighthouse 进行评分
3. 使用 `measureTime` 工具测量关键函数

## 相关资源

- [完整性能优化文档](./PERFORMANCE_OPTIMIZATION.md)
- [实施总结](./TASK_17_PERFORMANCE_OPTIMIZATION_SUMMARY.md)
- [开发者指南](../docs/DEVELOPER_GUIDE.md)
