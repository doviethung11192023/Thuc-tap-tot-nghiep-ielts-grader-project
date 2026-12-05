import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { resolveRoutes } from "./routes.mjs";

function num(val) {
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

function score100(category) {
  return typeof category?.score === "number" ? Math.round(category.score * 100) : null;
}

function round(val, digits = 0) {
  if (val === null || val === undefined) return null;
  const factor = 10 ** digits;
  return Math.round(val * factor) / factor;
}

export function extractRouteMetrics(lhr, meta) {
  const audits = lhr.audits || {};
  const categories = lhr.categories || {};
  const totalBytes = audits["total-byte-weight"]?.numericValue ?? null;

  const failingAudits = [];
  for (const [id, audit] of Object.entries(audits)) {
    if (
      audit.score !== null &&
      audit.score < 0.9 &&
      audit.scoreDisplayMode !== "notApplicable" &&
      audit.scoreDisplayMode !== "informative" &&
      audit.scoreDisplayMode !== "manual"
    ) {
      failingAudits.push({
        id,
        title: audit.title,
        score: audit.score,
        displayValue: audit.displayValue || null,
        overallSavingsMs: audit.details?.overallSavingsMs ?? 0,
        overallSavingsBytes: audit.details?.overallSavingsBytes ?? 0,
        itemCount: Array.isArray(audit.details?.items) ? audit.details.items.length : 0,
      });
    }
  }

  const categoryAuditMembership = {};
  for (const [catKey, catVal] of Object.entries(categories)) {
    categoryAuditMembership[catKey] = new Set(
      (catVal.auditRefs || []).map((ref) => ref.id),
    );
  }

  const consoleErrors = (audits["errors-in-console"]?.details?.items || []).map((item) => ({
    source: item.source || null,
    description: item.description || item.sourceLocation?.url || "Unknown console error",
    url: item.sourceLocation?.url || null,
  }));

  return {
    role: meta.role,
    pattern: meta.pattern,
    path: meta.path,
    device: meta.device,
    url: meta.url,
    finalDisplayedUrl: lhr.finalDisplayedUrl,
    authRedirected: Boolean(meta.authRedirected),
    httpStatus: lhr.audits?.["http-status-code"]?.numericValue ?? null,
    runtimeError: lhr.runtimeError
      ? { code: lhr.runtimeError.code, message: lhr.runtimeError.message }
      : null,
    scores: {
      performance: score100(categories.performance),
      accessibility: score100(categories.accessibility),
      bestPractices: score100(categories["best-practices"]),
      seo: score100(categories.seo),
    },
    metrics: {
      fcpMs: round(num(audits["first-contentful-paint"]?.numericValue), 0),
      lcpMs: round(num(audits["largest-contentful-paint"]?.numericValue), 0),
      tbtMs: round(num(audits["total-blocking-time"]?.numericValue), 0),
      cls: round(num(audits["cumulative-layout-shift"]?.numericValue), 3),
      siMs: round(num(audits["speed-index"]?.numericValue), 0),
      ttfbMs: round(num(audits["server-response-time"]?.numericValue), 0),
      transferKb: totalBytes !== null ? round(totalBytes / 1024, 1) : null,
    },
    consoleErrorCount: consoleErrors.length,
    consoleErrors,
    failingAudits: failingAudits.map((fa) => ({
      ...fa,
      categories: Object.entries(categoryAuditMembership)
        .filter(([, set]) => set.has(fa.id))
        .map(([cat]) => cat),
    })),
  };
}

function avg(arr) {
  const valid = arr.filter((v) => typeof v === "number" && Number.isFinite(v));
  if (valid.length === 0) return null;
  return round(valid.reduce((a, b) => a + b, 0) / valid.length, 1);
}

function aggregateFailingAudits(records) {
  const map = new Map();
  for (const r of records) {
    if (r.skipped || r.runtimeError) continue;
    for (const fa of r.failingAudits || []) {
      const existing = map.get(fa.id) || {
        id: fa.id,
        title: fa.title,
        categories: new Set(),
        occurrences: 0,
        routes: [],
        totalSavingsMs: 0,
        totalSavingsKb: 0,
      };
      existing.occurrences += 1;
      for (const c of fa.categories || []) existing.categories.add(c);
      existing.totalSavingsMs += fa.overallSavingsMs || 0;
      existing.totalSavingsKb += (fa.overallSavingsBytes || 0) / 1024;
      existing.routes.push(`${r.pattern} (${r.device})`);
      map.set(fa.id, existing);
    }
  }
  return [...map.values()]
    .map((x) => ({
      ...x,
      categories: [...x.categories],
      totalSavingsMs: round(x.totalSavingsMs, 0),
      totalSavingsKb: round(x.totalSavingsKb, 1),
    }))
    .sort((a, b) => b.occurrences - a.occurrences || b.totalSavingsMs - a.totalSavingsMs);
}

export function buildSummary(records) {
  const validByDevice = (dev) =>
    records.filter((r) => r.device === dev && !r.skipped && !r.runtimeError && !r.authRedirected);

  const deviceStats = {};
  for (const dev of ["desktop", "mobile"]) {
    const list = validByDevice(dev);
    deviceStats[dev] = {
      count: list.length,
      avgScores: {
        performance: avg(list.map((r) => r.scores?.performance)),
        accessibility: avg(list.map((r) => r.scores?.accessibility)),
        bestPractices: avg(list.map((r) => r.scores?.bestPractices)),
        seo: avg(list.map((r) => r.scores?.seo)),
      },
      avgMetrics: {
        fcpMs: avg(list.map((r) => r.metrics?.fcpMs)),
        lcpMs: avg(list.map((r) => r.metrics?.lcpMs)),
        tbtMs: avg(list.map((r) => r.metrics?.tbtMs)),
        cls: avg(list.map((r) => r.metrics?.cls)),
        ttfbMs: avg(list.map((r) => r.metrics?.ttfbMs)),
        transferKb: avg(list.map((r) => r.metrics?.transferKb)),
      },
      cwvPassCount: list.filter(
        (r) =>
          (r.metrics?.lcpMs ?? Infinity) <= 2500 &&
          (r.metrics?.cls ?? Infinity) <= 0.1 &&
          (r.metrics?.tbtMs ?? Infinity) <= 200,
      ).length,
    };
  }

  return {
    generatedAt: new Date().toISOString(),
    totalRecords: records.length,
    deviceStats,
    topFailingAudits: aggregateFailingAudits(records),
    records,
  };
}

export function renderMarkdown(summary) {
  const lines = [
    "# MoonLab IELTS — Lighthouse Audit Summary",
    "",
    `Generated: ${summary.generatedAt}`,
    "",
    "## 1. Overall Category & Core Web Vitals Averages",
    "",
    "| Device | Audited Routes | Perf | A11y | BP | SEO | Avg FCP | Avg LCP | Avg TBT | Avg CLS | Avg TTFB | Avg Transfer | CWV Pass |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
  ];

  for (const dev of ["desktop", "mobile"]) {
    const s = summary.deviceStats[dev];
    if (!s || s.count === 0) continue;
    lines.push(
      `| ${dev} | ${s.count} | ${s.avgScores.performance ?? "-"} | ${s.avgScores.accessibility ?? "-"} | ${s.avgScores.bestPractices ?? "-"} | ${s.avgScores.seo ?? "-"} | ${s.avgMetrics.fcpMs ?? "-"}ms | ${s.avgMetrics.lcpMs ?? "-"}ms | ${s.avgMetrics.tbtMs ?? "-"}ms | ${s.avgMetrics.cls ?? "-"} | ${s.avgMetrics.ttfbMs ?? "-"}ms | ${s.avgMetrics.transferKb ?? "-"}KB | ${s.cwvPassCount}/${s.count} |`,
    );
  }

  lines.push(
    "",
    "## 2. Per-Route Lighthouse Matrix",
    "",
    "| Role | Route Pattern | Device | Perf | A11y | BP | SEO | FCP | LCP | TBT | CLS | TTFB | KB | Status / Notes |",
    "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
  );

  for (const r of summary.records) {
    if (r.skipped) {
      lines.push(`| ${r.role} | \`${r.pattern}\` | ${r.device} | - | - | - | - | - | - | - | - | - | - | SKIPPED: ${r.skipReason} |`);
      continue;
    }
    const flags = [];
    if (r.authRedirected) flags.push("AUTH_REDIRECTED");
    if (r.runtimeError) flags.push(`ERR:${r.runtimeError.code}`);
    if (r.consoleErrorCount > 0) flags.push(`consoleErr:${r.consoleErrorCount}`);
    if (r.finalDisplayedUrl && r.url && !r.finalDisplayedUrl.startsWith(r.url.split("?")[0])) {
      flags.push(`-> ${new URL(r.finalDisplayedUrl).pathname}`);
    }
    const sc = r.scores || {};
    const m = r.metrics || {};
    lines.push(
      `| ${r.role} | \`${r.pattern}\` | ${r.device} | ${sc.performance ?? "-"} | ${sc.accessibility ?? "-"} | ${sc.bestPractices ?? "-"} | ${sc.seo ?? "-"} | ${m.fcpMs ?? "-"} | ${m.lcpMs ?? "-"} | ${m.tbtMs ?? "-"} | ${m.cls ?? "-"} | ${m.ttfbMs ?? "-"} | ${m.transferKb ?? "-"} | ${flags.join("; ") || "OK"} |`,
    );
  }

  lines.push(
    "",
    "## 3. Top Recurring Failing Audits",
    "",
    "| Audit ID | Categories | Occurrences | Total Savings (ms) | Total Savings (KB) | Title |",
    "|---|---|---:|---:|---:|---|",
  );

  for (const fa of summary.topFailingAudits.slice(0, 35)) {
    lines.push(
      `| \`${fa.id}\` | ${fa.categories.join(", ")} | ${fa.occurrences} | ${fa.totalSavingsMs} | ${fa.totalSavingsKb} | ${fa.title} |`,
    );
  }

  return lines.join("\n") + "\n";
}

// CLI mode: `node summarize.mjs <runDir>`
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const runDir = process.argv[2];
  if (!runDir) {
    console.error("Usage: node summarize.mjs <results-run-dir>");
    process.exit(2);
  }
  const rawDir = path.join(runDir, "raw");
  if (!fs.existsSync(rawDir)) {
    console.error(`Missing raw dir: ${rawDir}`);
    process.exit(1);
  }
  const catalog = resolveRoutes({ roleFilter: "all" });
  const catalogByKey = new Map(catalog.map((r) => [`${r.role}__${r.slug}`, r]));
  const files = fs.readdirSync(rawDir).filter((f) => f.endsWith(".json")).sort();
  const records = files.map((file) => {
    const lhr = JSON.parse(fs.readFileSync(path.join(rawDir, file), "utf8"));
    const parts = file.replace(/\.json$/, "").split("__");
    const role = parts[0];
    const slug = parts[1];
    const device = parts[2] || "desktop";
    const entry = catalogByKey.get(`${role}__${slug}`);
    const authRedirected =
      role !== "public" && Boolean(lhr.finalDisplayedUrl && new URL(lhr.finalDisplayedUrl).pathname.startsWith("/login"));
    return {
      ...extractRouteMetrics(lhr, {
        role,
        pattern: entry?.pattern || slug,
        path: entry?.path || lhr.requestedUrl,
        device,
        url: lhr.requestedUrl,
        authRedirected,
      }),
      rawFile: file,
    };
  });
  for (const entry of catalog.filter((r) => r.skipped)) {
    for (const device of ["desktop", "mobile"]) {
      records.push({
        role: entry.role,
        pattern: entry.pattern,
        path: null,
        device,
        skipped: true,
        skipReason: entry.skipReason,
      });
    }
  }
  const summary = buildSummary(records);
  fs.writeFileSync(path.join(runDir, "summary.json"), JSON.stringify(summary, null, 2));
  fs.writeFileSync(path.join(runDir, "summary.md"), renderMarkdown(summary));
  console.log(`Rebuilt summary for ${records.length} records in ${runDir}`);
}
