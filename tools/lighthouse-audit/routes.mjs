import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DYNAMIC_ROUTES_PATH = path.join(__dirname, "dynamic-routes.json");

/**
 * Complete 42-route manifest matching every `page.tsx` under `frontend/src/app`.
 * Dynamic patterns are resolved at runtime using `dynamic-routes.json`.
 */
export const ROUTE_CATALOG = [
  // Public / Auth (6)
  { role: "public", pattern: "/", note: "Unauthenticated root redirects to /login" },
  { role: "public", pattern: "/login" },
  { role: "public", pattern: "/register" },
  { role: "public", pattern: "/forgot-password" },
  { role: "public", pattern: "/reset-password" },
  { role: "public", pattern: "/auth/callback", note: "OAuth callback route (redirects without code)" },

  // Student (16)
  { role: "student", pattern: "/dashboard", note: "Redirects to /learning-profile" },
  { role: "student", pattern: "/learning-profile" },
  { role: "student", pattern: "/learning-profile/placement" },
  { role: "student", pattern: "/test-practice" },
  { role: "student", pattern: "/test-practice/history" },
  { role: "student", pattern: "/history", note: "Redirects to /test-practice/history" },
  { role: "student", pattern: "/profile" },
  { role: "student", pattern: "/results/[essayId]", dynamic: true },
  { role: "student", pattern: "/test-practice/set/[setId]", dynamic: true },
  { role: "student", pattern: "/test-practice/set/[setId]/test/[testId]", dynamic: true },
  { role: "student", pattern: "/test-practice/listening/[testId]", dynamic: true },
  { role: "student", pattern: "/test-practice/reading/[testId]", dynamic: true },
  { role: "student", pattern: "/test-practice/writing/[testId]", dynamic: true },
  { role: "student", pattern: "/test-practice/speaking/[testId]", dynamic: true },
  { role: "student", pattern: "/test-practice/[skill]/[testId]/detail", dynamic: true },
  { role: "student", pattern: "/test-practice/[skill]/[testId]/summary", dynamic: true },

  // Expert (3)
  { role: "expert", pattern: "/expert/assignments" },
  { role: "expert", pattern: "/expert/profile" },
  { role: "expert", pattern: "/expert/assignments/[assignmentId]", dynamic: true },

  // Admin (17)
  { role: "admin", pattern: "/admin/statistics" },
  { role: "admin", pattern: "/admin/users" },
  { role: "admin", pattern: "/admin/tests" },
  { role: "admin", pattern: "/admin/reviews" },
  { role: "admin", pattern: "/admin/ai-gap" },
  { role: "admin", pattern: "/admin/ai-services" },
  { role: "admin", pattern: "/admin/ai-services/keys" },
  { role: "admin", pattern: "/admin/ai-services/models" },
  { role: "admin", pattern: "/admin/ai-services/prompts" },
  { role: "admin", pattern: "/admin/ai-services/runs" },
  { role: "admin", pattern: "/admin/ai-services/usage" },
  { role: "admin", pattern: "/admin/audit-logs" },
  { role: "admin", pattern: "/admin/logs", note: "Observed 404 on live moonlab.live" },
  { role: "admin", pattern: "/admin/settings" },
  { role: "admin", pattern: "/admin/tests/[testId]/edit", dynamic: true },
  { role: "admin", pattern: "/admin/ai-gap/[attemptId]", dynamic: true },
  { role: "admin", pattern: "/admin/ai-services/runs/[runId]", dynamic: true },
];

export function loadDynamicMap(customPath = DYNAMIC_ROUTES_PATH) {
  if (!fs.existsSync(customPath)) return {};
  return JSON.parse(fs.readFileSync(customPath, "utf8"));
}

export function slugifyRoute(pattern) {
  if (pattern === "/") return "root";
  return pattern
    .replace(/^\//, "")
    .replace(/[/?&=[\]]+/g, "_")
    .replace(/_+$/, "");
}

export function resolveRoutes({ roleFilter = "all", onlyFilter = null, dynamicMapPath } = {}) {
  const dynamicMap = loadDynamicMap(dynamicMapPath);
  const onlySet = onlyFilter
    ? new Set(
        onlyFilter
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      )
    : null;

  return ROUTE_CATALOG.filter((entry) => {
    if (roleFilter !== "all" && entry.role !== roleFilter) return false;
    if (onlySet && !onlySet.has(entry.pattern) && !onlySet.has(dynamicMap[entry.pattern])) {
      return false;
    }
    return true;
  }).map((entry) => {
    const resolvedPath = entry.dynamic ? dynamicMap[entry.pattern] ?? null : entry.pattern;
    return {
      ...entry,
      slug: slugifyRoute(entry.pattern),
      path: resolvedPath,
      skipped: entry.dynamic && !resolvedPath,
      skipReason: entry.dynamic && !resolvedPath ? "No live ID available in dynamic-routes.json" : null,
    };
  });
}
