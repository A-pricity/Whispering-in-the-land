# 测试错题本 API 响应

## 测试步骤

### 1. 打开浏览器开发者工具
- 按 F12 打开开发者工具
- 切换到 "Network" (网络) 标签
- 勾选 "Preserve log" (保留日志)

### 2. 访问错题本页面
- 登录系统
- 进入错题本页面
- 不选择任何筛选条件

### 3. 查看 API 响应
- 在 Network 标签中找到 `/api/v1/wrong-questions` 请求
- 点击该请求
- 切换到 "Response" (响应) 标签
- 查看返回的 JSON 数据

### 4. 验证数据
检查返回的 JSON 中的以下字段：

```json
{
  "items": [...],  // 错题列表
  "total": X,      // 总错题数
  "mastered_count": Y,  // 已掌握数量
  "page": 1,
  "page_size": 20,
  "pages": Z
}
```

### 5. 手动验证
在 "Response" 标签中，手动数一下 `items` 数组中：
- 有多少个 `"is_mastered": true` （已掌握）
- 有多少个 `"is_mastered": false` （待掌握）

**注意**：`items` 数组只包含当前页的数据（默认20条），而 `total` 和 `mastered_count` 是所有页的统计。

### 6. 对比验证

#### 情况A：如果只有一页数据（total <= 20）
- 手动数 items 中的已掌握数量，应该等于 `mastered_count`
- 手动数 items 中的待掌握数量，应该等于 `total - mastered_count`

#### 情况B：如果有多页数据（total > 20）
- 需要查看所有页的数据才能验证
- 或者使用浏览器控制台运行以下代码：

```javascript
// 在浏览器控制台中运行
fetch('/api/v1/wrong-questions?page_size=1000', {
  headers: {
    'Authorization': 'Bearer ' + localStorage.getItem('token')
  }
})
.then(r => r.json())
.then(data => {
  const mastered = data.items.filter(item => item.is_mastered).length;
  const notMastered = data.items.filter(item => !item.is_mastered).length;
  console.log('总数:', data.total);
  console.log('API返回的已掌握:', data.mastered_count);
  console.log('实际已掌握:', mastered);
  console.log('实际待掌握:', notMastered);
  console.log('验证:', mastered + notMastered === data.total ? '✅ 一致' : '❌ 不一致');
})
```

## 常见问题

### Q1: 为什么顶部统计和当前页显示的不一致？
A: 这是正常的！顶部统计显示的是**所有页**的数据，而列表只显示**当前页**的数据。

例如：
- 总错题数：50
- 已掌握：30
- 待掌握：20
- 当前页显示：20条（可能包含15条已掌握，5条待掌握）

### Q2: 如何验证统计是否正确？
A: 需要查看所有页的数据，或者使用上面的浏览器控制台代码一次性获取所有数据。

### Q3: 如果发现统计不一致怎么办？
A: 请提供以下信息：
1. API 响应的完整 JSON（可以复制粘贴）
2. 浏览器控制台的验证结果
3. 当前使用的筛选条件
