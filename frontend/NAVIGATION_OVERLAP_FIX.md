# 导航栏重叠问题修复

## 问题描述

固定定位的顶部导航栏与主内容区域发生重叠，导致内容被导航栏遮挡。

## 问题原因

之前的实现使用了 `padding-top: 80px` 来为固定导航栏留出空间，但这种方式在某些情况下会导致布局问题。

## 解决方案

使用 `margin-top` 代替 `padding-top` 来为固定导航栏留出空间，这样可以更好地控制布局。

### 修改内容

**修改前：**
```css
.layout-main {
  padding-top: 80px;
  padding-left: 1rem;
  padding-right: 1rem;
  padding-bottom: 1rem;
}
```

**修改后：**
```css
.layout-main {
  margin-top: 60px;  /* 导航栏高度 */
  padding-top: 20px;  /* 额外的顶部间距 */
  padding-left: 1rem;
  padding-right: 1rem;
  padding-bottom: 1rem;
}
```

## 技术细节

### 为什么使用 margin-top 而不是 padding-top？

1. **更清晰的语义**：
   - `margin-top` 表示元素外部的间距，用于避开固定定位的导航栏
   - `padding-top` 表示元素内部的间距，用于内容的顶部留白

2. **更好的布局控制**：
   - 使用 `margin-top: 60px` 确保主内容区域从导航栏下方开始
   - 使用 `padding-top: 20px` 为内容提供额外的顶部间距

3. **避免重叠**：
   - `margin-top` 会将整个主内容区域向下推，完全避开导航栏
   - 单独使用 `padding-top` 可能在某些情况下仍会导致重叠

### 响应式适配

所有响应式断点都应用了相同的修复：

```css
/* 移动设备 */
@media (max-width: 767px) {
  .layout-main {
    margin-top: 60px;
    padding: var(--spacing-sm);
    padding-top: 20px;
  }
}

/* 平板设备 */
@media (min-width: 768px) and (max-width: 1023px) {
  .layout-main {
    margin-top: 60px;
    padding: var(--spacing-md);
    padding-top: 20px;
  }
}

/* 桌面设备 */
@media (min-width: 1024px) {
  .layout-main {
    margin-top: 60px;
    padding: var(--spacing-lg);
    padding-top: 20px;
  }
}
```

## 导航栏规格

- **高度**: 60px
- **定位**: fixed (固定在顶部)
- **z-index**: 1000 (确保在其他内容之上)
- **主内容区域上边距**: 60px (与导航栏高度相同)
- **主内容区域顶部内边距**: 20px (额外的视觉间距)

## 验证方法

修复后，应该满足以下条件：
1. ✅ 导航栏固定在页面顶部
2. ✅ 主内容区域不会被导航栏遮挡
3. ✅ 内容顶部有适当的间距
4. ✅ 在所有屏幕尺寸下都正常显示
5. ✅ 滚动页面时导航栏保持固定

## 相关文件

- `frontend/src/components/Layout.vue` - 布局组件（已修复）

## 注意事项

如果将来需要修改导航栏高度，请同时更新：
1. `.layout-header` 的 `height` 属性
2. `.layout-main` 的 `margin-top` 属性

确保这两个值保持一致，以避免重叠或间距过大的问题。
