"""Size dialogs so they fit the screen they open on."""


def fit_to_screen(widget, width, height, margin=0.92):
    """Resize to (width, height), shrunk to the available screen area if needed.

    Large editor dialogs were taller than a 1366x768-class screen at 125 %
    scaling, putting their Save/Cancel row behind the taskbar.
    """
    from PySide6.QtGui import QGuiApplication
    screen = widget.screen() if hasattr(widget, 'screen') and widget.screen() else QGuiApplication.primaryScreen()
    if screen is None:
        widget.resize(width, height); return width, height
    area = screen.availableGeometry()
    w = min(width, int(area.width() * margin)); h = min(height, int(area.height() * margin))
    widget.resize(w, h)
    return w, h
