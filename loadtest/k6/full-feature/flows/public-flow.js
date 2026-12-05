// Public routes & unauthenticated checks derived from moonlab.live.har.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { API_URL, BASE_URL } from '../config.js';

function getPage(path, name) {
  const res = http.get(`${BASE_URL}${path}`, {
    tags: { role: 'public', name },
    redirects: 3,
  });
  check(res, { [`public ${name} 200`]: (r) => r.status === 200 });
  return res;
}

export function runPublicFlow() {
  group('public_pages', () => {
    getPage('/login', 'public_login');
    sleep(0.3 + Math.random() * 0.4);
    getPage('/register', 'public_register');
    sleep(0.3 + Math.random() * 0.4);
    getPage('/forgot-password', 'public_forgot_password');

    const catalog = http.get(`${API_URL}/test-practice/tests?page=1&limit=12`, {
      tags: { role: 'public', name: 'public_tests_catalog' },
    });
    check(catalog, { 'public tests catalog 200': (r) => r.status === 200 });
  });
}
