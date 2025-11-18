"""测试登录"""
from database import SessionLocal
from models import User
from auth import verify_password

db = SessionLocal()

# 测试用户名（注意大小写）
test_usernames = ['Apricity', 'apricity']
test_password = input("请输入密码: ")

for username in test_usernames:
    user = db.query(User).filter(User.username == username).first()
    
    if user:
        print(f"\n找到用户: {user.username}")
        print(f"邮箱: {user.email}")
        
        # 验证密码
        is_valid = verify_password(test_password, user.password_hash)
        print(f"密码验证: {'✓ 成功' if is_valid else '✗ 失败'}")
    else:
        print(f"\n未找到用户: {username}")

db.close()
