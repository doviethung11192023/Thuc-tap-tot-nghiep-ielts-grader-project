"""Test kiến trúc: chặn tái phát các lỗi cấu trúc đã dọn ở đợt tái cấu trúc Core.

Vì sao cần: các quy ước này nằm trong docs/codebase-summary.md nhưng không có gì ép buộc; sau vài lần
nhóm thêm code là file rời, truy vấn DB trong route và print quay lại. Ba kiểm tra dưới đây chạy trong CI
như test thường và báo đúng file vi phạm.

1. Gốc `app/api/endpoints/` và `app/services/` chỉ chứa package (thư mục), không file .py lẻ,
   để người mới tìm code theo domain thay vì lục một thư mục phẳng.
2. Tầng `app/api/` (route) không gọi `db(` và không import `app.db.supabase` / `supabase`:
   truy vấn và luật nghiệp vụ nằm ở `app/services/<domain>/` (Service Layer), route chỉ nhận request,
   gọi service, dựng response.
3. Không `print(` trong `app/`: dùng `logger = logging.getLogger(__name__)`, vì print không có mức,
   thời gian, tên module và không lọc được trên môi trường chạy thật. Kiểm bằng AST nên chuỗi và
   comment chứa chữ "print(" không bị tính nhầm.
"""
import ast
import re
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
API_DIR = APP_DIR / "api"
ENDPOINTS_DIR = API_DIR / "endpoints"
SERVICES_DIR = APP_DIR / "services"
SOURCE_OF_TRUTH = APP_DIR.parents[1] / "docs" / "source-of-truth.md"


def _py_files(directory: Path):
    skip = {"__pycache__", ".venv", "venv"}
    return sorted(p for p in directory.rglob("*.py") if not (skip & set(p.parts)))


def _rel(path: Path) -> str:
    return str(path.relative_to(APP_DIR.parent))


def test_no_loose_python_files_at_endpoints_and_services_root():
    loose = [
        _rel(p)
        for root in (ENDPOINTS_DIR, SERVICES_DIR)
        for p in root.glob("*.py")
        if p.name != "__init__.py"
    ]
    assert not loose, f"File .py rời ở gốc, hãy đưa vào package theo domain: {loose}"


def test_api_layer_does_not_query_database_directly():
    violations = []
    for path in _py_files(API_DIR):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "db":
                violations.append(f"{_rel(path)}:{node.lineno} gọi db()")
            elif isinstance(node, ast.ImportFrom) and node.module and (
                node.module == "supabase" or node.module.startswith(("app.db.supabase", "supabase."))
            ):
                violations.append(f"{_rel(path)}:{node.lineno} import {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "supabase" or alias.name.startswith(("app.db.supabase", "supabase.")):
                        violations.append(f"{_rel(path)}:{node.lineno} import {alias.name}")
    assert not violations, "Route phải gọi service thay vì truy vấn DB: " + "; ".join(violations)


def test_no_print_calls_in_app():
    violations = []
    for path in _py_files(APP_DIR):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                violations.append(f"{_rel(path)}:{node.lineno}")
    assert not violations, "Dùng logger thay cho print: " + ", ".join(violations)


def test_business_rule_codes_exist_in_source_of_truth():
    text = SOURCE_OF_TRUTH.read_text(encoding="utf-8")
    defined = set(re.findall(r"^\| (BR-\d{2}) \|", text, re.M))
    unknown = {
        f"{_rel(p)}: {code}"
        for p in _py_files(APP_DIR)
        for code in re.findall(r"BR-\d{2}", p.read_text(encoding="utf-8"))
        if code not in defined
    }
    assert not unknown, "Mã luật chưa có trong docs/source-of-truth.md:\n" + "\n".join(sorted(unknown))


def test_endpoints_do_not_depend_on_get_current_user_directly():
    """get_current_user không chặn tài khoản bị khoá (is_active=false): route phải dùng
    get_current_active_user hoặc require_* (đều kiểm is_active). Rà soát bảo mật 2026-12-14
    tìm thấy 31 route Learner (Tutor, learning-profile, placement, history) bỏ sót."""
    violations = [
        f"{_rel(p)}:{n}"
        for p in _py_files(ENDPOINTS_DIR)
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"\bget_current_user\b", line)
    ]
    assert not violations, "Dùng get_current_active_user thay cho get_current_user: " + ", ".join(violations)
