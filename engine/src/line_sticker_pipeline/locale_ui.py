"""Stable application number formatting, independent of platform appearance."""
from PySide6.QtCore import QLocale


def configure_locale():
    locale=QLocale.c()
    locale.setNumberOptions(QLocale.OmitGroupSeparator)
    QLocale.setDefault(locale)
