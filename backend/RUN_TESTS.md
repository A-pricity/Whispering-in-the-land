# Quick Test Guide

## Quick Start

Run all unit tests:
```bash
cd backend
python -m pytest -v -m unit
```

## Test Commands

### By Category
```bash
# Authentication tests
python -m pytest -v -m auth

# CRUD operation tests
python -m pytest -v -m crud

# AI service tests
python -m pytest -v -m ai

# Security tests
python -m pytest -v -m security
```

### By File
```bash
# Authentication
python -m pytest test_auth_unit.py -v

# CRUD operations
python -m pytest test_crud_operations.py -v

# Encryption service
python -m pytest test_encryption_service.py -v

# AI adapters
python -m pytest test_ai_adapters.py -v

# Security enhancements
python -m pytest test_security_enhancements.py -v
```

### All Tests
```bash
# Run all unit tests
python -m pytest -v -m unit

# Run all tests (including integration if available)
python -m pytest -v
```

## Using Test Runner Script

```bash
# Run all tests
python run_tests.py

# Run with coverage report
python run_tests.py --coverage

# Run specific file
python run_tests.py test_auth_unit.py
```

## Test Results

Expected output:
```
===================================== test session starts =====================================
...
===================================== 99 passed in 8.59s ======================================
```

## Troubleshooting

### Import Errors
Make sure you're in the backend directory:
```bash
cd backend
```

### Missing Dependencies
Install test dependencies:
```bash
pip install -r requirements.txt
```

### Encoding Issues
If you see encoding errors, ensure pytest.ini uses ASCII characters only.

## Coverage Report

To generate coverage report (requires pytest-cov):
```bash
pip install pytest-cov
python -m pytest --cov=. --cov-report=html --cov-report=term -m unit
```

View HTML report:
```bash
# Open htmlcov/index.html in browser
```

## Test Statistics

- Total Tests: 99
- Test Files: 5
- Execution Time: ~8-10 seconds
- All tests passing: ✓

## Test Categories

1. **Authentication (11 tests)** - Password hashing, JWT tokens, roles
2. **CRUD Operations (21 tests)** - Poetry, classes, exercises, quizzes
3. **Encryption (33 tests)** - Encryption/decryption, data masking
4. **AI Services (24 tests)** - Adapters, scheduling, retry logic
5. **Security (10 tests)** - Input validation, file security, rate limits
