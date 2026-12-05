import fs from "node:fs";
import path from "node:path";

const SENSITIVE_HEADER_RE = /^(authorization|cookie|set-cookie|apikey|x-api-key|x-supabase-auth)$/i;
const MAX_TEXT_BYTES = 262144; // 256 KB cap for binary/large assets inside HAR

export function sanitizeHeaders(headers = []) {
  return headers.map((h) =>
    SENSITIVE_HEADER_RE.test(h.name || "") ? { ...h, value: "[REDACTED]" } : h,
  );
}

export function sanitizeJsonText(text, isAuthUrl = false) {
  if (!text || typeof text !== "string") return text;
  if (isAuthUrl || text.includes('"password"') || text.includes('"access_token"')) {
    try {
      const obj = JSON.parse(text);
      const redactObj = (node) => {
        if (Array.isArray(node)) return node.map(redactObj);
        if (node && typeof node === "object") {
          const out = {};
          for (const [k, v] of Object.entries(node)) {
            if (/^(password|access_token|refresh_token|provider_token|apikey)$/i.test(k)) {
              out[k] = "[REDACTED]";
            } else {
              out[k] = redactObj(v);
            }
          }
          return out;
        }
        return node;
      };
      return JSON.stringify(redactObj(obj));
    } catch {
      return isAuthUrl ? "[REDACTED_AUTH_PAYLOAD]" : text;
    }
  }
  return text;
}

export function sanitizeEntry(entry) {
  const url = entry?.request?.url || "";
  const isAuth = /\/auth\/v1\/|\/api\/v1\/auth\/|\/login/i.test(url);
  const req = { ...entry.request };
  req.headers = sanitizeHeaders(req.headers);
  req.cookies = [];
  if (req.postData?.text) {
    req.postData = { ...req.postData, text: sanitizeJsonText(req.postData.text, isAuth) };
  }

  const res = { ...entry.response };
  res.headers = sanitizeHeaders(res.headers);
  res.cookies = [];
  if (res.content) {
    const c = { ...res.content };
    const mime = c.mimeType || "";
    const isMediaOrFont = /^(image|audio|video|font)\//i.test(mime) || /woff2?|ttf|mp3|wav|png|jpe?g|webp/i.test(url);
    if (isMediaOrFont && (c.text?.length || 0) > 8192) {
      delete c.text;
      delete c.encoding;
      c.comment = "Binary/media body omitted to keep HAR lean; metadata preserved";
    } else if (c.text && c.text.length > MAX_TEXT_BYTES) {
      c.text = c.text.slice(0, MAX_TEXT_BYTES) + "\n/* TRUNCATED >256KB */";
    } else if (c.text) {
      c.text = sanitizeJsonText(c.text, isAuth);
    }
    res.content = c;
  }

  return { ...entry, request: req, response: res };
}

export function mergeAndSanitizeHars(harPaths, outputPath) {
  const merged = {
    log: {
      version: "1.2",
      creator: { name: "moonlab-har-audit", version: "1.0.0" },
      pages: [],
      entries: [],
    },
  };

  for (const { role, filePath } of harPaths) {
    if (!fs.existsSync(filePath)) continue;
    const raw = JSON.parse(fs.readFileSync(filePath, "utf8"));
    const pages = (raw.log?.pages || []).map((p) => ({
      ...p,
      id: `${role}__${p.id}`,
      title: `[${role}] ${p.title || ""}`,
    }));
    const entries = (raw.log?.entries || []).map((e) => {
      const sanitized = sanitizeEntry(e);
      if (sanitized.pageref) sanitized.pageref = `${role}__${sanitized.pageref}`;
      return sanitized;
    });
    merged.log.pages.push(...pages);
    merged.log.entries.push(...entries);
  }

  merged.log.entries.sort((a, b) => new Date(a.startedDateTime) - new Date(b.startedDateTime));
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, JSON.stringify(merged, null, 2), "utf8");
  return { pages: merged.log.pages.length, entries: merged.log.entries.length };
}

export async function performSafeInteractions(page) {
  try {
    // Scroll down to trigger lazy sections/charts, then back up
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight * 0.5));
    await page.waitForTimeout(300);
    await page.evaluate(() => window.scrollTo(0, 0));

    // Click up to 2 safe tab buttons if present (avoid destructive buttons)
    const tabs = await page.locator('[role="tab"]').all();
    for (const tab of tabs.slice(1, 3)) {
      if (await tab.isVisible().catch(() => false)) {
        await tab.click({ timeout: 2000 }).catch(() => {});
        await page.waitForTimeout(350);
      }
    }
    await page.waitForLoadState("networkidle", { timeout: 4000 }).catch(() => {});
  } catch {
    // Non-fatal UI interaction failure
  }
}
