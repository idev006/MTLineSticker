import numpy as np
from PIL import Image
from line_sticker_pipeline.edge_review import edge_masks,summarize_edges


def scalar(a):
    h,w,_=a.shape;m=np.zeros((h,w),bool)
    for y in range(h):
        for x in range(w):
            r,g,b,alpha=map(int,a[y,x])
            m[y,x]=(alpha>24 and (g-r)>18 and (b-r)>8 and g>150 and b>140 and r<230
                    and np.any(a[max(0,y-2):min(h,y+3),max(0,x-2):min(w,x+3),3]<=8))
    return m,m&(a[:,:,3]>96)


def test_masks_match_reference_and_do_not_mutate():
    rng=np.random.default_rng(912)
    for shape in [(1,1,4),(1,9,4),(9,1,4),(40,51,4)]:
        a=rng.integers(0,256,shape,dtype=np.uint8);before=a.copy()
        expected=scalar(a);actual=edge_masks(a)
        assert all(np.array_equal(x,y) for x,y in zip(expected,actual))
        assert np.array_equal(a,before)
    a=np.zeros((6,7,4),np.uint8);a[0,0]=[0,200,180,96];a[5,6]=[0,200,180,97]
    report=summarize_edges(a)
    assert report['candidate_pixels']==2 and report['strong_pixels']==1
    assert report['bounds_xyxy']==[0,0,7,6]
    a[:]=[0,200,180,255]
    assert summarize_edges(a)['bounds_xyxy'] is None


def test_preview_overlay_toggle_focus_and_blink():
    from PySide6.QtWidgets import QApplication
    from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
    from line_sticker_pipeline.guidance_ui import pixmap
    app=QApplication.instance() or QApplication([])
    a=np.zeros((320,370,4),np.uint8);a[80:90,30:40]=[0,200,180,255];before=a.copy()
    dialog=ComparisonDialog(a,pixmap(a),1);dialog.show();app.processEvents()
    image_before=dialog.comparable[-1].image_item.pixmap().toImage()
    assert not dialog.edge_overlay.isVisible()
    dialog.edge_focus.click();assert dialog.edge_overlay.isVisible()
    dialog.blink.setChecked(True);assert not dialog.edge_overlay.isVisible() and not dialog.edge_toggle.isEnabled()
    dialog.blink.setChecked(False);assert dialog.edge_overlay.isVisible()
    assert dialog.comparable[-1].image_item.pixmap().toImage()==image_before
    assert np.array_equal(a,before)
    dialog.close()
