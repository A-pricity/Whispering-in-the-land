"""创建管理员账号"""
from database import SessionLocal
from models import User
from auth import hash_password
import uuid

db = SessionLocal()

# 检查是否已存在管理员
existing_admin = db.query(User).filter(User.role == 'admin').first()

if existing_admin:
    print(f"\n管理员账号已存在:")
    print(f"用户名: {existing_admin.username}")
    print(f"邮箱: {existing_admin.email}")
    print(f"创建时间: {existing_admin.created_at}")
else:
    # 创建管理员账号
    admin_username = "admin"
    admin_email = "admin@poetry-platform.com"
    admin_password = "admin123456"  # 默认密码
    
    admin_user = User(
        id=uuid.uuid4(),
        username=admin_username,
        email=admin_email,
        password_hash=hash_password(admin_password),
        role="admin"
    )
    
    db.add(admin_user)
    db.commit()
    
    print("\n✓ 管理员账号创建成功！")
    print(f"\n登录信息:")
    print(f"用户名: {admin_username}")
    print(f"密码: {admin_password}")
    print(f"邮箱: {admin_email}")
    print(f"\n⚠️ 请登录后立即修改密码！")

db.close()
