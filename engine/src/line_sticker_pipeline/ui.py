"""Desktop entry point: opens the batch workspace (batch_ui.BatchWindow).

Start.bat, run_desktop_windows.ps1 and the `mt-line-sticker-desktop` script
all start here. The former single-folder window was removed on 2026-11-30;
it had not been reachable since the batch workspace became the entry window.
"""
from __future__ import annotations

import sys

try:
    from PySide6.QtWidgets import QApplication
except ImportError as e:
    raise RuntimeError('PySide6 is required. Install with: pip install "line-sticker-pipeline[desktop]"') from e

APP_NAME = 'MT LINE Sticker Studio'
ORG_NAME = 'MTDEV'


def main():
    from .locale_ui import configure_locale
    configure_locale()
    from .batch_ui import BatchWindow
    app = QApplication(sys.argv); app.setApplicationName(APP_NAME); app.setOrganizationName(ORG_NAME)
    from .thai_ui import install_qt_thai
    install_qt_thai(app)
    from PySide6.QtCore import QTimer
    from .paths import PathManager
    smoke_test = '--smoke-test' in sys.argv
    if not smoke_test:
        from .problem_report import ErrorReporter
        reporter = ErrorReporter().install()
    win = BatchWindow(); win.show()
    if not smoke_test:
        reporter.window = win
        win.enable_recovery(PathManager.settings_dir() / 'recovery', [PathManager.config_dir() / 'recovery'])
        QTimer.singleShot(0, win.offer_recovery)
    else:
        for name in ('USER_MANUAL_TH', 'STICKER_PROMPTS_TH'):
            if not PathManager.user_document(name).is_file(): raise FileNotFoundError('Missing manual: ' + name)
        QTimer.singleShot(250, app.quit)
    result = app.exec()
    if smoke_test and result == 0: print('Desktop smoke test passed', flush=True)
    return result


if __name__ == '__main__': raise SystemExit(main())
