"""Capture genuine local app screenshots for the DBMS project report.

Run against a locally configured demo database only. Passwords are requested
with getpass and are never written to disk or printed.
"""
from getpass import getpass
import os
from pathlib import Path
import sys
from urllib.parse import urljoin

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright
except ImportError as exc:
    raise SystemExit(
        "Install the optional screenshot dependency first: "
        "pip install -r requirements-evidence.txt && playwright install chromium"
    ) from exc


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots"
BASE_URL = os.getenv("GYM_BASE_URL", "http://127.0.0.1:5000").rstrip("/")


def capture(page, route, filename, *, wait_for_charts=False):
    url = urljoin(BASE_URL + "/", route.lstrip("/"))
    response = page.goto(url, wait_until="domcontentloaded", timeout=20_000)
    if response is None or response.status >= 400:
        raise RuntimeError(f"Could not load {route} (HTTP {response.status if response else 'no response'}).")
    if wait_for_charts:
        try:
            page.wait_for_function(
                """() => {
                  const canvases = Array.from(document.querySelectorAll('canvas'));
                  return canvases.length >= 4 && canvases.every((canvas) => {
                    const chart = window.Chart?.getChart(canvas);
                    return chart && chart.data.datasets.some((dataset) => dataset.data.length > 0);
                  });
                }""",
                timeout=12_000,
            )
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                "Analytics charts did not receive database data. Check MySQL, CDN access, and /api/analytics before capturing."
            ) from exc
    else:
        page.wait_for_timeout(250)
    page.screenshot(path=str(OUT / filename), full_page=True, animations="disabled")
    print(f"Captured {filename}")


def sign_in(page, identity, password, expected_route):
    page.goto(urljoin(BASE_URL + "/", "login"), wait_until="domcontentloaded", timeout=20_000)
    page.locator('input[name="username"]').fill(identity)
    page.locator('input[name="password"]').fill(password)
    page.locator('button[type="submit"]').click()
    page.wait_for_url(f"**{expected_route}", timeout=15_000)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    admin_user = os.getenv("GYM_DEMO_ADMIN_USER", "admin")
    admin_password = getpass(f"Local demo admin password for {admin_user}: ")
    if not admin_password:
        raise SystemExit("An admin password is required to capture protected pages.")

    member_identity = os.getenv("GYM_DEMO_MEMBER_ID", "").strip()
    member_password = ""
    if member_identity:
        member_password = getpass("Local demo member password (press Enter to skip member portal): ")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        capture(page, "/login", "01-admin-login.png")
        capture(page, "/member/register", "02-member-registration.png")
        sign_in(page, admin_user, admin_password, "/dashboard")
        for route, filename, charts in [
            ("/dashboard", "03-dashboard.png", False),
            ("/members", "04-members.png", False),
            ("/plans", "05-plans.png", False),
            ("/memberships", "06-memberships.png", False),
            ("/payments", "07-payments.png", False),
            ("/attendance", "08-attendance.png", False),
            ("/trainers", "09-trainers.png", False),
            ("/analytics", "10-analytics.png", True),
            ("/reports", "11-reports.png", False),
        ]:
            capture(page, route, filename, wait_for_charts=charts)

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        capture(mobile, "/login", "mobile-01-login.png")
        sign_in(mobile, admin_user, admin_password, "/dashboard")
        capture(mobile, "/dashboard", "mobile-02-dashboard.png")
        capture(mobile, "/analytics", "mobile-03-analytics.png", wait_for_charts=True)
        mobile.close()

        if member_identity and member_password:
            page.context.clear_cookies()
            sign_in(page, member_identity, member_password, "/my-account")
            capture(page, "/my-account", "12-member-portal.png")
        browser.close()

    print(f"Screenshots saved in: {OUT}")
    print("Review each image and redact real member personal information before sharing.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Screenshot capture stopped: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
