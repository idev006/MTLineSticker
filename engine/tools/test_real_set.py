"""Run one explicitly selected real input set with source-integrity evidence."""
import argparse
import json
from pathlib import Path
from PIL import Image
from line_sticker_pipeline.paths import PathManager
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.engine import EngineConfig,sha256_file
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.options import PipelineOptions
from line_sticker_pipeline.sheet_preflight import inspect_sheet
from line_sticker_pipeline.pipeline import ProductionPipeline
from line_sticker_pipeline.scanner import scan_folder


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source'); parser.add_argument('destination')
    parser.add_argument('--expected-per-sheet',type=int,default=0)
    parser.add_argument('--method',choices=['inner_edge','inner_connected','fixed_inset'],default='inner_edge')
    parser.add_argument('--inset',type=int,default=8)
    parser.add_argument('--alpha-haze-cleanup',action='store_true')
    parser.add_argument('--alpha-haze-threshold',type=int,default=48)
    parser.add_argument('--alpha-haze-guard',type=int,default=2)
    parser.add_argument('--no-recursive',action='store_true',help='Only process files directly inside the source folder')
    args=parser.parse_args()
    source=PathManager.resolve(args.source); destination=PathManager.resolve(args.destination)
    PathManager.job_paths(source,destination)
    if destination.exists(): raise ValueError('Destination already exists; use a new run folder to preserve prior results')
    config=EngineConfig(background_mode='auto',frame_cut_method=args.method,inner_border_crop=args.inset,
                        frame_clearance=1,fit_margin=10,remove_frame_numbers=False,
                        alpha_haze_cleanup=args.alpha_haze_cleanup,
                        alpha_haze_threshold=args.alpha_haze_threshold,alpha_haze_guard=args.alpha_haze_guard)
    options=PipelineOptions(workers=4,recursive=not args.no_recursive,package_when_valid_count=False)
    StudioConfig(config,options).validate()
    project=BatchProject(defaults=config,workers=4)
    project.add_files([row['path'] for row in scan_folder(source,recursive=options.recursive)])
    if not project.jobs: raise ValueError('No supported inputs')
    destination.mkdir(parents=True)
    rows=[]
    for job in project.jobs:
        job.expected_count=args.expected_per_sheet
        print('PREFLIGHT '+Path(job.source).name,flush=True)
        with Image.open(job.source) as im: size=im.size; mode=im.mode
        _,report=inspect_sheet(project,job.id)
        rows.append({'source':job.source,'relative_source':str(Path(job.source).relative_to(source)),
                     'sha256_before':job.source_hash,'size':size,'mode':mode,'preflight':report})
    (destination/'source_inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    StudioConfig(config,options).save(destination/'effective-preset.json')
    project.save(destination/'input.project.json')
    errors=[e for row in rows for e in row['preflight']['errors']]
    if errors: raise ValueError('Preflight blocked: '+'; '.join(errors))
    try:
        report=ProductionPipeline(config,options).run_folder(source,destination,
            progress=lambda stage,pct,message:print(f'{stage} {pct:.0f}% {message}',flush=True))
    finally:
        for row in rows:
            row['sha256_after']=sha256_file(Path(row['source']))
            row['unchanged']=row['sha256_before']==row['sha256_after']
        (destination/'source_inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('input_images','outputs','cut_outputs','technical_failures','workers_effective')},indent=2),flush=True)
    print('SOURCE_UNCHANGED='+str(all(r['unchanged'] for r in rows)),flush=True)


if __name__=='__main__': main()
