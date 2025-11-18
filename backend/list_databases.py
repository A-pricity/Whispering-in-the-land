"""列出PostgreSQL中的所有数据库"""
import psycopg2
from urllib.parse import urlparse
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 从DATABASE_URL解析连接信息
database_url = os.getenv('DATABASE_URL')
parsed = urlparse(database_url)

# 连接到postgres默认数据库来查询所有数据库
conn = psycopg2.connect(
    host=parsed.hostname,
    port=parsed.port,
    user=parsed.username,
    password=parsed.password,
    database='postgres'  # 连接到默认的postgres数据库
)

cursor = conn.cursor()

# 查询所有数据库
cursor.execute("""
    SELECT datname, pg_size_pretty(pg_database_size(datname)) as size
    FROM pg_database
    WHERE datistemplate = false
    ORDER BY datname;
""")

databases = cursor.fetchall()

print("\n" + "="*60)
print("PostgreSQL 数据库列表")
print("="*60)
print(f"\n共有 {len(databases)} 个数据库:\n")

for db_name, size in databases:
    print(f"  📁 {db_name:<30} (大小: {size})")

print("\n" + "="*60)

# 显示当前项目使用的数据库
current_db = parsed.path[1:]  # 去掉开头的 /
print(f"\n当前项目使用的数据库: {current_db}")
print("="*60)

cursor.close()
conn.close()
