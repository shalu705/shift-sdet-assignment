import os
import subprocess
import time
from pathlib import Path

import psutil
import requests
from playwright.sync_api import sync_playwright

from src.config import Config
from src.logger import build_logger
from src.paths import ensure_dir

log = build_logger("shift_installer")

class ShiftInstaller:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.download_dir = ensure_dir(cfg.download_dir)

    def download_from_site(self) -> Path:
        """
        Attempts to download by clicking "Download Shift" on shift.com.
        This may succeed if the site offers a direct exe download.
        """
        log.info(f"Attempting download via UI from {self.cfg.shift_site_url}")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            page.goto(self.cfg.shift_site_url, wait_until="domcontentloaded", timeout=self.cfg.download_timeout_ms)

            # Try common CTA texts
            candidates = [
                "text=Download Shift",
                "text=Download",
                "text=Download free",
                "text=Download Now",
            ]

            download = None
            for sel in candidates:
                try:
                    with page.expect_download(timeout=15000) as d:
                        page.click(sel, timeout=5000)
                    download = d.value
                    break
                except Exception:
                    continue

            if not download:
                raise RuntimeError(
                    "Could not trigger a direct download from shift.com via UI. "
                    "Set SHIFT_INSTALLER_URL to a direct .exe link and rerun."
                )

            filename = download.suggested_filename or "Shift.exe"
            target = self.download_dir / filename
            download.save_as(str(target))
            log.info(f"Downloaded installer to {target}")
            browser.close()
            return target

    def download_from_url(self, url: str) -> Path:
        log.info(f"Downloading installer from direct URL: {url}")
        target = self.download_dir / "Shift.exe"
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(target, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk)
        log.info(f"Downloaded installer to {target}")
        return target

    def download(self) -> Path:
        if self.cfg.shift_installer_url:
            return self.download_from_url(self.cfg.shift_installer_url)
        return self.download_from_site()

    def run_installer(self, installer_path: Path) -> None:
        """
        Tries silent flags first; if they fail, falls back to UI-based install (pywinauto in ShiftApp).
        """
        log.info(f"Starting installer: {installer_path}")
        # Try a few common silent switches (may or may not work depending on installer tech)
        silent_args_list = [
            [str(installer_path), "/S"],
            [str(installer_path), "/silent"],
            [str(installer_path), "--silent"],
            [str(installer_path), "/VERYSILENT"],
        ]

        for args in silent_args_list:
            try:
                log.info(f"Trying silent install: {' '.join(args)}")
                proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    proc.wait(timeout=self.cfg.install_timeout_s)
                    if proc.returncode == 0:
                        log.info("Silent install succeeded.")
                        return
                except subprocess.TimeoutExpired:
                    # If it hangs, kill and try next strategy
                    log.warning("Silent install timed out; killing process.")
                    proc.kill()
            except Exception as e:
                log.info(f"Silent attempt failed: {e}")

        # If silent didn’t work, we leave installer running for UI automation to handle.
        log.info("Launching interactive installer for UI automation.")
        subprocess.Popen([str(installer_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @staticmethod
    def is_shift_running() -> bool:
        for p in psutil.process_iter(["name"]):
            if (p.info.get("name") or "").lower() == "shift.exe":
                return True
        return False

    @staticmethod
    def kill_shift() -> None:
        for p in psutil.process_iter(["name"]):
            if (p.info.get("name") or "").lower() == "shift.exe":
                try:
                    p.kill()
                except Exception:
                    pass
        time.sleep(1)
