import pytest

from src.config import Config
from src.logger import build_logger
from src.windows.shift_app import ShiftApp
from src.installers.shift_installer import ShiftInstaller

log = build_logger("test_02")

@pytest.mark.order(2)
def test_create_and_verify_bookmark():
    cfg = Config()
    installer = ShiftInstaller(cfg)

    # Ensure Shift is running (install test should have installed it)
    if not installer.is_shift_running():
        ShiftApp(cfg).launch()

    app = ShiftApp(cfg)
    app.navigate_to_url("https://www.rdbrck.com/")  # official redirects can happen
    app.add_bookmark()

    # Verify bookmark exists (best effort)
    app.open_bookmark_manager_and_assert("rdbrck")
    log.info("Bookmark verified successfully.")
