"""How the property panel groups settings (see docs/architecture/SETTINGS_UX_DESIGN.md).

Presentation only: which tab a setting lives in, whether it is basic or
advanced, which sheet type it applies to, and the sheet-style presets.
"""

TABS = ('ชีต', 'แยกตัวงาน', 'พื้นหลังและขอบ', 'ผลลัพธ์')

# key -> (tab, advanced, applies_to) ; applies_to: 'all', 'grid' or 'unframed'
LAYOUT = {
    'analysis_mode': ('ชีต', False, 'all'),
    'ai_mode': ('ชีต', False, 'all'),
    'unframed_pocket_cleanup': ('แยกตัวงาน', False, 'unframed'),
    'unframed_shadow_rim': ('แยกตัวงาน', False, 'unframed'),
    'frame_cut_method': ('แยกตัวงาน', False, 'grid'),
    'frame_clearance': ('แยกตัวงาน', False, 'grid'),
    'remove_frame_numbers': ('แยกตัวงาน', False, 'grid'),
    'crop_separate_sides': ('แยกตัวงาน', True, 'grid'),
    'crop_top': ('แยกตัวงาน', True, 'grid'),
    'crop_right': ('แยกตัวงาน', True, 'grid'),
    'crop_bottom': ('แยกตัวงาน', True, 'grid'),
    'crop_left': ('แยกตัวงาน', True, 'grid'),
    'inner_border_crop': ('แยกตัวงาน', True, 'grid'),
    'frame_hue_tolerance': ('แยกตัวงาน', True, 'grid'),
    'frame_cleanup_band': ('แยกตัวงาน', True, 'grid'),
    'remove_printed_frame': ('แยกตัวงาน', True, 'grid'),
    'background_mode': ('พื้นหลังและขอบ', False, 'all'),
    'bg_tolerance': ('พื้นหลังและขอบ', False, 'all'),
    'unframed_edge_unmix': ('พื้นหลังและขอบ', False, 'unframed'),
    'clean_edge_strength': ('พื้นหลังและขอบ', False, 'all'),
    'bg_softness': ('พื้นหลังและขอบ', True, 'all'),
    'clean_edge_radius': ('พื้นหลังและขอบ', True, 'all'),
    'alpha_haze_cleanup': ('พื้นหลังและขอบ', True, 'all'),
    'alpha_haze_threshold': ('พื้นหลังและขอบ', True, 'all'),
    'alpha_haze_guard': ('พื้นหลังและขอบ', True, 'all'),
    'fit_margin': ('ผลลัพธ์', False, 'all'),
}

# Sheet style presets: a label and the values they set (whole-sheet values).
STYLE_PRESETS = {
    'white_on_colour': ('ขอบขาวบนพื้นสี', {
        'analysis_mode': 'unframed', 'unframed_pocket_cleanup': True, 'unframed_shadow_rim': False,
        'unframed_edge_unmix': True, 'background_mode': 'auto'}),
    'white_with_shadow': ('ขอบขาวมีเงา', {
        'analysis_mode': 'unframed', 'unframed_pocket_cleanup': True, 'unframed_shadow_rim': True,
        'unframed_edge_unmix': True, 'background_mode': 'auto'}),
    'printed_frame': ('มีกรอบพิมพ์', {
        'analysis_mode': 'grid', 'frame_cut_method': 'inner_edge', 'background_mode': 'auto'}),
}
CUSTOM_STYLE = 'custom'


def matching_style(values):
    """Preset key whose values all match, else CUSTOM_STYLE."""
    for key, (_, preset) in STYLE_PRESETS.items():
        if all(values.get(name) == value for name, value in preset.items()):
            return key
    return CUSTOM_STYLE


def visible(key, analysis_mode, show_advanced):
    _, advanced, applies = LAYOUT[key]
    return (applies in ('all', analysis_mode)) and (show_advanced or not advanced)
