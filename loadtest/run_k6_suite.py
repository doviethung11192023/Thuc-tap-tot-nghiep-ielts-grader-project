#!/usr/bin/env python3
"""Interactive Python CLI (1-4) to run Grafana k6 load tests & export HTML reports."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K6_ENTRY = ROOT / "loadtest" / "k6" / "full-feature" / "main.js"
RESULTS_DIR = ROOT / "loadtest" / "results"
ENV_FILE = ROOT / "loadtest" / ".env.k6"

SCENARIOS = {
    "1": ("base", "Base (Baseline / Normal Traffic)"),
    "2": ("stress", "Stress (Ramp up to Breakpoint)"),
    "3": ("spike", "Spike (Sudden Burst Traffic)"),
    "4": ("soak", "Soak (Sustained Endurance Load)"),
}

MODES = {"1": "weighted", "2": "full"}
PRESETS = {"1": "safe", "2": "standard"}


def find_k6_binary() -> str:
    found = shutil.which("k6")
    if found:
        return found
    candidates = [
        ROOT / "loadtest" / ".bin" / "k6.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "k6" / "k6.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "k6.exe",
        Path(r"C:\ProgramData\chocolatey\bin\k6.exe"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    raise FileNotFoundError(
        "k6 executable not found in PATH. Install via: winget install Grafana.k6"
    )


def load_env_file(env: dict[str, str]) -> None:
    fe_env = ROOT / "frontend" / ".env.local"
    for candidate in (ENV_FILE, fe_env):
        if not candidate.exists():
            continue
        for line in candidate.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            key = k.strip()
            val = v.strip().strip('"').strip("'")
            env.setdefault(key, val)
    if "NEXT_PUBLIC_SUPABASE_URL" in env:
        env.setdefault("SUPABASE_URL", env["NEXT_PUBLIC_SUPABASE_URL"])
    if "NEXT_PUBLIC_SUPABASE_ANON_KEY" in env:
        env.setdefault("SUPABASE_ANON_KEY", env["NEXT_PUBLIC_SUPABASE_ANON_KEY"])


def prompt_choice(title: str, mapping: dict[str, str], default: str) -> str:
    print(f"\n{title}")
    for k, label in mapping.items():
        print(f"  [{k}] {label}")
    raw = input(f"Select [{default}]: ").strip() or default
    if raw not in mapping:
        print(f"Invalid option '{raw}', using default [{default}].")
        return default
    return raw


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="MoonLab IELTS Grafana k6 Suite Runner (1-4)")
    p.add_argument("--choice", choices=["1", "2", "3", "4"], help="1=base, 2=stress, 3=spike, 4=soak")
    p.add_argument("--mode", choices=["weighted", "full"], default=None)
    p.add_argument("--preset", choices=["safe", "standard"], default=None)
    p.add_argument("--base-url", default=os.environ.get("BASE_URL", "https://moonlab.live"))
    p.add_argument("--api-url", default=os.environ.get("API_URL", ""))
    p.add_argument("--enable-writes", action="store_true")
    p.add_argument("--non-interactive", action="store_true")
    p.add_argument("--inspect-only", action="store_true", help="Run k6 inspect instead of executing load")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    k6_bin = find_k6_binary()

    if args.non_interactive:
        c = args.choice or "1"
        scenario = SCENARIOS[c][0]
        mode = args.mode or "weighted"
        preset = args.preset or "safe"
    else:
        print("=== MoonLab IELTS — Grafana k6 Full-Feature Suite ===")
        c = args.choice or prompt_choice(
            "Select Load Test Type (1-4):",
            {k: v[1] for k, v in SCENARIOS.items()},
            "1",
        )
        scenario = SCENARIOS[c][0]
        mode = args.mode or MODES[prompt_choice(
            "Select Execution Mode:",
            {"1": "weighted (72% Student / 13% Public / 8% Expert / 7% Admin)", "2": "full (All 4 role flows sequentially)"},
            "1",
        )]
        preset = args.preset or PRESETS[prompt_choice(
            "Select Load Scale:",
            {"1": "safe (Low-VU smoke verification)", "2": "standard (Full production/staging VUs)"},
            "1",
        )]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = f"{scenario}-{mode}-{preset}-{ts}"
    dash_html = RESULTS_DIR / f"{stem}-dashboard.html"
    sum_html = RESULTS_DIR / f"{stem}-summary.html"
    sum_json = RESULTS_DIR / f"{stem}-summary.json"

    env = os.environ.copy()
    load_env_file(env)
    env["BASE_URL"] = args.base_url
    if args.api_url:
        env["API_URL"] = args.api_url
    env["SCENARIO"] = scenario
    env["MODE"] = mode
    env["PRESET"] = preset
    env["ENABLE_WRITES"] = "true" if args.enable_writes else env.get("ENABLE_WRITES", "false")
    env["K6_WEB_DASHBOARD"] = "true"
    env["K6_WEB_DASHBOARD_EXPORT"] = str(dash_html)
    env["SUMMARY_HTML_PATH"] = str(sum_html)
    env["SUMMARY_JSON_PATH"] = str(sum_json)

    cmd = [k6_bin, "inspect" if args.inspect_only else "run", str(K6_ENTRY)]
    print(f"\nRunning: {' '.join(cmd)}")
    print(f"Scenario={scenario} | Mode={mode} | Preset={preset} | BaseURL={env['BASE_URL']}")
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env)

    if not args.inspect_only:
        print("\n=== Generated Reports ===")
        print(f"Grafana k6 Web Dashboard HTML: {dash_html}")
        print(f"k6-reporter Summary HTML:      {sum_html}")
        print(f"Raw Summary JSON:              {sum_json}")

    # k6 exits 99 when thresholds are crossed; report was still written
    if proc.returncode == 99:
        print("\n[WARN] k6 exited with code 99 (one or more thresholds breached). Reports saved.")
        return 0 if args.non_interactive else 99
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
