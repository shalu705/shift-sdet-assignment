import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    shift_site_url: str = os.getenv("SHIFT_SITE_URL", "https://shift.com/")
    shift_installer_url: str | None = os.getenv("SHIFT_INSTALLER_URL")  # optional fallback
    download_dir: str = os.getenv("DOWNLOAD_DIR", "downloads")

    # App paths (default install locations can vary)
    # We search for Shift.exe after install; this is only a fallback.
    shift_default_paths: tuple[str, ...] = (
        r"C:\Users\%USERNAME%\AppData\Local\Programs\Shift\Shift.exe",
        r"C:\Program Files\Shift\Shift.exe",
        r"C:\Program Files (x86)\Shift\Shift.exe",
    )

    # Timeouts
    download_timeout_ms: int = int(os.getenv("DOWNLOAD_TIMEOUT_MS", "180000"))
    install_timeout_s: int = int(os.getenv("INSTALL_TIMEOUT_S", "180"))
    app_start_timeout_s: int = int(os.getenv("APP_START_TIMEOUT_S", "60"))
