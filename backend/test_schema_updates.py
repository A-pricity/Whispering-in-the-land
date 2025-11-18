"""
Test script to verify the new schema fields work correctly
"""
import sys
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Syllabus, Quiz, User, Poetry, UserRole, GradeLevel
import uuid

def test_syllabus_original_content():
    """Test that original_content field works on Syllabus model"""
    db = SessionLocal()
    try:
        # Create a test user if needed
        test_user = db.query(User).filter(User.username == "test_schema_user").first()
        if not test_user:
            test_user = User(
                id=uuid.uuid4(),
                username="test_schema_user",
                email="test_schema@example.com",
                password_hash="test_hash",
                role=UserRole.TEACHER
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
        
        # Create a test syllabus with original_content
        test_syllabus = Syllabus(
            id=uuid.uuid4(),
            title="Test Syllabus with Original Content",
            file_path="/test/path/syllabus.pdf",
            file_type="pdf",
            file_size=1024,
            user_id=test_user.id,
            original_content="This is the original content of the syllabus for testing purposes."
        )
        db.add(test_syllabus)
        db.commit()
        db.refresh(test_syllabus)
        
        # Verify the field was saved
        assert test_syllabus.original_content == "This is the original content of the syllabus for testing purposes."
        print("✓ Syllabus original_content field works correctly")
        
        # Clean up
        db.delete(test_syllabus)
        db.commit()
        
        return True
    except Exception as e:
        print(f"✗ Syllabus test failed: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def test_quiz_new_fields():
    """Test that description, status, and published_at fields work on Quiz model"""
    db = SessionLocal()
    try:
        # Get or create test user
        test_user = db.query(User).filter(User.username == "test_schema_user").first()
        if not test_user:
            test_user = User(
                id=uuid.uuid4(),
                username="test_schema_user",
                email="test_schema@example.com",
                password_hash="test_hash",
                role=UserRole.TEACHER
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
        
        # Create a test poetry
        test_poetry = Poetry(
            id=uuid.uuid4(),
            title="Test Poetry",
            author="Test Author",
            content="Test content",
            user_id=test_user.id,
            grade_level=GradeLevel.PRIMARY
        )
        db.add(test_poetry)
        db.commit()
        db.refresh(test_poetry)
        
        # Create a test quiz with new fields
        from datetime import datetime, timezone
        test_quiz = Quiz(
            id=uuid.uuid4(),
            poetry_id=test_poetry.id,
            user_id=test_user.id,
            title="Test Quiz with New Fields",
            description="This is a test quiz description to verify the new schema fields.",
            status="draft",
            time_limit=30,
            published_at=None
        )
        db.add(test_quiz)
        db.commit()
        db.refresh(test_quiz)
        
        # Verify the fields were saved
        assert test_quiz.description == "This is a test quiz description to verify the new schema fields."
        assert test_quiz.status == "draft"
        assert test_quiz.published_at is None
        print("✓ Quiz description, status, and published_at fields work correctly")
        
        # Test updating status to published
        test_quiz.status = "published"
        test_quiz.published_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(test_quiz)
        
        assert test_quiz.status == "published"
        assert test_quiz.published_at is not None
        print("✓ Quiz status update and published_at timestamp work correctly")
        
        # Clean up
        db.delete(test_quiz)
        db.delete(test_poetry)
        db.commit()
        
        return True
    except Exception as e:
        print(f"✗ Quiz test failed: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def main():
    """Run all schema tests"""
    print("=" * 60)
    print("Testing New Schema Fields")
    print("=" * 60)
    print()
    
    results = []
    
    print("1. Testing Syllabus.original_content field...")
    results.append(test_syllabus_original_content())
    print()
    
    print("2. Testing Quiz new fields (description, status, published_at)...")
    results.append(test_quiz_new_fields())
    print()
    
    print("=" * 60)
    if all(results):
        print("All schema tests passed! ✓")
        print("=" * 60)
        return 0
    else:
        print("Some schema tests failed! ✗")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
