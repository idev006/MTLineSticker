"""Release stamp shown in the About dialog.

Update RELEASED (local time, YYYY-MM-DD HH:MM) each time a new build is
handed to users (docs/user/SHARE_WITH_OTHERS_TH.md). It lives here, not in
engine/pyproject.toml, so changing it does not make Start.bat reinstall.
"""
RELEASED = '2026-12-01 08:38'
