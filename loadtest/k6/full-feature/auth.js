// Supabase password-grant authentication helper derived from moonlab.live.har.
import http from 'k6/http';
import { check } from 'k6';

const SUPABASE_URL = (__ENV.SUPABASE_URL || 'https://peozqycguicekozognbb.supabase.co').replace(/\/+$/, '');
const SUPABASE_ANON_KEY = __ENV.SUPABASE_ANON_KEY || '';

function signInRole(role, email, password) {
  if (!email || !password) {
    console.warn(`[auth] Skipping ${role} login (missing credentials in env).`);
    return null;
  }
  if (!SUPABASE_ANON_KEY) {
    throw new Error('SUPABASE_ANON_KEY is required for Supabase /auth/v1/token login.');
  }

  const res = http.post(
    `${SUPABASE_URL}/auth/v1/token?grant_type=password`,
    JSON.stringify({ email, password }),
    {
      headers: {
        apikey: SUPABASE_ANON_KEY,
        'Content-Type': 'application/json',
      },
      tags: { role: 'auth', name: `auth_login_${role}` },
    },
  );

  const ok = check(res, {
    [`auth ${role} 200`]: (r) => r.status === 200,
    [`auth ${role} has token`]: (r) => Boolean(r.json('access_token')),
  });
  if (!ok) {
    throw new Error(`[auth] ${role} login failed (HTTP ${res.status}): ${res.body?.slice(0, 200)}`);
  }

  return {
    token: res.json('access_token'),
    userId: res.json('user.id') || '',
  };
}

export function authenticateAllRoles() {
  return {
    student: signInRole('student', __ENV.MOONLAB_STUDENT_EMAIL, __ENV.MOONLAB_STUDENT_PASSWORD),
    expert: signInRole('expert', __ENV.MOONLAB_EXPERT_EMAIL, __ENV.MOONLAB_EXPERT_PASSWORD),
    admin: signInRole('admin', __ENV.MOONLAB_ADMIN_EMAIL, __ENV.MOONLAB_ADMIN_PASSWORD),
  };
}

export function authHeaders(token) {
  return {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
  };
}
