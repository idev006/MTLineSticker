"""Shared presentation-only backgrounds for inspecting transparent artwork.

Keys are the Thai names shown in the UI; values are what the canvases draw
(a colour, or the internal 'Checkerboard' pattern).
"""
PROOF_COLORS = {
    'เขียวสด': '#00FF00',
    'เทา': '#808080',
    'ขาว': '#FFFFFF',
    'ดำ': '#000000',
    'บานเย็น': '#FF00FF',
    'ลายตาราง': 'Checkerboard',
}
DEFAULT_PROOF_COLOR = PROOF_COLORS['เขียวสด']
