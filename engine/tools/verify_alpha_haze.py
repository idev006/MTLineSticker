"""Opt-in real-fixture evidence; explicit files only, new destination required."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.engine import EngineConfig,StickerEngine,sha256_file,read_color_image
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.single_sticker import preview_sticker
from line_sticker_pipeline.sheet_preflight import inspect_sheet
from line_sticker_pipeline.alpha_haze import haze_candidates
from line_sticker_pipeline.visualqa import VisualQaInspector
from line_sticker_pipeline.validator import StaticStickerValidator
from line_sticker_pipeline.config import StudioConfig


def proof(paths,destination):
    w,h=220,200; cols=5; rows=(len(paths)+cols-1)//cols
    result=Image.new('RGB',(cols*w,rows*h*2),'#eeeeee');d=ImageDraw.Draw(result)
    for bi,bg in enumerate(('#202020','#ff00ff')):
        for i,path in enumerate(paths):
            im=Image.open(path).convert('RGBA');im.thumbnail((210,180))
            tile=Image.new('RGBA',(210,180),bg);tile.alpha_composite(im,((210-im.width)//2,(180-im.height)//2))
            x=i%cols*w;y=(bi*rows+i//cols)*h
            result.paste(tile.convert('RGB'),(x,y+20));d.text((x+3,y+3),path.name,fill='black')
    result.save(destination)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',action='append',required=True)
    parser.add_argument('--expected',action='append',type=int,required=True)
    parser.add_argument('--destination',required=True)
    args=parser.parse_args()
    if len(args.source)!=len(args.expected):raise ValueError('Each source needs one expected count')
    root=PathManager.resolve(args.destination)
    for src in args.source:PathManager.job_paths(PathManager.resolve(src).parent,root)
    root.mkdir(parents=True,exist_ok=False)
    records=[]
    config=EngineConfig(background_mode='auto',frame_cut_method='inner_edge',alpha_haze_cleanup=True)
    StudioConfig(engine=config).save(root/'effective-preset.json')
    for si,(source,expected) in enumerate(zip(args.source,args.expected),1):
        source=PathManager.resolve(source);before_hash=sha256_file(source)
        target=root/f'sheet-{si:02d}';target.mkdir()
        project=BatchProject(defaults=config);project.add_files([source]);job=project.jobs[0];job.expected_count=expected
        image,preflight=inspect_sheet(project,job.id)
        if preflight['errors']:raise ValueError(preflight['errors'])
        baseline=StickerEngine(replace(config,alpha_haze_cleanup=False)).process_sheet(source,target/'before')
        after=StickerEngine(config).process_sheet(source,target/'after')
        assert after['frames_detected']==baseline['frames_detected']==expected
        comparisons=[]
        for item in after['stickers']:
            n=item['frame_order'];preview=preview_sticker(project,job.id,n)
            output=target/'after'/item['output_file'];cut=target/'after'/item['cut_output_file']
            assert np.array_equal(preview['rgba'],np.array(Image.open(output)))
            assert np.array_equal(preview['artwork'],np.array(Image.open(cut)))
            assert preview['haze_report']==item['haze_report']
            assert StaticStickerValidator().validate(output).passed
            box=Image.open(output).getchannel('A').getbbox()
            pad=[box[0],box[1],370-box[2],320-box[3]];assert min(pad)>=10
            x,y,w,h=item['crop_rect'];crop=image[y:y+h,x:x+w]
            mask,report=haze_candidates(crop)
            assert report['candidate_pixels']==item['haze_report']['removed_pixels']
            source_rgba=preview['aligned_source'];changed=preview['aligned_result']
            # Compare surviving source RGBA exactly; discarded hidden RGB outside trim is irrelevant.
            keep=(source_rgba[...,3]>config.alpha_haze_threshold)
            assert np.array_equal(changed[keep],source_rgba[keep])
            assert not changed[...,3][mask].any()
            # Store aligned before/after and removal mask for reproducible pixel review.
            details=target/'comparison';details.mkdir(exist_ok=True)
            Image.fromarray(source_rgba).save(details/f'{n:02d}-before.png')
            Image.fromarray(changed).save(details/f'{n:02d}-after.png')
            Image.fromarray(mask.astype(np.uint8)*255).save(details/f'{n:02d}-removed-mask.png')
            comparisons.append({'frame':n,'haze':item['haze_report'],'padding_LTRB':pad,
                                'preview_pair_exact':True,'above_threshold_rgba_exact':True})
        proof(sorted((target/'before').glob('*.png')),target/'before-proof.png')
        proof(sorted((target/'after').glob('*.png')),target/'after-proof.png')
        proof(sorted((target/'after'/'cut').glob('*.png')),target/'natural-proof.png')
        visual=VisualQaInspector().inspect_many(sorted((target/'after').glob('*.png')),target/'qa')
        after_hash=sha256_file(source);assert before_hash==after_hash
        project.save(target/'input.project.json')
        row={'source':str(source),'sha256_before':before_hash,'sha256_after':after_hash,
             'source_unchanged':True,'expected':expected,'detected':after['frames_detected'],
             'preflight':preflight,'frames':comparisons,'visual_qa':visual}
        records.append(row)
        (root/'verification.json').write_text(json.dumps({'status':'REVIEW_REQUIRED','records':records},ensure_ascii=False,indent=2),encoding='utf-8')
        print(f'Sheet {si}: {expected} pairs, removed {sum(r["haze"]["removed_pixels"] for r in comparisons)} px; source unchanged',flush=True)


if __name__=='__main__':main()
