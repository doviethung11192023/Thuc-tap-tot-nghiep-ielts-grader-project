from fastapi import APIRouter
from app.api.endpoints import expert, guide
from app.api.endpoints.account import auth, notifications, users
from app.api.endpoints.admin import tutor as admin_tutor
from app.api.endpoints.student_practice import essay_results
from app.api.endpoints.admin import (
    ai_monitoring as admin_ai_monitoring,
    ai_services as admin_ai_services,
    recommendation_evaluation as admin_rec_evaluation,
    users_reviews_statistics as admin,
)
from app.api.endpoints.internal import ai_engine as internal_ai_engine
from app.api.endpoints.admin.content import (
    tests as admin_tests,
    sections as admin_sections,
    questions as admin_questions,
    media as admin_media,
    core as admin_core,
    ingest as admin_ingest,
    test_sets as admin_test_sets,
    writing_materials as admin_writing_materials,
)
from app.api.endpoints.student_practice import student_practice_router

api_router = APIRouter()
api_router.include_router(essay_results.router, prefix="/essays", tags=["Essays"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_tests.router, prefix="/admin", tags=["Admin Tests"])
api_router.include_router(admin_sections.router, prefix="/admin", tags=["Admin Sections"])
api_router.include_router(admin_questions.router, prefix="/admin", tags=["Admin Questions"])
api_router.include_router(admin_media.router, prefix="/admin", tags=["Admin Media"])
api_router.include_router(admin_core.router, prefix="/admin", tags=["Admin Core"])
api_router.include_router(admin_ingest.router, prefix="/admin", tags=["Admin Ingestion"])
api_router.include_router(admin_test_sets.router, prefix="/admin", tags=["Admin Test Sets"])
api_router.include_router(admin_tutor.router, prefix="/admin", tags=["Admin AI Tutor"])
api_router.include_router(guide.router, prefix="/guide", tags=["AI Site Guide"])
api_router.include_router(admin_writing_materials.router, prefix="/admin", tags=["Admin Writing Materials"])
api_router.include_router(admin_ai_services.router, prefix="/admin", tags=["Admin AI Services"])
api_router.include_router(admin_ai_monitoring.router, prefix="/admin", tags=["Admin AI Monitoring"])
api_router.include_router(admin_rec_evaluation.router, prefix="/admin", tags=["Admin Recommendation Evaluation"])
api_router.include_router(internal_ai_engine.router, prefix="/internal", tags=["Internal AI Engine"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(expert.router, prefix="/expert", tags=["Expert"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(student_practice_router, tags=["Student Practice"])


