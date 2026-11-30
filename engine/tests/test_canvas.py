import json
import numpy as np
import pytest
from PIL import Image
from line_sticker_pipeline.canvas import CanvasConfig,prepare_canvas,prepare_canvas_with_layout,preview_canvas,export_canvases


def test_center_alpha_bounds_without_upscaling():
    source=np.zeros((40,60,4),np.uint8); source[3:13,20:40]=[200,50,40,255]
    result=prepare_canvas(source,CanvasConfig(101,81,0,upscale=False))
    ys,xs=np.where(result[...,3]>0)
    assert (xs.min(),xs.max(),ys.min(),ys.max())==(40,59,35,44)
    assert np.array_equal(result[35:45,40:60],source[3:13,20:40])
    assert source[3,20,3]==255


def test_contain_and_upscale():
    source=np.full((20,40,4),255,np.uint8)
    for upscale,expected in [(False,(40,20)),(True,(80,40))]:
        result=prepare_canvas(source,CanvasConfig(100,100,10,'transparent',upscale))
        y,x=np.where(result[...,3]>0)
        assert (x.max()-x.min()+1,y.max()-y.min()+1)==expected
    result=prepare_canvas(source,CanvasConfig(22,22,1,upscale=False))
    y,x=np.where(result[...,3]>0)
    assert (x.max()-x.min()+1,y.max()-y.min()+1)==(20,10)


@pytest.mark.parametrize('shape,expected_size,expected_padding',[
    ((100,200),(350,175),(10,72,10,73)),
    ((200,100),(150,300),(110,10,110,10)),
    ((100,100),(300,300),(35,10,35,10)),
])
def test_fit_to_safe_area_never_crosses_padding(shape,expected_size,expected_padding):
    source=np.full((*shape,4),255,np.uint8)
    _,layout=prepare_canvas_with_layout(source,CanvasConfig(370,320,10))
    p=layout['padding']
    assert (layout['artwork_width'],layout['artwork_height'])==expected_size
    assert (p['left'],p['top'],p['right'],p['bottom'])==expected_padding
    assert min(p.values())==10 and all(value>=10 for value in p.values())


def test_solid_background_source_over():
    source=np.array([[[255,0,0,128]]],np.uint8)
    out=prepare_canvas(source,CanvasConfig(3,3,0,'#0000FF',False))
    assert tuple(out[1,1])==(128,0,127,255)
    assert tuple(out[0,0])==(0,0,255,255)


def test_presets_and_invalid_values(tmp_path):
    config=CanvasConfig(640,480,12,'#FE12AB',True); path=tmp_path/'preset.json'
    config.save(path); assert CanvasConfig.load(path)==config
    for invalid in [CanvasConfig(width=0),CanvasConfig(height=4097),CanvasConfig(margin=160),CanvasConfig(background='blue')]:
        with pytest.raises(ValueError): invalid.validate()
    with pytest.raises(ValueError): prepare_canvas(np.zeros((20,20,4),np.uint8),CanvasConfig())


def test_export_preserves_latest_pixels_and_sources(tmp_path):
    paths=[]
    for name,color in [('edited',[255,0,50,255]),('other',[0,100,255,255])]:
        folder=tmp_path/name; folder.mkdir(); path=folder/'01.png'
        im=np.zeros((60,80,4),np.uint8); im[10:30,20:50]=color; Image.fromarray(im).save(path); paths.append(path)
    original=[p.read_bytes() for p in paths]
    config=CanvasConfig(640,480,0,'#FFFFFF')
    root=export_canvases(paths,tmp_path/'exports',config)
    assert [p.read_bytes() for p in paths]==original
    manifest=json.loads((root/'manifest.json').read_text())
    assert len(manifest['stickers'])==2
    assert min(manifest['stickers'][0]['layout']['padding'].values())==0
    assert not manifest['stickers'][0]['line_technical_pass']
    assert np.array_equal(np.array(Image.open(root/'01.png')),preview_canvas(paths[0],config))
    second=export_canvases(paths,tmp_path/'exports',config); assert root!=second


def test_canvas_dialog_preview_and_scope(tmp_path,monkeypatch):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication,QFileDialog
    from PySide6.QtTest import QTest
    from PySide6.QtCore import QSettings
    import line_sticker_pipeline.canvas_ui as canvas_ui
    monkeypatch.setattr(canvas_ui,'QSettings',lambda *args:QSettings(str(tmp_path/'test-settings.ini'),QSettings.IniFormat))
    from line_sticker_pipeline.canvas_ui import CanvasDialog
    app=QApplication.instance() or QApplication([])
    p=tmp_path/'edited.png'; Image.new('RGBA',(30,20),'red').save(p)
    dialog=CanvasDialog({'Current sticker':[str(p)],'Selected sheets':[str(p),str(p)]})
    dialog.display(CanvasConfig()); dialog.update_preview()
    assert dialog.canvas.picture.width()==370 and dialog.export_button.isEnabled()
    dialog.scope.setCurrentIndex(1); dialog.transparent.setChecked(False)
    dialog.width.setValue(500); dialog.update_preview()
    assert len(dialog.sources())==2 and dialog.config().background=='#FFFFFF'
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:str(tmp_path/'out'))
    dialog.export()
    assert not dialog.close_button.isEnabled()
    assert dialog.worker.wait(15000)
    app.processEvents()
    assert dialog.result_path and len(list(dialog.result_path.glob('*.png')))==2
    assert dialog.close_button.isEnabled()
    dialog.close()
