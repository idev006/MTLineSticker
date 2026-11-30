"""Display-only adapters for source-coordinate crop risk reports."""
from PySide6.QtGui import QPainterPath, QPen, QColor


def add_risk_overlay(view, report, origin=(0, 0)):
    path = QPainterPath()
    for x1,y1,x2,y2 in (report or {}).get('segments', []):
        path.moveTo(x1-origin[0]+.5,y1-origin[1]+.5)
        path.lineTo(x2-origin[0]+.5+(x1==x2),y2-origin[1]+.5+(y1==y2))
    pen = QPen(QColor('#FF00FF'), 3); pen.setCosmetic(True)
    item = view.scene().addPath(path, pen); item.setZValue(5)
    return item


def risk_summary(report):
    if report['status']=='indeterminate_no_alpha':
        return 'Crop risk: unknown (source has no alpha channel). Inspect source manually.'
    return (f"Crop edge: {report['edge_pixels']} opaque pixels; "
            f"{report['continuing_pixels']} continue immediately outside the crop. "
            'Magenta marks source pixels, not proven damage. Frame ink can trigger this. '
            'No signal does not rule out clipped or translucent artwork.')
