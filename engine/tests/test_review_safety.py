"""Group-1 review fixes: no silent loss of results, no silent bad cuts."""
import cv2
import numpy as np
import pytest

from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.unframed_detection import detect_unframed_regions
from line_sticker_pipeline.paths import PathManager


def sticker_sheet(bg, touch=False):
    image = np.zeros((576, 1024, 3), np.uint8); image[:] = bg[::-1]
    cw, ch = 256, 288
    for r in range(2):
        for c in range(4):
            cx, cy = c * cw + cw // 2, r * ch + ch // 2
            rx, ry = int(cw * (.55 if touch else .36)), int(ch * .36)
            cv2.ellipse(image, (cx, cy), (rx + 8, ry + 8), 0, 0, 360, (255, 255, 255), -1)
            cv2.ellipse(image, (cx, cy), (rx, ry), 0, 0, 360, (60, 170, 250), -1)
    return image


@pytest.mark.parametrize('bg', [(255, 255, 255), (230, 230, 230), (250, 205, 225)])
def test_white_or_pale_sheet_is_blocked_not_cut(bg):
    rects, _, report = detect_unframed_regions(sticker_sheet(np.array(bg)), 8)
    assert rects == [] and report['status'] == 'light_background' and 'white' in report['reason']


@pytest.mark.parametrize('bg', [(229, 0, 136), (0, 200, 0), (173, 173, 178)])
def test_coloured_and_mid_grey_sheets_still_cut(bg):
    rects, _, report = detect_unframed_regions(sticker_sheet(np.array(bg)), 8)
    assert report['status'] == 'ok' and len(rects) == 8


def test_touching_stickers_stop_when_eight_are_expected():
    rects, _, report = detect_unframed_regions(sticker_sheet(np.array((0, 200, 0)), touch=True), 8)
    assert report['status'] == 'review_required' and len(rects) != 8


def finished(tmp_path):
    path = tmp_path / 'a.png'; cv2.imwrite(str(path), sticker_sheet(np.array((0, 200, 0))))
    project = BatchProject(); project.add_files([path])
    project.update([project.jobs[0].id], {'analysis_mode': 'unframed'}); job = project.jobs[0]
    job.outputs = [str(tmp_path / 'out.png')]; job.status = 'COMPLETED'
    return project, job


def test_settings_that_do_not_change_the_result_keep_it(tmp_path):
    project, job = finished(tmp_path)
    project.set_defaults({'analysis_mode': 'grid'})          # the sheet's own value wins
    project.update([job.id], {'analysis_mode': 'unframed'})  # same value again (update replaces job objects)
    job = project.jobs[0]; assert job.status == 'COMPLETED'
    project.set_defaults({'fit_margin': project.defaults.fit_margin + 2})
    assert job.status == 'STALE'


def test_wheel_over_closed_list_does_not_change_the_sheet_style(tmp_path):
    pytest.importorskip('PySide6')
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import BatchWindow
    app = QApplication.instance() or QApplication([])
    window = BatchWindow(); project, job = finished(tmp_path); window.show_project(project, None)
    combo = window.default_form.style; before = combo.currentIndex()
    app.sendEvent(combo, QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, -120), Qt.NoButton,
                                     Qt.NoModifier, Qt.NoScrollPhase, False))
    app.processEvents()
    assert combo.currentIndex() == before and job.status == 'COMPLETED'
    window.dirty = False; window.close()


def test_new_sheets_get_the_expected_count(tmp_path):
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import BatchWindow
    QApplication.instance() or QApplication([])
    path = tmp_path / 'a.png'; cv2.imwrite(str(path), sticker_sheet(np.array((0, 200, 0))))
    window = BatchWindow(); assert window.expected_default.value() == 8
    window.expected_default.setValue(6); window.import_paths([path])
    assert window.project.jobs[0].expected_count == 6
    window.dirty = False; window.close()
    assert BatchWindow().expected_default.value() == 6


def test_export_folders_sort_by_time(tmp_path):
    first = PathManager.dated_folder(tmp_path, 'reviewed'); first.mkdir()
    second = PathManager.dated_folder(tmp_path, 'reviewed')
    assert first.name.startswith('reviewed-20') and second.name == first.name + '-2'
