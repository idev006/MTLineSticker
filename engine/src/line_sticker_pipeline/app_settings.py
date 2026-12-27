"""Window settings in the program folder: settings/settings.ini.

Earlier versions used the Windows registry. Their values are copied once, when
the file does not exist yet; the registry itself is never changed.
"""
from pathlib import Path

from PySide6.QtCore import QSettings

from .paths import PathManager

OLD_PLACES = (('MTDEV', 'BatchWorkspace', ('output_root', 'show_advanced_settings', 'splitter', 'geometry')),
              ('MT', 'LineStickerStudio', ('canvas/config',)))


def settings_file() -> Path:
    return PathManager.settings_dir() / 'settings.ini'


def old_values() -> dict:
    found = {}
    for organisation, application, names in OLD_PLACES:
        old = QSettings(organisation, application)
        old.setFallbacksEnabled(False)
        found.update({name: old.value(name) for name in names if old.contains(name)})
    return found


def open_settings() -> QSettings:
    path = settings_file()
    first_time = not path.is_file()
    if first_time:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass                        # a read-only folder: defaults work, nothing is remembered
    settings = QSettings(str(path), QSettings.IniFormat)
    if first_time:
        for name, value in old_values().items():
            if name == 'output_root': value = PathManager.to_portable(value or '')
            settings.setValue(name, value)
        settings.sync()
    return settings
