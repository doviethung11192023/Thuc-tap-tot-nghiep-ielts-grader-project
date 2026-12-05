// Admin feature flow covering all admin endpoints from moonlab.live.har.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { API_URL } from '../config.js';
import { authHeaders } from '../auth.js';

function getApi(path, token, name) {
  const res = http.get(`${API_URL}${path}`, {
    headers: authHeaders(token),
    tags: { role: 'admin', name },
  });
  check(res, { [`admin ${name} 200`]: (r) => r.status === 200 });
  return res;
}

export function discoverAdminFixtures(session) {
  if (!session?.token) return {};
  const headers = authHeaders(session.token);
  const runsRes = http.get(`${API_URL}/admin/grading-runs?page=1&limit=5`, { headers });
  const runs = runsRes.status === 200 ? runsRes.json('data.items') || [] : [];
  const testsRes = http.get(`${API_URL}/admin/tests?page=1&limit=5&sort_by=newest&test_format=full`, { headers });
  const tests = testsRes.status === 200 ? testsRes.json('data.items') || [] : [];
  return {
    runId: runs[0]?.id || null,
    testId: tests[0]?.id || null,
  };
}

export function runAdminFlow(session, fixtures = {}) {
  if (!session?.token) return;
  const t = session.token;

  group('admin_operations_and_monitoring', () => {
    getApi('/admin/statistics', t, 'admin_statistics');
    getApi('/admin/alerts', t, 'admin_alerts');
    getApi('/admin/users?page=1&limit=10', t, 'admin_users');
    getApi('/admin/tests?page=1&limit=10&sort_by=newest&test_format=full', t, 'admin_tests');
    getApi('/admin/test-sets', t, 'admin_test_sets');
    getApi('/admin/reviews?page=1&limit=15', t, 'admin_reviews');
    getApi('/admin/experts/performance?period=30d&flagged_only=false', t, 'admin_experts_perf');
    getApi('/admin/audit-logs?page=1&limit=20', t, 'admin_audit_logs');
    getApi('/admin/core/settings', t, 'admin_settings');
    getApi('/admin/core/band-conversions?skill=reading', t, 'admin_band_conversions');
  });

  sleep(0.3 + Math.random() * 0.4);

  group('admin_ai_services_and_gap', () => {
    getApi('/admin/ai-expert-gap?days=30&group_by=none', t, 'admin_ai_gap');
    getApi('/admin/ai-expert-gap/cases?days=30&criterion=overall&min_abs=1&direction=all&page=1&limit=20', t, 'admin_ai_gap_cases');
    getApi('/admin/ai-services/health?service=all', t, 'admin_ai_health');
    getApi('/admin/ai-services/keys', t, 'admin_ai_keys');
    getApi('/admin/ai-services/runtime-config', t, 'admin_ai_runtime_config');
    getApi('/admin/ai-pricing', t, 'admin_ai_pricing');
    getApi('/admin/prompts', t, 'admin_prompts');
    getApi('/admin/grading-runs?page=1&limit=20', t, 'admin_grading_runs');
    getApi('/admin/ai-usage?month=2026-12&group_by=day', t, 'admin_ai_usage');
    if (fixtures.runId) {
      getApi(`/admin/grading-runs/${fixtures.runId}`, t, 'admin_grading_run_detail');
    }
    if (fixtures.testId) {
      getApi(`/admin/tests/${fixtures.testId}`, t, 'admin_test_detail');
    }
  });
}
