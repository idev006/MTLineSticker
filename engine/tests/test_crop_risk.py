import numpy as np
import pytest
from line_sticker_pipeline.crop_risk import crop_risk


def test_crop_crossing_counts_source_coordinates_and_read_only():
    image=np.zeros((20,30,4),np.uint8);image[5:15,5:25,3]=255;before=image.copy()
    report=crop_risk(image,(10,7,10,6))
    assert report['edge_pixels']==28 and report['continuing_pixels']==28
    assert [10,7,19,7] in report['segments']
    assert np.array_equal(image,before)
    safe=crop_risk(image,(2,2,26,16));assert safe['edge_pixels']==0


def test_no_alpha_source_boundary_and_low_alpha():
    assert crop_risk(np.zeros((10,10,3),np.uint8),(0,0,10,10))['status']=='indeterminate_no_alpha'
    image=np.full((10,10,4),255,np.uint8)
    report=crop_risk(image,(0,0,10,10));assert len(report['source_boundary_sides'])==4
    assert report['edge_pixels']==36 and report['continuing_pixels']==0
    image[:,:,3]=200;assert crop_risk(image,(1,1,8,8))['edge_pixels']==0
    with pytest.raises(ValueError):crop_risk(image,(-1,1,3,3))


def test_preflight_and_preview_report(tmp_path):
    from test_single_sticker import setup_project
    from line_sticker_pipeline.single_sticker import preview_sticker
    from line_sticker_pipeline.sheet_preflight import inspect_sheet
    project,jid=setup_project(tmp_path)
    image,report=inspect_sheet(project,jid);preview=preview_sticker(project,jid,1)
    assert report['frames'][0]['crop_risk']==preview['crop_risk']

def test_preview_risk_overlay_toggle_and_origin(tmp_path):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    app=QApplication.instance() or QApplication([])
    image=np.full((20,20,4),255,np.uint8)
    report=crop_risk(image,(5,5,10,10))
    preview={'source_frame':image[2:18,2:18].copy(),'source_origin':(2,2),'crop_bounds':(3,3,10,10),'crop_risk':report}
    d=ComparisonDialog(image,None,1,crop_preview=preview)
    assert 'พิกเซลทึบ 36 จุด' in d.risk_note.text()
    bounds=d.risk_overlay.path().boundingRect();assert bounds.left()>=3 and bounds.right()<=14
    d.risk_toggle.setChecked(False);assert not d.risk_overlay.isVisible()
    d.risk_toggle.setChecked(True);assert d.risk_overlay.isVisible()
    d.accept()
