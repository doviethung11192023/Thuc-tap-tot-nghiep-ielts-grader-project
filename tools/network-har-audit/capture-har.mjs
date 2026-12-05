#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { resolveChromePath } from "../lighthouse-audit/auth-chrome.mjs";
import { loadDynamicMap, resolveRoutes, slugifyRoute } from "../lighthouse-audit/routes.mjs";
import { mergeAndSanitizeHars, performSafeInteractions } from "./har-utils.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { chromium } = require(path.resolve(__dirname, "../lighthouse-audit/node_modules/playwright-core"));

const BASE_URL = (process.env.MOONLAB_BASE_URL || "https://moonlab.live").replace(/\/+$/, "");
const RESULTS_DIR = path.join(__dirname, "results");
const RAW_HAR_DIR = path.join(RESULTS_DIR, "raw-hars");
const MERGED_HAR_PATH = path.resolve(__dirname, "../../loadtest/har/moonlab.live.har");

function getCredentials(role) {
  if (role === "public") return null;
  const u = role.toUpperCase();
  const email = process.env[`MOONLAB_${u}_EMAIL`] || process.env[`LH_${u}_EMAIL`];
  const password = process.env[`MOONLAB_${u}_PASSWORD`] || process.env[`LH_${u}_PASSWORD`];
  if (!email || !password) throw new Error(`Missing env credentials for ${role}`);
  return { email, password };
}

async function loginRole(page, creds) {
  await page.goto(`${BASE_URL}/login`, { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForSelector("#email", { state: "visible", timeout: 15000 });
  await page.waitForTimeout(600);
  await page.fill("#email", creds.email);
  await page.fill("#password", creds.password);
  await page.click('button[type="submit"]');
  await page.waitForFunction(
    () => !window.location.pathname.startsWith("/login") && Boolean(localStorage.getItem("supabase_access_token")),
    null,
    { timeout: 30000 },
  );
  await page.waitForLoadState("networkidle", { timeout: 10000 }).catch(() => {});
  await page.waitForTimeout(800);
}

async function discoverDynamicAiGapPath(page) {
  return page.evaluate(() => {
    const link = Array.from(document.querySelectorAll("a[href]")).find((a) =>
      /\/admin\/ai-gap\/[0-9a-f-]{8,}/i.test(a.getAttribute("href") || ""),
    );
    return link ? link.getAttribute("href") : null;
  });
}

async function visitRoute(page, route, baseUrl) {
  const url = `${baseUrl}${route.path}`;
  const consoleErrors = [];
  const pageErrors = [];
  const failedRequests = [];
  const apiCalls = [];
  const reqStarts = new Map();

  const onConsole = (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text().slice(0, 300));
  };
  const onPageError = (err) => pageErrors.push(String(err).slice(0, 300));
  const onRequest = (req) => reqStarts.set(req, Date.now());
  const onRequestFailed = (req) => {
    failedRequests.push({ url: req.url(), method: req.method(), error: req.failure()?.errorText || "failed" });
  };
  const onResponse = async (res) => {
    const req = res.request();
    const resUrl = res.url();
    const status = res.status();
    const durationMs = Date.now() - (reqStarts.get(req) || Date.now());
    const isApi = /\/api\/|supabase\.co\//i.test(resUrl);
    if (status >= 400) {
      failedRequests.push({ url: resUrl, method: req.method(), status });
    }
    if (isApi) {
      const headers = res.headers();
      const sizeBytes = Number(headers["content-length"] || 0);
      apiCalls.push({ method: req.method(), url: resUrl, status, durationMs, sizeBytes });
    }
  };

  page.on("console", onConsole);
  page.on("pageerror", onPageError);
  page.on("request", onRequest);
  page.on("requestfailed", onRequestFailed);
  page.on("response", onResponse);

  const t0 = Date.now();
  let httpStatus = null;
  let navigationError = null;
  try {
    const resp = await page.goto(url, { waitUntil: "domcontentloaded", timeout: 30000 });
    httpStatus = resp ? resp.status() : null;
    await page.waitForLoadState("networkidle", { timeout: 10000 }).catch(() => {});
    await page.waitForTimeout(700);
    await performSafeInteractions(page);
  } catch (err) {
    navigationError = String(err.message || err).slice(0, 300);
  }
  const loadTimeMs = Date.now() - t0;
  const finalUrl = page.url();
  const title = await page.title().catch(() => "");

  page.off("console", onConsole);
  page.off("pageerror", onPageError);
  page.off("request", onRequest);
  page.off("requestfailed", onRequestFailed);
  page.off("response", onResponse);

  return {
    role: route.role,
    pattern: route.pattern,
    resolvedPath: route.path,
    finalUrl,
    title,
    httpStatus,
    loadTimeMs,
    skipped: false,
    navigationError,
    consoleErrors,
    pageErrors,
    failedRequests,
    apiCalls,
  };
}

async function main() {
  fs.mkdirSync(RAW_HAR_DIR, { recursive: true });
  const executablePath = resolveChromePath();
  const browser = await chromium.launch({ executablePath, headless: true });

  const allRoutes = resolveRoutes({ roleFilter: "all" });
  const dynamicMap = loadDynamicMap();
  const roles = ["public", "student", "expert", "admin"];
  const harFiles = [];
  const healthRecords = [];
  let discoveredAiGapPath = null;

  try {
    for (const role of roles) {
      const roleHarPath = path.join(RAW_HAR_DIR, `${role}.har`);
      harFiles.push({ role, filePath: roleHarPath });

      const context = await browser.newContext({
        viewport: { width: 1366, height: 860 },
        recordHar: { path: roleHarPath, mode: "full", content: "embed" },
      });
      const page = await context.newPage();
      page.setDefaultTimeout(25000);

      if (role !== "public") {
        console.log(`[${role}] Logging in...`);
        await loginRole(page, getCredentials(role));
      }

      const roleRoutes = allRoutes.filter((r) => r.role === role);
      for (const route of roleRoutes) {
        if (route.pattern === "/admin/ai-gap/[attemptId]" && !route.path && discoveredAiGapPath) {
          route.path = discoveredAiGapPath;
          route.skipped = false;
          route.skipReason = null;
        }

        if (route.skipped || !route.path) {
          console.log(`[${role}] SKIP ${route.pattern} (${route.skipReason})`);
          healthRecords.push({
            role: route.role,
            pattern: route.pattern,
            resolvedPath: null,
            skipped: true,
            skipReason: route.skipReason,
            consoleErrors: [],
            pageErrors: [],
            failedRequests: [],
            apiCalls: [],
          });
          continue;
        }

        console.log(`[${role}] Visiting ${route.path} ...`);
        const rec = await visitRoute(page, route, BASE_URL);
        healthRecords.push(rec);

        if (route.pattern === "/admin/ai-gap" && !dynamicMap["/admin/ai-gap/[attemptId]"]) {
          discoveredAiGapPath = await discoverDynamicAiGapPath(page);
          if (discoveredAiGapPath) console.log(`[admin] Discovered dynamic ai-gap route: ${discoveredAiGapPath}`);
        }
      }

      await context.close(); // Flushes HAR to disk
      console.log(`[${role}] Saved HAR -> ${roleHarPath}`);
    }
  } finally {
    await browser.close();
  }

  const healthOut = path.join(RESULTS_DIR, "route-health.json");
  fs.writeFileSync(healthOut, JSON.stringify({ generatedAt: new Date().toISOString(), baseUrl: BASE_URL, routes: healthRecords }, null, 2));
  const mergeStats = mergeAndSanitizeHars(harFiles, MERGED_HAR_PATH);
  console.log(`Merged & sanitized HAR: ${MERGED_HAR_PATH} (${mergeStats.pages} pages, ${mergeStats.entries} entries)`);
  console.log(`Route health saved: ${healthOut} (${healthRecords.length} routes)`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
