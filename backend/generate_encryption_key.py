"""
生成加密密钥工具
用于生成Fernet加密密钥
"""
from cryptography.fernet import Fernet

if __name__ == "__main__":
    key = Fernet.generate_key().decode()
    print("=" * 60)
    print("生成的加密密钥 (ENCRYPTION_KEY):")
    print("=" * 60)
    print(key)
    print("=" * 60)
    print("\n请将此密钥添加到 .env 文件中:")
    print(f"ENCRYPTION_KEY={key}")
    print("\n注意: 请妥善保管此密钥，丢失后将无法解密已存储的API密钥！")
