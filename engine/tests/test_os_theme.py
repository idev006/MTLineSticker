"""The program follows the Windows light/dark setting (Qt windows11 style)."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest

pytest.importorskip('PySide6')

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from line_sticker_pipeline.batch_ui import ProofCanvas

SOURCE = os.path.join(os.path.dirname(__file__), '..', 'src', 'line_sticker_pipeline')


def app():
    return QApplication.instance() or QApplication([])


def themed(canvas, window_colour):
    palette = QPalette(canvas.palette()); palette.setColor(QPalette.Window, QColor(window_colour))
    canvas.setPalette(palette)                            # what the windows11 style gives in that scheme
    return canvas


def test_source_panel_follows_the_colour_scheme():
    app()
    canvas = ProofCanvas(); canvas.background = ProofCanvas.THEME
    assert themed(canvas, '#1E1E1E').fill_color() == QColor('#2B2B2B')    # dark
    assert themed(canvas, '#F3F3F3').fill_color() == QColor('#E8E8E8')    # light


def test_chosen_proof_colours_do_not_follow_the_theme():
    app()
    canvas = themed(ProofCanvas(), '#1E1E1E'); canvas.background = '#FFFFFF'
    assert canvas.fill_color() == QColor('#FFFFFF')      # a checking background chosen by the user


def test_program_never_forces_a_style_or_scheme():
    for name in os.listdir(SOURCE):
        if name.endswith('.py'):
            text = open(os.path.join(SOURCE, name), encoding='utf-8').read()
            assert 'setColorScheme' not in text and 'setStyle(QStyleFactory' not in text, name
            assert "setStyle('" not in text and 'setPalette(' not in text, name
