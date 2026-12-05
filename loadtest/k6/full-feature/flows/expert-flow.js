// Expert feature flow covering all expert endpoints from moonlab.live.har.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { API_URL } from '../config.js';
import { authHeaders } from '../auth.js';

function getApi(path, token, name) {
  const res = http.get(`${API_URL}${path}`, {
    headers: authHeaders(token),
    tags: { role: 'expert', name },
  });
  check(res, { [`expert ${name} 200`]: (r) => r.status === 200 });
  return res;
}

export function discoverExpertFixtures(session) {
  if (!session?.token) return {};
  const headers = authHeaders(session.token);
  for (const filter of ['active', 'completed', 'all']) {
    const res = http.get(`${API_URL}/expert/assignments?status_filter=${filter}`, { headers });
    if (res.status !== 200) continue;
    const body = res.json();
    const items = Array.isArray(body) ? body : (body?.data?.items || body?.data || []);
    const first = Array.isArray(items) ? items[0] : null;
    if (first?.id || first?.assignment_id) {
      return { assignmentId: first.id || first.assignment_id };
    }
  }
  return { assignmentId: null };
}

export function runExpertFlow(session, fixtures = {}) {
  if (!session?.token) return;
  const t = session.token;

  group('expert_workspace', () => {
    getApi('/expert/me', t, 'expert_me');
    getApi('/expert/me/performance', t, 'expert_performance');
    getApi('/notifications?limit=30', t, 'expert_notifications');
    getApi('/users/me/guide-preferences', t, 'expert_guide_prefs');
    getApi('/expert/assignments?status_filter=active', t, 'expert_assignments');
    sleep(0.3 + Math.random() * 0.4);
    if (fixtures.assignmentId) {
      getApi(`/expert/assignments/${fixtures.assignmentId}/workspace`, t, 'expert_assignment_workspace');
    }
  });
}
