# 算法设计与分析课程教学大纲

## 课程基本信息

- **课程名称：** 算法设计与分析
- **课程代码：** CS301
- **学分：** 4学分
- **学时：** 64学时（理论48学时，实验16学时）
- **适用专业：** 计算机科学与技术、软件工程
- **先修课程：** 数据结构、离散数学

---

## 第一章 算法基础

### 1.1 算法的基本概念
- 算法的定义与特性
- 算法的描述方法
- 算法的性能分析

### 1.2 时间复杂度分析
- 渐进符号（O、Ω、Θ）
- 最好、最坏、平均情况分析
- 递归算法的时间复杂度

**示例代码：**
```python
def binary_search(arr, target):
    left, right = 0, len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1
```

**时间复杂度：** O(log n)

---

## 第二章 分治算法

### 2.1 分治策略
- 分治法的基本思想
- 分治法的适用条件
- 分治法的时间复杂度分析

### 2.2 经典分治算法

#### 2.2.1 归并排序
```python
def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    
    return merge(left, right)

def merge(left, right):
    result = []
    i = j = 0
    
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    
    result.extend(left[i:])
    result.extend(right[j:])
    return result
```

**时间复杂度：** O(n log n)

#### 2.2.2 快速排序
```python
def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    
    return quick_sort(left) + middle + quick_sort(right)
```

**平均时间复杂度：** O(n log n)
**最坏时间复杂度：** O(n²)

---

## 第三章 动态规划

### 3.1 动态规划基本原理
- 最优子结构
- 重叠子问题
- 状态转移方程

### 3.2 经典动态规划问题

#### 3.2.1 斐波那契数列
```python
def fibonacci(n):
    if n <= 1:
        return n
    
    dp = [0] * (n + 1)
    dp[1] = 1
    
    for i in range(2, n + 1):
        dp[i] = dp[i-1] + dp[i-2]
    
    return dp[n]
```

#### 3.2.2 背包问题
```python
def knapsack(weights, values, capacity):
    n = len(weights)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    
    for i in range(1, n + 1):
        for w in range(capacity + 1):
            if weights[i-1] <= w:
                dp[i][w] = max(
                    dp[i-1][w],
                    dp[i-1][w-weights[i-1]] + values[i-1]
                )
            else:
                dp[i][w] = dp[i-1][w]
    
    return dp[n][capacity]
```

---

## 第四章 贪心算法

### 4.1 贪心策略
- 贪心选择性质
- 最优子结构性质
- 贪心算法的正确性证明

### 4.2 经典贪心算法

#### 4.2.1 活动选择问题
```python
def activity_selection(start, finish):
    n = len(start)
    activities = sorted(zip(start, finish), key=lambda x: x[1])
    
    selected = [activities[0]]
    last_finish = activities[0][1]
    
    for i in range(1, n):
        if activities[i][0] >= last_finish:
            selected.append(activities[i])
            last_finish = activities[i][1]
    
    return selected
```

#### 4.2.2 哈夫曼编码
```python
import heapq

class Node:
    def __init__(self, char, freq):
        self.char = char
        self.freq = freq
        self.left = None
        self.right = None
    
    def __lt__(self, other):
        return self.freq < other.freq

def huffman_coding(chars, freqs):
    heap = [Node(c, f) for c, f in zip(chars, freqs)]
    heapq.heapify(heap)
    
    while len(heap) > 1:
        left = heapq.heappop(heap)
        right = heapq.heappop(heap)
        
        merged = Node(None, left.freq + right.freq)
        merged.left = left
        merged.right = right
        
        heapq.heappush(heap, merged)
    
    return heap[0]
```

---

## 第五章 图算法

### 5.1 图的遍历
- 深度优先搜索（DFS）
- 广度优先搜索（BFS）

### 5.2 最短路径算法
- Dijkstra算法
- Bellman-Ford算法
- Floyd-Warshall算法

### 5.3 最小生成树
- Prim算法
- Kruskal算法

---

## 实验安排

1. **实验一：** 排序算法性能比较（4学时）
2. **实验二：** 动态规划算法实现（4学时）
3. **实验三：** 图算法实现（4学时）
4. **实验四：** 综合算法设计（4学时）

---

## 考核方式

- 平时成绩：30%（作业20% + 实验10%）
- 期中考试：20%
- 期末考试：50%

---

## 参考教材

1. Thomas H. Cormen, et al. 《算法导论》（第3版）
2. Robert Sedgewick. 《算法》（第4版）
3. Steven S. Skiena. 《算法设计手册》
