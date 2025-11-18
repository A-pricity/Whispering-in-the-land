"""删除用户"""
from database import SessionLocal
from models import User

db = SessionLocal()

username = input("请输入要删除的用户名: ")
user = db.query(User).filter(User.username == username).first()

if user:
    print(f"\n找到用户: {user.username} ({user.email})")
    confirm = input("确认删除? (yes/no): ")
    
    if confirm.lower() == 'yes':
        db.delete(user)
        db.commit()
        print("✓ 用户已删除")
    else:
        print("取消删除")
else:
    print(f"未找到用户: {username}")

db.close()
