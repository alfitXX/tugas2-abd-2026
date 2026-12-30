"""Visit the public Streamlit app and verify its default dashboard KPI.

Used by the existing scheduled workflow and manual workflow_dispatch.
Public HF data should load without a token. Fail if the shell appears but
the expected default dashboard is not ready.
"""

import os
import sys
import time

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

URL = os.environ.get("STREAMLIT_URL", "").strip()
BATAS_DETIK = 180
JUDUL = "Dashboard Analitik Berita Online Indonesia"
METRIK_AWAL = "32.735"
TOMBOL_TIDUR = "Yes, get this app back up!"


def aplikasi_tampil(page) -> bool:
    """Require the project heading and actual initial KPI values, also in iframes."""
    for frame in page.frames:
        try:
            if frame.is_detached():
                continue
            heading = frame.get_by_role("heading", name=JUDUL, exact=True)
            metrics = frame.locator('[data-testid="stMetric"]')
            if (
                heading.count() > 0
                and heading.first.is_visible()
                and metrics.count() >= 4
                and metrics.first.get_by_text(METRIK_AWAL, exact=True).count() > 0
                and metrics.first.get_by_text(METRIK_AWAL, exact=True).first.is_visible()
                and frame.locator('[data-testid="stException"]').count() == 0
            ):
                return True
        except PlaywrightError:
            # An iframe can be replaced while the app wakes up.
            continue
    return False


def bangunkan_jika_tidur(page):
    for frame in page.frames:
        try:
            tombol = frame.get_by_role("button", name=TOMBOL_TIDUR, exact=True)
            if tombol.count() > 0 and tombol.first.is_visible():
                tombol.first.click(timeout=5_000)
                print("Aplikasi sedang tidur. Permintaan untuk membangunkan dikirim.")
                return True
        except PlaywrightError:
            continue
    return False


def main() -> int:
    if not URL:
        print("Variabel STREAMLIT_URL belum diisi. Workflow dilewati.")
        return 0
    if not URL.startswith("https://") or not URL.rstrip("/").endswith(".streamlit.app"):
        print("STREAMLIT_URL harus berupa URL HTTPS publik *.streamlit.app tanpa path.")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            print(f"Membuka {URL}")
            page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
            mulai = time.monotonic()
            while time.monotonic() - mulai < BATAS_DETIK:
                bangunkan_jika_tidur(page)
                if aplikasi_tampil(page):
                    print(f"Dashboard dan KPI {METRIK_AWAL} artikel tampil setelah "
                          f"{time.monotonic() - mulai:.0f} detik.")
                    page.wait_for_timeout(10_000)
                    return 0
                if page.get_by_text("do not have access to this app or it does not exist").count() > 0:
                    print("URL salah, aplikasi dihapus, atau aplikasi privat.")
                    break
                page.wait_for_timeout(5_000)
            print("Dashboard/KPI belum tampil. Periksa log Streamlit Cloud dan akses Hugging Face.")
            return 1
        except PlaywrightError as exc:
            print(f"Kunjungan dashboard gagal: {type(exc).__name__}")
            return 1
        finally:
            # Capture the failed page for the workflow artifact, if possible.
            if not aplikasi_tampil(page):
                try:
                    page.screenshot(path="gagal_bangun.png", full_page=True)
                except PlaywrightError:
                    pass
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
