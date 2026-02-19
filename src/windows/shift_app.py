import os
import re
import time
from pathlib import Path

import psutil
from pywinauto import Application, Desktop
from pywinauto.keyboard import send_keys

from src.config import Config
from src.logger import build_logger
from src.paths import expand_env
from src.windows.win_wait import wait_until

log = build_logger("shift_app")

class ShiftApp:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def _find_shift_exe(self) -> str:
        # Search common places + process path if already running
        for p in psutil.process_iter(["name", "exe"]):
            if (p.info.get("name") or "").lower() == "shift.exe" and p.info.get("exe"):
                return p.info["exe"]

        candidates = [expand_env(p.replace("%USERNAME%", os.getenv("USERNAME", ""))) for p in self.cfg.shift_default_paths]
        for c in candidates:
            if os.path.exists(c):
                return c
        raise FileNotFoundError("Shift.exe not found after install. Check installation path or permissions.")

    def complete_interactive_install_if_needed(self, timeout_s: int = 120) -> None:
        """
        Looks for common installer window buttons and clicks through.
        This is best-effort because installer UI can vary.
        """
        log.info("Checking for installer window to complete interactive install (if present).")

        def _try_click_install():
            windows = Desktop(backend="uia").windows()
            for w in windows:
                title = (w.window_text() or "").lower()
                if "setup" in title and "shift" in title:
                    try:
                        dlg = w
                        dlg.set_focus()
                        # Common buttons
                        for btn_text in ["Accept & Install", "Install", "Next", "I Agree", "Accept"]:
                            try:
                                b = dlg.child_window(title=btn_text, control_type="Button")
                                if b.exists():
                                    b.click_input()
                                    log.info(f"Clicked '{btn_text}'")
                                    return True
                            except Exception:
                                continue
                    except Exception:
                        continue
            return False

        # keep trying for a bit
        end = time.time() + timeout_s
        while time.time() < end:
            if _try_click_install():
                time.sleep(2)
            time.sleep(1)

        log.info("Installer UI not detected or already completed.")

    def launch(self) -> Application:
        shift_exe = self._find_shift_exe()
        log.info(f"Launching Shift: {shift_exe}")
        app = Application(backend="uia").start(f'"{shift_exe}"')
        return app

    def _focus_shift_window(self):
        # Best effort: focus main Shift window
        def _found():
            for w in Desktop(backend="uia").windows():
                t = (w.window_text() or "").lower()
                if "shift" in t:
                    try:
                        w.set_focus()
                        return True
                    except Exception:
                        pass
            return False

        wait_until(_found, timeout_s=self.cfg.app_start_timeout_s)

    def navigate_to_url(self, url: str) -> None:
        self._focus_shift_window()
        log.info(f"Navigating to URL: {url}")
        # Ctrl+L then type URL then Enter
        send_keys("^l")
        time.sleep(0.2)
        send_keys(url, with_spaces=True)
        send_keys("{ENTER}")
        time.sleep(3)

    def add_bookmark(self, name_hint: str = "") -> None:
        self._focus_shift_window()
        log.info("Adding bookmark via Ctrl+D")
        send_keys("^d")
        time.sleep(0.5)
        # Some browsers show a name field; pressing Enter usually saves
        send_keys("{ENTER}")
        time.sleep(1)

    def open_bookmark_manager_and_assert(self, expected_substring: str) -> None:
        """
        Opens bookmark manager (best effort) and searches for expected substring in UI tree.
        """
        self._focus_shift_window()
        log.info("Opening Bookmark Manager (Ctrl+Shift+O) to verify bookmark.")
        send_keys("^+o")
        time.sleep(2)

        # Look for the expected text in UIA elements
        found = False
        for w in Desktop(backend="uia").windows():
            title = (w.window_text() or "").lower()
            if "bookmark" in title or "bookmarks" in title or "shift" in title:
                try:
                    texts = " ".join([c.window_text() for c in w.descendants() if c.window_text()])
                    if expected_substring.lower() in texts.lower():
                        found = True
                        break
                except Exception:
                    continue

        if not found:
            raise AssertionError(f"Bookmark verification failed: '{expected_substring}' not found in Bookmark Manager UI.")

    def open_about_and_get_version(self) -> str:
        """
        Goes to Quick Settings -> Advanced settings -> About Shift (as per instructions).
        UI varies by version, so this is best-effort:
        - Try opening quick settings with gear icon if detectable
        - Fallback to settings URL: shift://settings/help (common Chromium 'About' / help)
        """
        self._focus_shift_window()
        log.info("Attempting to open About Shift and read version.")

        # Fallback method: many Chromium browsers support chrome://settings/help
        # We'll try both.
        for settings_url in ["shift://settings/help", "chrome://settings/help"]:
            try:
                self.navigate_to_url(settings_url)
                time.sleep(2)

                # Scan UI for a version-like pattern
                version = self._scan_for_version_text()
                if version:
                    log.info(f"Detected version: {version}")
                    return version
            except Exception:
                continue

        # Attempt UI route (Quick Settings gear -> Advanced settings -> About Shift)
        self._try_quick_settings_route()

        version = self._scan_for_version_text()
        if not version:
            raise RuntimeError("Could not detect Shift version in About screen.")
        log.info(f"Detected version: {version}")
        return version

    def _scan_for_version_text(self) -> str | None:
        self._focus_shift_window()
        # Search for something that looks like x.y or x.y.z
        pattern = re.compile(r"\b\d+\.\d+(\.\d+){0,3}\b")
        for w in Desktop(backend="uia").windows():
            title = (w.window_text() or "").lower()
            if "shift" in title:
                try:
                    texts = [c.window_text() for c in w.descendants() if c.window_text()]
                    for t in texts:
                        m = pattern.search(t)
                        if m:
                            return m.group(0)
                except Exception:
                    continue
        return None

    def _try_quick_settings_route(self) -> None:
        log.info("Trying Quick Settings UI route (best effort).")
        # Try to click a gear button if it exists, else skip
        self._focus_shift_window()
        time.sleep(1)

        main = None
        for w in Desktop(backend="uia").windows():
            if "shift" in (w.window_text() or "").lower():
                main = w
                break
        if not main:
            return

        try:
            gear = main.child_window(title_re=".*Quick Settings.*|.*Settings.*", control_type="Button")
            if gear.exists():
                gear.click_input()
                time.sleep(1)
        except Exception:
            # If no gear, skip
            return

        # Look for "Advanced settings"
        try:
            adv = Desktop(backend="uia").window(title_re=".*Shift.*").child_window(title="Advanced settings", control_type="Text")
            if adv.exists():
                adv.click_input()
                time.sleep(2)
        except Exception:
            pass
