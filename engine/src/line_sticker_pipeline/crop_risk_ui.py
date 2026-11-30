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
        return 'ความเสี่ยงที่ขอบครอป: ไม่ทราบ (ต้นฉบับไม่มีช่องความโปร่งใส) ให้ตรวจต้นฉบับเอง'
    return (f"ขอบครอป: พิกเซลทึบ {report['edge_pixels']} จุด "
            f"ต่อเนื่องออกไปนอกครอปทันที {report['continuing_pixels']} จุด "
            'สีบานเย็นแสดงพิกเซลต้นฉบับ ไม่ได้ยืนยันว่าตัวงานเสียหาย หมึกกรอบก็ทำให้ขึ้นได้ '
            'ถ้าไม่ขึ้น ก็ยังไม่แน่ว่าตัวงานไม่ถูกตัดหรือไม่มีส่วนโปร่งแสงหาย')
