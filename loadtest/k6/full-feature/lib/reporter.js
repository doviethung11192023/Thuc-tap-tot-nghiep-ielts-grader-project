// Dual HTML + JSON + Console reporter for Grafana k6.
// Attempts benc-uk/k6-reporter template and falls back cleanly to an embedded Grafana-styled HTML report.
import { htmlReport } from 'https://raw.githubusercontent.com/benc-uk/k6-reporter/main/dist/bundle.js';
import { textSummary } from 'https://jslib.k6.io/k6-summary/0.0.4/index.js';

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function buildFallbackHtml(data, meta) {
  const metrics = data.metrics || {};
  const rows = Object.entries(metrics)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([name, m]) => {
      const v = m.values || {};
      const valStr =
        v['p(95)'] !== undefined
          ? `avg=${(v.avg || 0).toFixed(1)} med=${(v.med || 0).toFixed(1)} p(95)=${v['p(95)'].toFixed(1)} max=${(v.max || 0).toFixed(1)}`
          : v.rate !== undefined
            ? `rate=${(v.rate * 100).toFixed(2)}% (passes=${v.passes ?? 0}, fails=${v.fails ?? 0})`
            : `count=${v.count ?? v.value ?? 0}`;
      const failed = Object.values(m.thresholds || {}).some((t) => !t.ok);
      return `<tr class="${failed ? 'fail' : 'ok'}"><td><code>${esc(name)}</code></td><td>${esc(m.type || '')}</td><td>${esc(valStr)}</td><td>${failed ? 'FAIL' : 'PASS'}</td></tr>`;
    })
    .join('\n');

  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>
<title>k6 Report - ${esc(meta.title)}</title>
<style>
  body{font-family:system-ui,-apple-system,sans-serif;background:#0f172a;color:#e2e8f0;margin:24px;}
  h1{color:#f8fafc;margin-bottom:4px} .sub{color:#94a3b8;margin-bottom:20px}
  table{width:100%;border-collapse:collapse;background:#1e293b;border-radius:8px;overflow:hidden}
  th,td{padding:10px 12px;border-bottom:1px solid #334155;text-align:left;font-size:13px}
  th{background:#020617;color:#38bdf8} tr.fail td:last-child{color:#f87171;font-weight:700}
  tr.ok td:last-child{color:#4ade80;font-weight:700}
</style></head><body>
<h1>MoonLab IELTS — Grafana k6 Summary</h1>
<div class="sub">${esc(meta.title)} | Generated: ${new Date().toISOString()}</div>
<table><thead><tr><th>Metric</th><th>Type</th><th>Values</th><th>Threshold</th></tr></thead>
<tbody>${rows}</tbody></table></body></html>`;
}

export function createHandleSummary({ scenario, mode, preset }) {
  const title = `MoonLab IELTS [${scenario.toUpperCase()} | ${mode} | ${preset}]`;
  const htmlPath = __ENV.SUMMARY_HTML_PATH || `loadtest/results/${scenario}-${mode}-summary.html`;
  const jsonPath = __ENV.SUMMARY_JSON_PATH || `loadtest/results/${scenario}-${mode}-summary.json`;

  return function handleSummary(data) {
    const safeData = { ...data };
    if (safeData.setup_data?.sessions) {
      safeData.setup_data = {
        ...safeData.setup_data,
        sessions: Object.fromEntries(
          Object.entries(safeData.setup_data.sessions).map(([r, v]) => [
            r,
            v ? { userId: v.userId, token: '[REDACTED]' } : null,
          ]),
        ),
      };
    }

    let htmlContent = '';
    try {
      htmlContent = htmlReport(safeData, { title });
    } catch (err) {
      htmlContent = buildFallbackHtml(safeData, { title, error: String(err) });
    }

    const out = {
      stdout: textSummary(safeData, { indent: ' ', enableColors: true }),
      [htmlPath]: htmlContent,
      [jsonPath]: JSON.stringify(safeData, null, 2),
    };
    return out;
  };
}
