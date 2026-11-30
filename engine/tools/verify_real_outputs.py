"""Audit an Auto inner-edge or fixed-inset real run against sources; new evidence directory only."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.engine import StickerEngine,sha256_file
from line_sticker_pipeline.alpha_haze import clean_alpha_haze
from line_sticker_pipeline.visualqa import VisualQaInspector


def main():
    if not __debug__: raise RuntimeError("Verification requires assertions; run Python without -O")
    parser=argparse.ArgumentParser();parser.add_argument('run');parser.add_argument('--evidence-dir',help='New directory for evidence; never overwrite a prior audit');args=parser.parse_args()
    root=PathManager.resolve(args.run);out=PathManager.resolve(args.evidence_dir) if args.evidence_dir else root/'verification'
    cfg=StudioConfig.load(root/'effective-preset.json').engine
    assert cfg.background_mode=='auto' and cfg.frame_cut_method in ('inner_edge','fixed_inset')
    assert not cfg.remove_frame_numbers and not cfg.background_guidance and not cfg.scoped_cleanup
    out.mkdir(parents=True,exist_ok=False)
    inventory=json.loads((root/'source_inventory.json').read_text(encoding='utf-8'));records=[]
    for si,inv in enumerate(inventory,1):
        source=PathManager.resolve(inv['source']);assert sha256_file(source)==inv['sha256_before']==inv['sha256_after']
        assert inv['preflight']['count']==inv['preflight']['expected']
        work=PathManager.sheet_work_dir(root/'.work'/'processed',source)
        report=json.loads((work/'sheet_report.json').read_text(encoding='utf-8'))
        assert report['frames_detected']==inv['preflight']['expected']
        src=Image.open(source).convert('RGBA');a=np.array(src)
        overlay=Image.new('RGBA',src.size,'#444444');overlay.alpha_composite(src);draw=ImageDraw.Draw(overlay)
        prepared_paths=[];cut_paths=[]
        for item in report['stickers']:
            name=f'{len(records)+1:02d}.png';pp=root/'stickers-370x320'/name;cp=root/'stickers-cut'/name
            assert sha256_file(pp)==item['sha256'] and sha256_file(cp)==item['cut_sha256']
            prepared=Image.open(pp).convert('RGBA');cut=Image.open(cp).convert('RGBA');assert prepared.size==(370,320)
            box=prepared.getchannel('A').getbbox();assert box
            pad=[box[0],box[1],370-box[2],320-box[3]];assert min(pad)>=cfg.fit_margin
            assert np.array_equal(np.array(prepared),StickerEngine(cfg).fit_to_canvas(np.array(cut),370,320,cfg.fit_margin))
            x,y,w,h=item['crop_rect']
            if cfg.frame_cut_method=='fixed_inset':
                fx,fy,fw,fh=item['frame_rect']
                top,right,bottom,left=(cfg.crop_top,cfg.crop_right,cfg.crop_bottom,cfg.crop_left) if cfg.crop_separate_sides else (cfg.inner_border_crop,)*4
                assert [x,y,w,h]==[fx+left,fy+top,fw-left-right,fh-top-bottom]
            crop=a[y:y+h,x:x+w].copy()
            cleaned,haze=clean_alpha_haze(crop,cfg.alpha_haze_threshold,cfg.alpha_haze_guard,enabled=cfg.alpha_haze_cleanup)
            assert np.array_equal(cleaned[:,:,:3],crop[:,:,:3])
            high=crop[:,:,3]>cfg.alpha_haze_threshold;assert np.array_equal(cleaned[high],crop[high])
            assert haze==item['haze_report']
            yy,xx=np.where(cleaned[:,:,3]>0);assert len(xx)
            preserved=cleaned[yy.min():yy.max()+1,xx.min():xx.max()+1]
            yy,xx=np.where(preserved[:,:,3]>2);ph,pw=preserved.shape[:2]
            trimmed=preserved[max(0,int(yy.min())-2):min(ph,int(yy.max())+3),max(0,int(xx.min())-2):min(pw,int(xx.max())+3)]
            assert np.array_equal(trimmed,np.array(cut))
            edge=np.concatenate((crop[0],crop[-1],crop[:,0],crop[:,-1]))
            records.append({'file':name,'sheet':si,'frame':item['frame_order'],'cut_size':list(cut.size),'padding_LTRB':pad,
                'source_trim_exact':True,'paired_fit_exact':True,'above_threshold_exact':True,'haze':haze,
                'crop_edge_alpha_max':int(edge[:,3].max()),'crop_edge_alpha_over_200':int((edge[:,3]>200).sum()),
                'prepared_sha256':sha256_file(pp),'cut_sha256':sha256_file(cp)})
            fx,fy,fw,fh=item['frame_rect'];draw.rectangle((fx,fy,fx+fw-1,fy+fh-1),outline='orange',width=2)
            draw.rectangle((x,y,x+w-1,y+h-1),outline='cyan',width=2);draw.text((x+10,y+10),name[:2],fill='white',stroke_width=2,stroke_fill='black',font_size=24)
            prepared_paths.append(pp);cut_paths.append(cp)
        overlay.convert('RGB').save(out/f'sheet-{si:02d}-overlay.png')
        VisualQaInspector().write_contact_sheet(prepared_paths,out/f'sheet-{si:02d}-prepared.png')
        VisualQaInspector().write_contact_sheet(cut_paths,out/f'sheet-{si:02d}-natural.png')
    expected=sum(r['preflight']['expected'] for r in inventory)
    assert len(records)==len(list((root/'stickers-370x320').glob('*.png')))==len(list((root/'stickers-cut').glob('*.png')))==expected
    result={'status':'TECHNICAL_VERIFIED_VISUAL_REVIEW_REQUIRED','expected':expected,'pairs':len(records),
            'sources_unchanged':True,'min_padding':min(min(r['padding_LTRB']) for r in records),
            'haze_removed_pixels':sum(r['haze']['removed_pixels'] for r in records),
            'haze_remaining_low_alpha_pixels':sum(r['haze']['remaining_low_alpha_pixels'] for r in records),
            'tight_crop_files':[r['file'] for r in records if r['crop_edge_alpha_over_200']], 'records':records}
    (out/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))


if __name__=='__main__':main()
