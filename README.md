# Shift SDET II – Take Home Challenge (Python + Playwright)

This project automates:
1) Download Shift, verify installer file version, install Shift, and verify the installed version in **About Shift** matches the downloaded file version.
2) Launch Shift, navigate to https://www.rdbrck.com/, create a bookmark, and verify it is saved.

## Tech
- Python
- Playwright (web download automation)
- pywinauto (Windows UI automation for Shift app + installer)
- pytest + pytest-html (green test report)
- pefile (read Windows file version from installer)

> **Note**: This runs on **Windows 10/11** only because Shift is a desktop app and we automate the Windows UI.

---

## Setup

### 1) Create venv + install deps
```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
playwright install
