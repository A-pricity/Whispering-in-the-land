# 修复路由顺序问题

## 问题
FastAPI 路由按定义顺序匹配。当前 `/my-classes` 路由在 `/{class_id}` 之后，导致 `/my-classes` 被当作 `class_id` 参数处理。

## 解决方案
将 `/my-classes` 路由移到 `/{class_id}` 之前。

## 需要移动的代码块

从第 445 行开始的这段代码：

```python
@router.get("/my-classes", response_model=list[ClassResponse])
def get_student_classes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询学生已加入的班级列表（学生端）
    
    返回学生已加入（已批准）的所有班级
    """
    # 查询已批准的班级成员关系
    memberships = db.query(ClassMembership).filter(
        ClassMembership.student_id == current_user.id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).all()
    
    # 获取班级信息
    classes = []
    for membership in memberships:
        class_obj = db.query(Class).filter(Class.id == membership.class_id).first()
        if class_obj:
            classes.append(class_obj)
    
    logger.info(f"Student {current_user.username} retrieved {len(classes)} classes")
    
    return classes
```

需要移动到第 92 行（`@router.get("", response_model=list[ClassResponse])` 之后）。

## 快速修复命令

在 `backend/routers/classes_router.py` 中：
1. 找到 `@router.get("/my-classes"` 及其完整函数定义
2. 剪切整个函数
3. 粘贴到 `@router.get("", response_model=list[ClassResponse])` 函数之后，`@router.get("/{class_id}")` 之前

## 正确的路由顺序应该是：

1. `@router.get("")` - 获取教师班级列表
2. `@router.get("/my-classes")` - 获取学生班级列表（具体路径）
3. `@router.get("/{class_id}")` - 获取班级详情（动态参数）
4. 其他路由...
