"""Collect successful test outputs with an explicit incomplete-set manifest."""
import argparse,json,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.engine import sha256_file
from line_sticker_pipeline.visualqa import VisualQaInspector
from line_sticker_pipeline.validator import StaticStickerValidator


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('result_root'); args=parser.parse_args()
    root=PathManager.resolve(args.result_root)
    project=BatchProject.load(root/'tested.project.json')
    inventory=json.loads((root/'source_inventory.json').read_text(encoding='utf-8'))
    prepared=root/'stickers-370x320'; cut=root/'stickers-cut'
    if prepared.exists() or cut.exists(): raise ValueError('Collected outputs already exist; refusing overwrite')
    prepared.mkdir(); cut.mkdir(); rows=[]
    for job in project.jobs:
        for frame,(output,cut_output) in enumerate(zip(job.outputs,job.cut_outputs),1):
            name=f'{len(rows)+1:02d}.png'
            shutil.copy2(output,prepared/name); shutil.copy2(cut_output,cut/name)
            rows.append({'file':name,'source_sheet':Path(job.source).name,'frame':frame,
                         'prepared_sha256':sha256_file(prepared/name),'cut_sha256':sha256_file(cut/name)})
    qa=VisualQaInspector().inspect_many(sorted(prepared.glob('*.png')),root)
    VisualQaInspector().write_contact_sheet(sorted(cut.glob('*.png')),root/'visual_qa_cut_sheet.png')
    overlays=root/'preflight-overlays'; overlays.mkdir(exist_ok=False)
    for i,row in enumerate(inventory,1):
        row['sha256_after']=sha256_file(Path(row['source'])); row['unchanged']=row['sha256_before']==row['sha256_after']
        with Image.open(row['source']) as source:
            im=Image.new('RGBA',source.size,(65,65,65,255)); im.alpha_composite(source.convert('RGBA'))
        draw=ImageDraw.Draw(im)
        for frame in row['preflight']['frames']:
            x,y,w,h=frame['frame']; draw.rectangle((x,y,x+w,y+h),outline=(255,150,0,255),width=3)
            if frame['crop']:
                x,y,w,h=frame['crop']; draw.rectangle((x,y,x+w,y+h),outline=(0,255,255,255),width=2)
            draw.text((x+8,y+8),str(frame['number']),fill='white',stroke_width=2,stroke_fill='black',font_size=24)
        im.convert('RGB').save(overlays/f'sheet-{i:02d}.png')
    (root/'source_inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
    failures=[{'source':j.source,'status':j.status,'error':j.error} for j in project.jobs if j.status!='COMPLETED']
    technical=[v for v in StaticStickerValidator().validate_many(sorted(prepared.glob('*.png'))) if not v.passed]
    summary={'status':'INCOMPLETE_REVIEW_REQUIRED' if failures else 'REVIEW_REQUIRED',
             'expected_stickers':sum(j.expected_count for j in project.jobs),
             'prepared_count':len(rows),'cut_count':len(rows),'technical_failures_in_exported_files':len(technical),
             'failed_sheets':failures,'all_sources_unchanged':all(r['unchanged'] for r in inventory),
             'automated_visual_status':qa['automated_status'],'flagged_files':qa['failed_stickers'],
             'human_approved':False,'mapping':rows}
    (root/'test_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='mapping'},ensure_ascii=False,indent=2))


if __name__=='__main__': main()
