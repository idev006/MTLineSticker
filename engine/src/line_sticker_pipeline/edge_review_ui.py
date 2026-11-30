"""Display-only edge review controls for an existing InspectionView."""
import numpy as np
from PySide6.QtWidgets import QCheckBox,QPushButton,QLabel
from .edge_review import edge_masks,summarize_edges
from .guidance_ui import pixmap


def add_edge_review(view,rgba,toolbar,summary_layout=None):
    mask,_=edge_masks(rgba); report=summarize_edges(rgba)
    overlay=np.zeros((*mask.shape,4),dtype=np.uint8);overlay[mask]=(255,0,255,255)
    item=view.scene().addPixmap(pixmap(overlay));item.setZValue(6);item.setVisible(False)
    toggle=QCheckBox('Cyan edge candidates');toggle.setObjectName('edgeReviewToggle')
    toggle.toggled.connect(item.setVisible);toolbar.addWidget(toggle)
    focus=QPushButton('Focus cyan edges');focus.setObjectName('edgeReviewFocus')
    bounds=report['bounds_xyxy'];focus.setEnabled(bounds is not None)
    def locate():
        if bounds:
            toggle.setChecked(True);x,y,right,bottom=bounds
            view.set_zoom(min(8,max(1,min(view.viewport().width()/max(20,right-x+12),view.viewport().height()/max(20,bottom-y+12)))))
            view.centerOn((x+right)/2,(y+bottom)/2)
    focus.clicked.connect(locate);toolbar.addWidget(focus)
    label=QLabel(f"Cyan edge candidates: {report['candidate_pixels']} px (strong: {report['strong_pixels']}). May be artwork.")
    label.setWordWrap(True)
    label.setObjectName('edgeReviewSummary')
    explanation='Detects cyan pixels only, not all fringe. Zero candidates does not mean the image is clean. May be artwork; inspect other proof backgrounds.'
    toggle.setToolTip(explanation); focus.setToolTip(explanation)
    label.setText(label.text()+' '+explanation)
    label.setToolTip(str(bounds)+' — current image pixel bounds, right/bottom exclusive. Use Edit image for selective repair.')
    (summary_layout or toolbar).addWidget(label)
    return item,toggle,focus
