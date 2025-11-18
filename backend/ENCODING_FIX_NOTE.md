# Encoding Fix Note

## Issue
The backend was failing to start with the following error:
```
UnicodeDecodeError: 'gbk' codec can't decode byte 0xa8 in position 564: illegal multibyte sequence
```

## Root Cause
The `.env` file contained Chinese characters in comments (e.g., `# 在 .env 文件中设置`). On Windows systems with Chinese locale, Python's default file encoding is GBK, but the `.env` file was saved in UTF-8 format. When Starlette's Config class tried to read the file, it couldn't decode the UTF-8 Chinese characters using GBK encoding.

## Solution
Replaced Chinese comments in `.env` file with English comments:
- Changed: `# 在 .env 文件中设置` 
- To: `# ModelScope configuration`

## Prevention
To avoid this issue in the future:
1. Use only ASCII characters in `.env` files
2. If non-ASCII characters are needed, ensure the file reading code explicitly specifies UTF-8 encoding
3. On Windows, be aware of the default system encoding (GBK for Chinese Windows)

## Alternative Solutions
If you need to keep Chinese comments in `.env` files, you can:

1. **Modify rate_limits.py** to explicitly use UTF-8 encoding:
```python
from starlette.config import Config
import os

# Read .env file with UTF-8 encoding
env_file = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_file):
    with open(env_file, 'r', encoding='utf-8') as f:
        env_content = f.read()
    # Parse manually or use python-dotenv
    from dotenv import load_dotenv
    load_dotenv(env_file, encoding='utf-8')
```

2. **Use python-dotenv** instead of Starlette's Config:
```python
from dotenv import load_dotenv
load_dotenv(encoding='utf-8')
```

## Status
✅ Fixed - Backend now starts successfully

---

**Date**: 2025-11-16  
**Related Files**: `backend/.env`, `backend/rate_limits.py`
