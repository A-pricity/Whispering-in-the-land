"""检查用户数据"""
from database import SessionLocal
from models import User

db = SessionLocal()

users = db.query(User).all()
print(f"\n找到 {len(users)} 个用户:\n")

for user in users:
    print(f"用户名: {user.username}")
    print(f"邮箱: {user.email}")
    print(f"角色: {user.role}")
    print(f"密码哈希: {user.password_hash[:50]}...")
    print(f"创建时间: {user.created_at}")
    print("-" * 50)

db.close()
