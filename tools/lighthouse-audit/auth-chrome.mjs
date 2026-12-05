import { spawn } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright-core";

const DEFAULT_CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].filter(Boolean);

export function resolveChromePath() {
  for (const candidate of DEFAULT_CHROME_CANDIDATES) {
    if (fs.existsSync(candidate)) return candidate;
  }
  throw new Error(
    `Could not find Chrome binary. Set CHROME_PATH env var. Tried: ${DEFAULT_CHROME_CANDIDATES.join(", ")}`,
  );
}

async function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on("error", reject);
    srv.listen(0, "127.0.0.1", () => {
      const address = srv.address();
      srv.close((err) => (err ? reject(err) : resolve(address.port)));
    });
  });
}

async function waitForCdpReady(port, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (res.ok) return await res.json();
    } catch {
      // Chrome is still starting
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for Chrome DevTools Protocol on port ${port}`);
}

export async function launchRoleChrome({ role, baseUrl, credentials, userDataRoot }) {
  const chromePath = resolveChromePath();
  const port = await getFreePort();
  const profileDir = userDataRoot
    ? path.join(userDataRoot, `${role}-${Date.now()}`)
    : fs.mkdtempSync(path.join(os.tmpdir(), `lh-${role}-`));
  fs.mkdirSync(profileDir, { recursive: true });

  const chromeArgs = [
    "--headless=new",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-extensions",
    "--disable-sync",
    "--disable-gpu",
    "--window-size=1350,940",
    "about:blank",
  ];

  const proc = spawn(chromePath, chromeArgs, {
    stdio: "ignore",
    detached: false,
    windowsHide: true,
  });

  const cleanup = async () => {
    try {
      if (!proc.killed) proc.kill("SIGTERM");
    } catch {
      // Ignore already exited
    }
    await new Promise((r) => setTimeout(r, 400));
    try {
      fs.rmSync(profileDir, { recursive: true, force: true });
    } catch {
      // Windows file lock cleanup is best-effort
    }
  };

  try {
    await waitForCdpReady(port);
    if (role !== "public") {
      if (!credentials?.email || !credentials?.password) {
        throw new Error(`Missing credentials for role "${role}". Set LH_${role.toUpperCase()}_EMAIL and LH_${role.toUpperCase()}_PASSWORD.`);
      }
      await authenticateOverCdp({ port, baseUrl, credentials, role });
    }
    return { port, proc, profileDir, cleanup };
  } catch (err) {
    await cleanup();
    throw err;
  }
}

export async function authenticateOverCdp({ port, baseUrl, credentials, role }) {
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  try {
    const context = browser.contexts()[0] ?? (await browser.newContext());
    const page = context.pages()[0] ?? (await context.newPage());
    page.setDefaultTimeout(25000);

    await page.goto(`${baseUrl}/login`, { waitUntil: "networkidle" });
    await page.waitForSelector("#email", { state: "visible" });
    // Wait briefly for React hydration to attach form handlers
    await page.waitForTimeout(800);
    await page.click("#email");
    await page.fill("#email", credentials.email);
    await page.click("#password");
    await page.fill("#password", credentials.password);
    await page.click('button[type="submit"]');

    try {
      await page.waitForFunction(
        () => !window.location.pathname.startsWith("/login") && Boolean(localStorage.getItem("supabase_access_token")),
        null,
        { timeout: 30000 },
      );
    } catch (err) {
      const urlNow = page.url();
      const bodySnippet = await page.evaluate(() => document.body?.innerText?.slice(0, 400) || "");
      throw new Error(`Login timed out at ${urlNow}. Page text: ${bodySnippet}. Original: ${err.message}`);
    }

    // Let Supabase storage & initial route redirect settle before handing the port to Lighthouse
    await page.waitForTimeout(1500);
    const landedUrl = page.url();

    // Navigate active tab back to about:blank so Lighthouse starts from a clean navigation state
    await page.goto("about:blank");

    // Verify localStorage still holds auth tokens on the origin context
    return { landedUrl, role };
  } finally {
    // Disconnecting a connectOverCDP Browser closes only the CDP client, leaving Chrome running
    await browser.close();
  }
}

/**
 * Clears ONLY Chrome's HTTP disk/memory cache via CDP (`Network.clearBrowserCache`)
 * while preserving cookies, localStorage, and IndexedDB so authenticated sessions stay intact.
 */
export async function clearHttpCache(port) {
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  try {
    const context = browser.contexts()[0];
    if (!context) return;
    const page = context.pages()[0] ?? (await context.newPage());
    const client = await context.newCDPSession(page);
    await client.send("Network.enable");
    await client.send("Network.clearBrowserCache");
    await client.detach();
  } finally {
    await browser.close();
  }
}
