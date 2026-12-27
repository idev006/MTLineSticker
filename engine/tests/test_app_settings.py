"""Settings live in the program folder; values of earlier versions are copied once."""
import pytest

pytest.importorskip('PySide6')
from PySide6.QtCore import QByteArray

from line_sticker_pipeline import app_settings
from line_sticker_pipeline.paths import PathManager


def test_real_place_is_the_program_folder_and_git_ignores_it(monkeypatch, tmp_path):
    monkeypatch.undo(); monkeypatch.chdir(tmp_path)
    root = PathManager.application_root().resolve()
    assert app_settings.settings_file() == root / 'settings' / 'settings.ini'
    assert '/settings/' in (root / '.gitignore').read_text(encoding='utf-8').splitlines()


def test_old_values_are_copied_once_and_then_the_file_decides(monkeypatch, tmp_path):
    path = tmp_path / 'new' / 'settings.ini'; calls = []
    old = {'output_root': 'G:/งาน/ผลลัพธ์', 'geometry': QByteArray(b'\x00\x01\xff'), 'show_advanced_settings': 'true'}
    monkeypatch.setattr(app_settings, 'settings_file', lambda: path)
    monkeypatch.setattr(app_settings, 'old_values', lambda: calls.append(1) or old)
    first = app_settings.open_settings(); assert path.is_file()
    first.setValue('output_root', 'D:/ใหม่'); first.sync(); del first
    again = app_settings.open_settings()
    assert calls == [1] and again.value('output_root') == 'D:/ใหม่' and again.value('geometry') == old['geometry']


def test_windows_remember_the_output_folder(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QFileDialog
    from line_sticker_pipeline.batch_ui import BatchWindow
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: str(tmp_path))
    window = BatchWindow(); window.change_output_root(); window.close()
    offered = []
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *a, **k: offered.append(a[2]) or '')
    window = BatchWindow(); window.change_output_root(); window.close()
    assert offered == [str(tmp_path)]


def test_recovery_copies_of_an_earlier_version_are_still_offered(tmp_path):
    from line_sticker_pipeline.batch_project import BatchProject
    from line_sticker_pipeline.recovery import RecoveryStore
    earlier = RecoveryStore(tmp_path / 'appdata'); earlier.write(BatchProject()); earlier.lock.unlock()
    store = RecoveryStore(tmp_path / 'settings' / 'recovery', [tmp_path / 'appdata'])
    found = store.abandoned(); assert len(found) == 1 and found[0].project is not None
    found[0].delete(); assert store.abandoned() == []


def test_output_folder_inside_the_program_folder_follows_a_move(monkeypatch, tmp_path):
    before, after, outside = tmp_path / 'before', tmp_path / 'after', tmp_path / 'ผลลัพธ์'
    monkeypatch.setattr(PathManager, 'application_root', staticmethod(lambda: before))
    inside, other = PathManager.to_portable(before / 'output' / 'งาน'), PathManager.to_portable(outside)
    assert inside == 'output/งาน'
    monkeypatch.setattr(PathManager, 'application_root', staticmethod(lambda: after))
    assert PathManager.from_portable(inside) == str(after / 'output' / 'งาน')
    assert PathManager.from_portable(other) == str(outside)
    assert PathManager.to_portable('') == PathManager.from_portable('') == ''


def test_recovery_copy_survives_moving_the_program_folder(monkeypatch, tmp_path):
    from PIL import Image
    from line_sticker_pipeline.batch_project import BatchProject
    from line_sticker_pipeline.recovery import RecoveryStore
    before, after = tmp_path / 'before', tmp_path / 'deeper' / 'after'
    inside, outside = before / 'input' / 'a.png', tmp_path / 'pictures' / 'b.png'
    for path in (inside, outside):
        path.parent.mkdir(parents=True); Image.new('RGB', (9, 9)).save(path)
    monkeypatch.setattr(PathManager, 'application_root', staticmethod(lambda: before))
    project = BatchProject(); project.add_files([inside, outside])
    store = RecoveryStore(before / 'settings' / 'recovery')
    store.write(project, before / 'mine.json'); store.lock.unlock()
    after.parent.mkdir(); before.rename(after)
    monkeypatch.setattr(PathManager, 'application_root', staticmethod(lambda: after))
    work, = RecoveryStore(after / 'settings' / 'recovery').abandoned()
    assert [job.source for job in work.project.jobs] == [str(after / 'input' / 'a.png'), str(outside)]
    assert work.project_path == str(after / 'mine.json')
    work.keep()


def test_outside_paths_are_stored_complete(monkeypatch, tmp_path):
    monkeypatch.setattr(PathManager, 'application_root', staticmethod(lambda: tmp_path / 'program'))
    monkeypatch.chdir(tmp_path)
    assert PathManager.to_portable('งาน') == str(tmp_path / 'งาน')
