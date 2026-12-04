"""Real browser E2E test using Playwright against live backend services + Next.js."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCREENSHOT_DIR = ROOT / "docs" / "verification" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def _wait_http(url: str, timeout: float = 25.0) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with opener.open(url, timeout=2) as r:
                if r.status < 500:
                    return
        except Exception:
            time.sleep(0.4)
    raise TimeoutError(f"Service did not become ready at {url}")


def main() -> None:
    env = os.environ.copy()
    env["NO_PROXY"] = "localhost,127.0.0.1"
    env["no_proxy"] = "localhost,127.0.0.1"
    uvicorn = str(ROOT / ".venv" / "bin" / "uvicorn")

    services = [
        ("auth-identity", 8011),
        ("user-profile", 8004),
        ("resume-document", 8001),
        ("agent-orchestration", 8003),
        ("interview-mgmt", 8005),
        ("analytics", 8008),
        ("company-job", 8009),
        ("notification", 8013),
        ("api-gateway", 8090),
    ]

    procs: list[subprocess.Popen] = []
    try:
        for svc, port in services:
            svc_dir = str(ROOT / "apps" / "services" / svc)
            svc_env = env.copy()
            svc_env["PYTHONPATH"] = f"{svc_dir}:{svc_dir}/src"
            p = subprocess.Popen(
                [uvicorn, "src.main:app", "--host", "127.0.0.1", "--port", str(port)],
                cwd=svc_dir,
                env=svc_env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            procs.append(p)

        web_p = subprocess.Popen(
            ["npm", "run", "start", "--", "-p", "3000"],
            cwd=str(ROOT / "apps" / "web"),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        procs.append(web_p)

        for _, port in services:
            _wait_http(f"http://127.0.0.1:{port}/healthz")
        _wait_http("http://127.0.0.1:3000")

        console_errors: list[str] = []
        failed_5xx: list[str] = []

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: failed_5xx.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            email = f"pw_{uuid.uuid4().hex[:8]}@example.com"
            page.goto("http://127.0.0.1:3000", wait_until="networkidle")
            page.get_by_role("button", name="Create Account").click()
            page.get_by_placeholder("Jane Doe").fill("Playwright Candidate")
            page.get_by_placeholder("candidate@example.com").fill(email)
            page.get_by_placeholder("Minimum 8 characters").fill("StrongPass123!")
            page.get_by_role("button", name="Register & Continue").click()

            try:
                page.wait_for_url("**/dashboard", timeout=10000)
            except Exception as exc:
                page.screenshot(path=str(SCREENSHOT_DIR / "debug_register_fail.png"))
                raise RuntimeError(f"{exc} | 4xx/5xx={failed_5xx} | console={console_errors}") from exc
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "01_dashboard.png"))

            # Upload resume
            resume_file = ROOT / "docs" / "verification" / "screenshots" / "sample_resume.txt"
            resume_file.write_text("Playwright Candidate\nSkills: Python, FastAPI, PostgreSQL, Docker\n")
            page.locator('input[type="file"]').set_input_files(str(resume_file))
            page.wait_for_selector("text=Parsed", timeout=10000)
            page.screenshot(path=str(SCREENSHOT_DIR / "02_resume_parsed.png"))

            # Start Live Interview
            page.get_by_role("button", name="Start AI Interview").click()
            page.wait_for_url("**/interview", timeout=10000)
            page.get_by_role("button", name="Begin Interview").click()
            page.wait_for_selector("text=AI Interviewer", timeout=15000)

            page.get_by_placeholder("Type your answer...").fill(
                "In our backend services we use PostgreSQL MVCC, Redis caching, and circuit breakers for high reliability."
            )
            page.get_by_role("button", name="Send").click()
            page.wait_for_timeout(1500)
            page.screenshot(path=str(SCREENSHOT_DIR / "03_interview_conversation.png"))

            # Pause, Resume, End
            page.get_by_role("button", name="Pause").click()
            page.wait_for_selector("text=paused", timeout=5000)
            page.get_by_role("button", name="Resume").click()
            page.wait_for_selector("text=in_progress", timeout=5000)
            page.get_by_role("button", name="End", exact=True).click()
            page.wait_for_selector("text=completed", timeout=5000)

            # Admin console
            page.get_by_role("link", name="Admin").click()
            page.wait_for_url("**/admin", timeout=10000)
            page.wait_for_selector("text=Registered Logical Agents", timeout=10000)
            page.screenshot(path=str(SCREENSHOT_DIR / "04_admin.png"))

            # Sign out
            page.get_by_role("button", name="Sign Out").click()
            page.wait_for_url("http://127.0.0.1:3000/", timeout=10000)

            assert not failed_5xx, f"Server 5xx errors: {failed_5xx}"
            assert not console_errors, f"Browser console errors: {console_errors}"
            print("BROWSER_E2E_PASSED")
            browser.close()
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=3)
            except Exception:
                p.kill()


if __name__ == "__main__":
    main()
