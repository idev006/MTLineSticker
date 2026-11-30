"""Lossless PNG writer and parallel-sheet defaults introduced for cutting speed."""
import hashlib
import os

import numpy as np
import pytest
from PIL import Image

from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.options import default_workers
from line_sticker_pipeline.png_io import PNG_COMPRESS_LEVEL, encode_png, save_png


def test_save_png_is_lossless_and_reports_written_bytes(tmp_path):
    rgba=np.random.default_rng(7).integers(0,256,(57,83,4),dtype=np.uint8)
    rgba[rgba[...,3]==0,:3]=0
    path=tmp_path/'01.png'
    size,digest=save_png(rgba,path,'RGBA')
    data=path.read_bytes()
    assert size==len(data)==path.stat().st_size
    assert digest==hashlib.sha256(data).hexdigest()
    with Image.open(path) as image:
        assert image.mode=='RGBA'
        assert tuple(round(v) for v in image.info['dpi'])==(72,72)
        assert np.array_equal(np.array(image),rgba)
    assert encode_png(rgba,'RGBA')==data
    assert PNG_COMPRESS_LEVEL==6


@pytest.mark.parametrize('cpus,expected',[(None,None),(0,1),(1,1),(2,1),(3,2),(5,4),(8,4),(64,4)])
def test_default_workers_leaves_one_cpu_and_caps_at_four(cpus,expected):
    if cpus is None:
        expected=max(1,min(4,(os.cpu_count() or 2)-1))
    assert default_workers(cpus)==expected


def test_new_project_uses_default_but_saved_workers_are_kept(tmp_path):
    assert BatchProject().workers==default_workers()
    project=BatchProject(); project.workers=2
    path=tmp_path/'project.json'; project.save(path)
    assert BatchProject.load(path).workers==2


def test_batch_window_shows_project_worker_default():
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.batch_ui import BatchWindow
    app=QApplication.instance() or QApplication([])
    window=BatchWindow()
    assert window.workers.value()==window.project.workers==default_workers()
    window.dirty=False; window.close(); app.processEvents()
