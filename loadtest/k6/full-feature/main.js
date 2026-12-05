// Main Grafana k6 entrypoint for MoonLab IELTS full-feature & weighted load suite.
import { sleep } from 'k6';
import { buildOptions, MODE, PRESET, ROLE_WEIGHTS, SCENARIO } from './config.js';
import { authenticateAllRoles } from './auth.js';
import { runPublicFlow } from './flows/public-flow.js';
import { discoverStudentFixtures, runStudentFlow } from './flows/student-flow.js';
import { discoverExpertFixtures, runExpertFlow } from './flows/expert-flow.js';
import { discoverAdminFixtures, runAdminFlow } from './flows/admin-flow.js';
import { createHandleSummary } from './lib/reporter.js';

export const options = buildOptions();
export const handleSummary = createHandleSummary({
  scenario: SCENARIO,
  mode: MODE,
  preset: PRESET,
});

export function setup() {
  const sessions = authenticateAllRoles();
  return {
    sessions,
    fixtures: {
      student: discoverStudentFixtures(sessions.student),
      expert: discoverExpertFixtures(sessions.expert),
      admin: discoverAdminFixtures(sessions.admin),
    },
  };
}

function pickWeightedRole() {
  const r = Math.random();
  const s = ROLE_WEIGHTS.student;
  const p = s + ROLE_WEIGHTS.public;
  const e = p + ROLE_WEIGHTS.expert;
  if (r < s) return 'student';
  if (r < p) return 'public';
  if (r < e) return 'expert';
  return 'admin';
}

export default function (data) {
  const { sessions, fixtures } = data;

  if (MODE === 'full') {
    runPublicFlow();
    runStudentFlow(sessions.student, fixtures.student);
    runExpertFlow(sessions.expert, fixtures.expert);
    runAdminFlow(sessions.admin, fixtures.admin);
  } else {
    const picked = pickWeightedRole();
    if (picked === 'student' && sessions.student) {
      runStudentFlow(sessions.student, fixtures.student);
    } else if (picked === 'expert' && sessions.expert) {
      runExpertFlow(sessions.expert, fixtures.expert);
    } else if (picked === 'admin' && sessions.admin) {
      runAdminFlow(sessions.admin, fixtures.admin);
    } else {
      runPublicFlow();
    }
  }

  sleep(0.8 + Math.random() * 1.2);
}
