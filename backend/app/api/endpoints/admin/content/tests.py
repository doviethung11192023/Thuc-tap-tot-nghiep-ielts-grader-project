"""Admin: danh sách, tạo, sửa, đổi trạng thái, xoá đề thi (UC-21, UC-36)."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.core.student_content_cache import StudentContentMutationRoute
from app.core.domain_errors import DomainError
from app.core.security import User, require_admin
from app.schemas.exam_content import AllowedMode, ContentStatus, SkillType, TestCreate, TestStatusUpdate, TestUpdate
from app.services.admin.test_difficulty_calibrator import apply_difficulty_suggestions, compute_difficulty_suggestions
from app.services.cms import cms_clone, cms_tests

router = APIRouter(route_class=StudentContentMutationRoute)


class TestMetadataUpdateRequest(BaseModel):
    difficulty: Optional[str] = None
    is_placement: Optional[bool] = None


class DifficultyApplyItem(BaseModel):
    test_id: str
    difficulty: str


class DifficultyApplyRequest(BaseModel):
    updates: List[DifficultyApplyItem]


def _plain(data: dict) -> dict:
    return {k: v.value if hasattr(v, "value") else v for k, v in data.items()}


@router.get("/tests")
def list_tests(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100),
                     skill: Optional[SkillType] = None,
                     status_filter: Optional[ContentStatus] = Query(None, alias="status"),
                     allowed_mode: Optional[AllowedMode] = None, test_set_id: Optional[str] = None,
                     difficulty: Optional[str] = None, is_placement: Optional[bool] = None,
                     sort_by: Optional[str] = Query("newest"),
                     search: Optional[str] = None, test_format: Optional[str] = None,
                     current_user: User = Depends(require_admin)):
    """Lọc theo kỹ năng, trạng thái, mode, bộ đề, độ khó, gắn Placement, định dạng (full/exercise)."""
    filters = _plain({"skill": skill, "status": status_filter, "allowed_mode": allowed_mode,
                      "test_set_id": test_set_id, "difficulty": difficulty})
    return {"meta": {"code": 200}, "data": cms_tests.list_tests(page, limit, filters, sort_by, search, test_format, is_placement=is_placement)}


@router.get("/tests/difficulty-suggestions")
def get_test_difficulty_suggestions(current_user: User = Depends(require_admin)):
    """Phân tích Rasch 1PL (L/R) + Empirical Band (W/S) gợi ý phân tầng Easy/Medium/Hard."""
    return {"meta": {"code": 200}, "data": compute_difficulty_suggestions()}


@router.post("/tests/difficulty-apply")
def post_apply_difficulty_suggestions(req: DifficultyApplyRequest, current_user: User = Depends(require_admin)):
    """Áp dụng hàng loạt độ khó Easy/Medium/Hard cho đề xuất bản (ghi Audit Log)."""
    res = apply_difficulty_suggestions(current_user.id, [u.model_dump() for u in req.updates])
    return {"meta": {"code": 200, "message": f"Đã hiệu chỉnh độ khó cho {res['updated_count']} bài thi"}, "data": res}


@router.post("/tests", status_code=status.HTTP_201_CREATED)
def create_test(test_data: TestCreate, current_user: User = Depends(require_admin)):
    data = cms_tests.create_test(current_user.id, _plain(test_data.model_dump()))
    return {"meta": {"code": 201, "message": "Tạo bài thi thành công"}, "data": data}


@router.get("/tests/{test_id}")
def get_test_detail(test_id: str, current_user: User = Depends(require_admin)):
    """Đề + section + câu hỏi + đáp án (chỉ Admin)."""
    data = cms_tests.test_tree(test_id)
    if not data:
        raise HTTPException(status_code=404, detail="Bài thi không tồn tại")
    return {"meta": {"code": 200}, "data": data}


@router.put("/tests/{test_id}")
def update_test(test_id: str, update_data: TestUpdate, current_user: User = Depends(require_admin)):
    data = cms_tests.update_test(current_user.id, test_id, _plain(update_data.model_dump(exclude_unset=True)))
    return {"meta": {"code": 200, "message": "Cập nhật bài thi thành công"}, "data": data}


@router.patch("/tests/{test_id}/status")
def update_test_status(test_id: str, status_data: TestStatusUpdate, current_user: User = Depends(require_admin)):
    """draft → published (kiểm tra nội dung trước) → archived."""
    data = cms_tests.set_status(current_user.id, test_id, status_data.status.value)
    return {"meta": {"code": 200, "message": f"Đã cập nhật trạng thái sang {data['status']}"}, "data": data}


@router.patch("/tests/{test_id}/metadata")
def patch_test_metadata(test_id: str, req: TestMetadataUpdateRequest, current_user: User = Depends(require_admin)):
    """Đổi difficulty (easy/medium/hard) hoặc cờ is_placement mà không vi phạm BR-10."""
    data = cms_tests.update_test_metadata(current_user.id, test_id, difficulty=req.difficulty, is_placement=req.is_placement)
    return {"meta": {"code": 200, "message": "Đã cập nhật metadata bài thi"}, "data": data}


@router.delete("/tests/{test_id}")
def delete_test(test_id: str, current_user: User = Depends(require_admin)):
    """Chỉ xoá được đề nháp chưa có bài làm; đề đã dùng thì lưu trữ (archive)."""
    cms_tests.delete_test(current_user.id, test_id)
    return {"meta": {"code": 200, "message": "Xóa bài thi thành công"}}


@router.post("/tests/{test_id}/clone-draft", status_code=status.HTTP_201_CREATED)
def clone_test_draft(test_id: str, current_user: User = Depends(require_admin)):
    """Nhân bản đề published/archived sang bản nháp mới để chỉnh sửa an toàn (BR-10)."""
    data = cms_clone.clone_test_to_draft(current_user.id, test_id)
    return {"meta": {"code": 201, "message": "Đã tạo bản nháp mới từ đề thi"}, "data": data}


class BulkStatusRequest(BaseModel):
    test_ids: List[str]
    status: ContentStatus


@router.post("/tests/bulk-status")
def bulk_update_status(data: BulkStatusRequest, current_user: User = Depends(require_admin)):
    if not data.test_ids:
        raise HTTPException(status_code=400, detail="Danh sách bài thi trống")
    results, errors = [], []
    for tid in data.test_ids:
        try:
            results.append(cms_tests.set_status(current_user.id, tid, data.status.value))
        except DomainError as e:
            errors.append({"test_id": tid, "detail": e.detail})
    return {"meta": {"code": 200, "message": f"Đã cập nhật {len(results)}/{len(data.test_ids)} bài thi"},
            "data": results, "errors": errors}
