// Student feature flow covering all read/practice endpoints from moonlab.live.har.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { API_URL } from '../config.js';
import { authHeaders } from '../auth.js';

function getApi(path, token, name) {
  const res = http.get(`${API_URL}${path}`, {
    headers: authHeaders(token),
    tags: { role: 'student', name },
  });
  check(res, { [`student ${name} 200`]: (r) => r.status === 200 });
  return res;
}

export function discoverStudentFixtures(session) {
  if (!session?.token) return {};
  const headers = authHeaders(session.token);
  const testsRes = http.get(`${API_URL}/test-practice/tests?page=1&limit=20`, { headers });
  const items = testsRes.status === 200 ? testsRes.json('data.items') || [] : [];
  const testId = items[0]?.id || null;

  const histRes = http.get(`${API_URL}/student/history?page=1&limit=20`, { headers });
  const histItems = histRes.status === 200 ? histRes.json('data.items') || [] : [];
  const detailCapable = histItems.find(
    (x) => (x.skill || '').toLowerCase() !== 'writing' && (x.attempt_id || x.id)
  );
  const attemptId = detailCapable?.attempt_id || detailCapable?.id || histItems[0]?.attempt_id || histItems[0]?.id || null;

  let essayId = histItems.find((x) => x.essay_id)?.essay_id || null;
  if (!essayId) {
    const writingHistRes = http.get(`${API_URL}/student/history?page=1&limit=10&skill=writing`, { headers });
    const writingItems = writingHistRes.status === 200 ? writingHistRes.json('data.items') || [] : [];
    const writingAttemptId = writingItems[0]?.attempt_id || writingItems[0]?.id || null;
    if (writingAttemptId) {
      const summaryRes = http.get(`${API_URL}/test-practice/attempts/${writingAttemptId}/summary`, { headers });
      const tasks = summaryRes.status === 200 ? summaryRes.json('data.writing.tasks') || summaryRes.json('data.tasks') || [] : [];
      essayId = (Array.isArray(tasks) ? tasks.find((t) => t.essay_id)?.essay_id : null) || null;
    }
  }

  return { testId, attemptId, essayId };
}

export function runStudentFlow(session, fixtures = {}) {
  if (!session?.token) return;
  const t = session.token;

  group('student_learning_profile_and_shell', () => {
    getApi('/users/me', t, 'student_users_me');
    getApi('/users/me/goals', t, 'student_goals');
    getApi('/users/me/guide-preferences', t, 'student_guide_prefs');
    getApi('/notifications?limit=30', t, 'student_notifications');
    getApi('/test-practice/learning-profile', t, 'student_learning_profile');
    getApi('/test-practice/learning-profile/test-practice', t, 'student_lp_practice');
    getApi('/test-practice/learning-profile/streak-summary', t, 'student_streak');
    getApi('/test-practice/learning-profile/next-step', t, 'student_next_step');
    getApi('/test-practice/placement/status', t, 'student_placement_status');
  });

  sleep(0.4 + Math.random() * 0.5);

  group('student_practice_and_history', () => {
    getApi('/test-practice/tests?page=1&limit=100', t, 'student_tests_list');
    getApi('/test-practice/mock/summary', t, 'student_mock_summary');
    getApi('/student/history?page=1&limit=50', t, 'student_history');

    if (fixtures.testId) {
      getApi(`/test-practice/tests/${fixtures.testId}/content`, t, 'student_test_content');
    }
    if (fixtures.attemptId) {
      getApi(`/test-practice/attempts/${fixtures.attemptId}/summary`, t, 'student_attempt_summary');
      getApi(`/test-practice/attempts/${fixtures.attemptId}/detail`, t, 'student_attempt_detail');
    }
    if (fixtures.essayId) {
      getApi(`/essays/${fixtures.essayId}/results`, t, 'student_essay_results');
    }
  });
}
