"""检查数据库中的 is_mastered 字段"""
import sys
sys.path.insert(0, '.')

from database import SessionLocal
from models import WrongQuestion

db = SessionLocal()
try:
    result = db.query(WrongQuestion).all()
    print(f'Total wrong questions: {len(result)}')
    print(f'Mastered: {sum(1 for r in result if r.is_mastered)}')
    print(f'Not mastered: {sum(1 for r in result if not r.is_mastered)}')
    print('\nFirst 5 records:')
    for r in result[:5]:
        print(f'ID: {r.id}, is_mastered: {r.is_mastered}, wrong_count: {r.wrong_count}')
finally:
    db.close()
