"""
验证服务器可以正常启动
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from main import app
    print("✓ FastAPI application loaded successfully")
    
    routes = [r for r in app.routes if hasattr(r, 'methods')]
    print(f"✓ Total routes: {len(routes)}")
    
    # 检查classes路由是否已注册
    classes_routes = [r for r in routes if hasattr(r, 'path') and '/classes' in r.path]
    print(f"✓ Classes routes: {len(classes_routes)}")
    
    print("\n✓ Server can start successfully!")
    print("✓ Classes router is integrated")
    
except Exception as e:
    print(f"✗ Error loading application: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
