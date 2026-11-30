"""Repeatable synthetic UI evidence; writes only to a new output directory."""
import argparse
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont,QFontDatabase
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.workflow_ui import PreflightDialog,CleanupDialog
from line_sticker_pipeline.sticker_task_ui import ComparisonDialog
from line_sticker_pipeline.batch_ui import BatchWindow
from line_sticker_pipeline.single_sticker import preview_sticker
from line_sticker_pipeline.guidance_ui import pixmap


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('destination'); args=parser.parse_args()
    root=PathManager.resolve(args.destination); root.mkdir(parents=True,exist_ok=False)
    source=root/'synthetic-sheet.png'
    im=Image.new('RGBA',(820,420),(0,0,0,0)); draw=ImageDraw.Draw(im)
    for x in (10,420):
        draw.rectangle((x,10,x+390,400),outline=(0,180,80,255),width=5)
        draw.rounded_rectangle((x+75,70,x+320,340),radius=45,fill='white')
        draw.ellipse((x+105,100,x+285,290),fill=(240,175,95,255))
        draw.ellipse((x+148,163,x+165,180),fill='black'); draw.ellipse((x+225,163,x+242,180),fill='black')
        draw.arc((x+160,185,x+230,240),0,180,fill='black',width=4)
        draw.rectangle((x+35,30,x+50,60),fill=(0,180,80,255))
        draw.rectangle((x+140,300,x+250,318),fill=(0,180,80,255))
    im.save(source)
    project=BatchProject(); project.add_files([source]); job=project.jobs[0]; job.expected_count=2
    app=QApplication.instance() or QApplication([])
    if os.name=='nt':
        font=Path(os.environ['WINDIR'])/'Fonts'/'segoeui.ttf'
        QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Segoe UI',10))
    def capture(dialog,name):
        dialog.show(); app.processEvents(); app.processEvents(); dialog.grab().save(str(root/name))
    sheet=PreflightDialog(project,job.id); capture(sheet,'sheet-preflight.png'); sheet.close()
    cleanup=CleanupDialog(project,job.id,1); cleanup.sample((32,30))
    cleanup.add_polygon([[10,0],[60,0],[60,70],[10,70]])
    capture(cleanup,'scoped-cleanup.png')
    cleanup.preview.setChecked(True); capture(cleanup,'scoped-cleanup-transparent.png')
    cleanup.save_rules(); cleanup.close()
    before=preview_sticker(project,job.id,1)['rgba']; Image.fromarray(before).save(root/'before.png')
    project.update([job.id],{'scoped_cleanup':cleanup.result_rules},1)
    result=preview_sticker(project,job.id,1)
    after=result['rgba']; Image.fromarray(after).save(root/'after.png')
    comparison=ComparisonDialog(after,str(root/'before.png'),1)
    capture(comparison,'linked-comparison.png'); comparison.close()
    comparison=ComparisonDialog(result['rgba'],str(root/'before.png'),1,crop_preview=result)
    capture(comparison,'preview-with-source-action.png'); comparison.close()
    aligned=ComparisonDialog(result['aligned_result'],pixmap(result['aligned_source']),1,
                             compare_labels=('Original source crop','Processed crop'))
    aligned.colors.setCurrentText('White'); capture(aligned,'source-coordinate-comparison.png')
    aligned.colors.setCurrentText('Magenta'); capture(aligned,'source-coordinate-magenta.png'); aligned.close()
    workspace=BatchWindow(); workspace.project=project; workspace.refresh_tree()
    workspace.resize(1440,900); workspace.splitter.setSizes([260,780,400])
    workspace.tree.setCurrentItem(workspace.tree.topLevelItem(0)); workspace.frame.setValue(1)
    capture(workspace,'workspace.png'); workspace.dirty=False; workspace.close()
    project.save(root/'synthetic.project.json')
    print(root)


if __name__=='__main__': main()
