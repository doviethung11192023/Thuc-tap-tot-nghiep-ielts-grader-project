#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import lighthouse from "lighthouse";
import { authenticateOverCdp, clearHttpCache, launchRoleChrome } from "./auth-chrome.mjs";
import { resolveRoutes } from "./routes.mjs";
import { buildSummary, extractRouteMetrics, renderMarkdown } from "./summarize.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const args = {
    baseUrl: process.env.LH_BASE_URL || "https://moonlab.live",
    role: "all",
    device: "both",
    only: null,
    out: null,
    warmCache: false,
  };
  for (const raw of argv) {
    if (raw.startsWith("--base-url=")) args.baseUrl = raw.slice("--base-url=".length).replace(/\/+$/, "");
    else if (raw.startsWith("--role=")) args.role = raw.slice("--role=".length);
    else if (raw.startsWith("--device=")) args.device = raw.slice("--device=".length);
    else if (raw.startsWith("--only=")) args.only = raw.slice("--only=".length);
    else if (raw.startsWith("--out=")) args.out = raw.slice("--out=".length);
    else if (raw === "--warm-cache") args.warmCache = true;
  }
  return args;
}

function credentialsForRole(role) {
  if (role === "public") return null;
  const upper = role.toUpperCase();
  return {
    email: process.env[`LH_${upper}_EMAIL`],
    password: process.env[`LH_${upper}_PASSWORD`],
  };
}

function buildLighthouseConfig(device) {
  if (device === "desktop") {
    return {
      extends: "lighthouse:default",
      settings: {
        formFactor: "desktop",
        screenEmulation: {
          mobile: false,
          width: 1350,
          height: 940,
          deviceScaleFactor: 1,
          disabled: false,
        },
        throttling: {
          rttMs: 40,
          throughputKbps: 10240,
          cpuSlowdownMultiplier: 1,
          requestLatencyMs: 0,
          downloadThroughputKbps: 0,
          uploadThroughputKbps: 0,
        },
      },
    };
  }
  return {
    extends: "lighthouse:default",
  };
}

async function runSingleAudit({ url, port, device }) {
  const flags = {
    port,
    output: "json",
    logLevel: "error",
    disableStorageReset: true,
    onlyCategories: ["performance", "accessibility", "best-practices", "seo"],
  };
  const config = buildLighthouseConfig(device);
  const runnerResult = await lighthouse(url, flags, config);
  if (!runnerResult?.lhr) {
    throw new Error(`Lighthouse returned empty LHR for ${url} (${device})`);
  }
  return runnerResult.lhr;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const devices = args.device === "both" ? ["desktop", "mobile"] : [args.device];
  const runStamp = new Date().toISOString().replace(/[:.]/g, "-");
  const outDir = args.out
    ? path.resolve(args.out)
    : path.join(__dirname, "results", runStamp);
  const rawDir = path.join(outDir, "raw");
  const tmpProfilesDir = path.join(__dirname, ".tmp-profiles");
  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(tmpProfilesDir, { recursive: true });

  const routes = resolveRoutes({ roleFilter: args.role, onlyFilter: args.only });
  if (routes.length === 0) {
    console.error("No routes matched filters.");
    process.exit(1);
  }

  // Group routes by role so each role uses one fresh authenticated Chrome profile
  const rolesOrder = ["public", "student", "expert", "admin"].filter((r) =>
    routes.some((rt) => rt.role === r),
  );

  const records = [];
  for (const role of rolesOrder) {
    const roleRoutes = routes.filter((rt) => rt.role === role);
    const activeRoutes = roleRoutes.filter((rt) => !rt.skipped);
    const skippedRoutes = roleRoutes.filter((rt) => rt.skipped);

    for (const sr of skippedRoutes) {
      for (const device of devices) {
        records.push({
          role,
          pattern: sr.pattern,
          path: null,
          device,
          skipped: true,
          skipReason: sr.skipReason,
        });
      }
    }

    if (activeRoutes.length === 0) continue;

    console.log(`\n=== Role: ${role.toUpperCase()} (${activeRoutes.length} routes x ${devices.length} devices) ===`);
    const credentials = credentialsForRole(role);
    const chrome = await launchRoleChrome({
      role,
      baseUrl: args.baseUrl,
      credentials,
      userDataRoot: tmpProfilesDir,
    });

    try {
      for (const route of activeRoutes) {
        const targetUrl = `${args.baseUrl}${route.path}`;
        for (const device of devices) {
          const rawFile = `${role}__${route.slug}__${device}.json`;
          process.stdout.write(`Auditing [${role}/${device}] ${route.path} ... `);

          try {
            if (!args.warmCache) {
              await clearHttpCache(chrome.port);
            }
            let lhr = await runSingleAudit({ url: targetUrl, port: chrome.port, device });
            let authRedirected =
              role !== "public" && new URL(lhr.finalDisplayedUrl).pathname.startsWith("/login");

            if (authRedirected) {
              process.stdout.write("SESSION LOST, re-authenticating ... ");
              await authenticateOverCdp({
                port: chrome.port,
                baseUrl: args.baseUrl,
                credentials,
                role,
              });
              if (!args.warmCache) {
                await clearHttpCache(chrome.port);
              }
              lhr = await runSingleAudit({ url: targetUrl, port: chrome.port, device });
              authRedirected = new URL(lhr.finalDisplayedUrl).pathname.startsWith("/login");
            }

            fs.writeFileSync(path.join(rawDir, rawFile), JSON.stringify(lhr, null, 2));
            const record = {
              ...extractRouteMetrics(lhr, {
                role,
                pattern: route.pattern,
                path: route.path,
                device,
                url: targetUrl,
                authRedirected,
              }),
              rawFile,
            };
            records.push(record);

            const s = record.scores;
            console.log(
              `Perf=${s.performance} A11y=${s.accessibility} BP=${s.bestPractices} SEO=${s.seo} LCP=${record.metrics.lcpMs}ms TBT=${record.metrics.tbtMs}ms${authRedirected ? " [AUTH_REDIRECTED]" : ""}`,
            );
          } catch (err) {
            console.log(`FAILED (${err.message?.split("\n")[0]})`);
            records.push({
              role,
              pattern: route.pattern,
              path: route.path,
              device,
              url: targetUrl,
              finalDisplayedUrl: targetUrl,
              authRedirected: false,
              runtimeError: { code: "RUNNER_ERROR", message: String(err.message || err) },
              scores: { performance: null, accessibility: null, bestPractices: null, seo: null },
              metrics: {},
              consoleErrorCount: 0,
              consoleErrors: [],
              failingAudits: [],
            });
          }
        }
      }
    } finally {
      await chrome.cleanup();
    }
  }

  const summary = buildSummary(records);
  fs.writeFileSync(path.join(outDir, "summary.json"), JSON.stringify(summary, null, 2));
  fs.writeFileSync(path.join(outDir, "summary.md"), renderMarkdown(summary));

  console.log(`\nAudit complete! Results written to: ${outDir}`);
  console.log(`Summary MD: ${path.join(outDir, "summary.md")}`);
}

main().catch((err) => {
  console.error("Fatal error:", err);
  process.exit(1);
});
