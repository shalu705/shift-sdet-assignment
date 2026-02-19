import re
from pathlib import Path

import pytest

from src.config import Config
from src.logger import build_logger
from src.installers.shift_installer import ShiftInstaller
from src.windows.file_version import get_file_version
from src.windows.shift_app import ShiftApp

log = build_logger("test_01")

@pytest.mark.order(1)
def test_download_install_and_verify_version():
    cfg = Config()
    installer = ShiftInstaller(cfg)

    # 1) Download installer
    installer_path: Path = installer.download()
    assert installer_path.exists(), "Installer download failed."

    # 2) Read downloaded file version
    downloaded_version = get_file_version(str(installer_path))
    log.info(f"Downloaded installer file version: {downloaded_version}")
    assert downloaded_version, "Could not read downloaded installer version."

    # 3) Install
    installer.kill_shift()
    installer.run_installer(installer_path)

    app = ShiftApp(cfg)
    app.complete_interactive_install_if_needed(timeout_s=120)

    # 4) Launch Shift and read About version
    app.launch()
    installed_version = app.open_about_and_get_version()
    log.info(f"Installed app version (About): {installed_version}")
    assert installed_version, "Could not read installed Shift version."

    # 5) Compare versions (normalize to digits+dot)
    def norm(v: str) -> str:
        m = re.search(r"\d+\.\d+(\.\d+){0,3}", v)
        return m.group(0) if m else v.strip()

    assert norm(installed_version) == norm(downloaded_version), (
        f"Version mismatch. Downloaded={downloaded_version} Installed={installed_version}"
    )
