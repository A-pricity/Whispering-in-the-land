"""
路由模块
"""
from . import (
    auth_router,
    admin_router,
    api_keys_router,
    classes_router,
    syllabus_router,
    poetry_router,
    poetry_images_router,
    teaching_materials_router,
    exercises_router,
    course_designs_router,
    quizzes_router,
    wrong_questions_router,
    websocket_router,
    ai_tasks_router,
    achievements_router
)

__all__ = [
    "auth_router",
    "admin_router",
    "api_keys_router",
    "classes_router",
    "syllabus_router",
    "poetry_router",
    "poetry_images_router",
    "teaching_materials_router",
    "exercises_router",
    "course_designs_router",
    "quizzes_router",
    "wrong_questions_router",
    "websocket_router",
    "ai_tasks_router",
    "achievements_router"
]
