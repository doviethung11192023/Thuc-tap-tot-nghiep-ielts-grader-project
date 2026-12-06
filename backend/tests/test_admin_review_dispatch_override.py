"""Unit tests cho Phase 1: Hybrid Admin Override RPC & Safe 409 Fallback."""
import pytest
from tests.fake_supabase import FakeSupabase

from app.core.domain_errors import DomainError
from app.services.expert import admin_review_dispatch_service, sla_service


def _seed_dispatch_fake(*, max_active_reviews=2, target_open_count=2, has_open_for_req=True):
    assignments = []
    if has_open_for_req:
        assignments.append({
            "id": "asgn_old",
            "request_id": "req1",
            "attempt_id": "att1",
            "expert_id": "exp_prev",
            "ended_at": None,
        })
    for idx in range(target_open_count):
        assignments.append({
            "id": f"asgn_tgt_{idx}",
            "request_id": f"req_other_{idx}",
            "attempt_id": f"att_other_{idx}",
            "expert_id": "exp_target",
            "ended_at": None,
        })
    return FakeSupabase(
        review_requests=[{"id": "req1", "attempt_id": "att1", "status": "assigned" if has_open_for_req else "waiting"}],
        expert_profiles=[{"user_id": "exp_target", "is_available": True, "max_active_reviews": max_active_reviews}],
        profiles=[{"id": "exp_target", "email": "target@moonlab.vn", "full_name": "Target Expert", "is_active": True}],
        review_assignments=assignments,
        system_settings=[],
        audit_logs=[],
    )


def test_admin_assign_uses_atomic_rpc_and_records_capacity_override(monkeypatch):
    fake = _seed_dispatch_fake(max_active_reviews=2, target_open_count=2)

    def _rpc_override(**kwargs):
        assert kwargs["p_request_id"] == "req1"
        assert kwargs["p_target_expert_id"] == "exp_target"
        assert kwargs["p_admin_user_id"] == "admin-123"
        return {
            "assignment_id": "asgn_new_rpc",
            "attempt_id": "att1",
            "previous_expert_id": "exp_prev",
            "reassigned": True,
            "capacity_override": True,
            "expert_active_load_before": 2,
            "expert_max_active_reviews": 2,
        }

    fake._rpc_admin_assign_review_atomic = _rpc_override
    monkeypatch.setattr(admin_review_dispatch_service, "db", lambda: fake)
    monkeypatch.setattr("app.services.admin.staff_accounts.db", lambda: fake)
    monkeypatch.setattr(sla_service, "_sla_cache", None)
    monkeypatch.setattr(admin_review_dispatch_service, "notify_expert_assigned", lambda **_k: None)

    out = admin_review_dispatch_service.admin_assign_review_request("req1", "exp_target", "admin-123", "Defense override")

    assert out["assignment_id"] == "asgn_new_rpc"
    assert out["reassigned"] is True
    assert out["capacity_override"] is True
    assert fake.tables["audit_logs"][0]["action"] == "reassign_review"
    assert fake.tables["audit_logs"][0]["after"]["capacity_override"] is True


def test_admin_assign_fallback_blocks_409_before_closing_old_assignment(monkeypatch):
    fake = _seed_dispatch_fake(max_active_reviews=2, target_open_count=2, has_open_for_req=True)

    def _missing_rpc(**_kwargs):
        raise Exception("PGRST202: Could not find the function public.admin_assign_review_atomic")

    fake._rpc_admin_assign_review_atomic = _missing_rpc
    monkeypatch.setattr(admin_review_dispatch_service, "db", lambda: fake)
    monkeypatch.setattr("app.services.admin.staff_accounts.db", lambda: fake)
    monkeypatch.setattr(sla_service, "_sla_cache", None)
    monkeypatch.setattr(admin_review_dispatch_service, "notify_expert_assigned", lambda **_k: None)

    with pytest.raises(DomainError) as exc_info:
        admin_review_dispatch_service.admin_assign_review_request("req1", "exp_target", "admin-123", "Try assign")

    assert exc_info.value.status_code == 409
    old_asgn = next(a for a in fake.tables["review_assignments"] if a["id"] == "asgn_old")
    assert old_asgn["ended_at"] is None
    assert "end_reason" not in old_asgn
    assert fake.tables["review_requests"][0]["status"] == "assigned"
    assert fake.tables["audit_logs"] == []


def test_admin_assign_fallback_succeeds_when_under_capacity(monkeypatch):
    fake = _seed_dispatch_fake(max_active_reviews=2, target_open_count=1, has_open_for_req=True)

    def _missing_rpc(**_kwargs):
        raise Exception("PGRST202: Could not find the function public.admin_assign_review_atomic")

    fake._rpc_admin_assign_review_atomic = _missing_rpc
    monkeypatch.setattr(admin_review_dispatch_service, "db", lambda: fake)
    monkeypatch.setattr("app.services.admin.staff_accounts.db", lambda: fake)
    monkeypatch.setattr(sla_service, "_sla_cache", None)
    monkeypatch.setattr(admin_review_dispatch_service, "notify_expert_assigned", lambda **_k: None)

    out = admin_review_dispatch_service.admin_assign_review_request("req1", "exp_target", "admin-123", "Reassign ok")

    assert out["reassigned"] is True
    assert out["capacity_override"] is False
    old_asgn = next(a for a in fake.tables["review_assignments"] if a["id"] == "asgn_old")
    assert old_asgn["end_reason"] == "reassigned"
    assert old_asgn["reassigned_by"] == "admin-123"
    assert len(fake.tables["review_assignments"]) == 3
    assert fake.tables["audit_logs"][0]["after"]["capacity_override"] is False
