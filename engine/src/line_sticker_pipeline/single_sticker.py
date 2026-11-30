"""Render one frame without processing siblings or mutating project state."""
from pathlib import Path
import json
import cv2
from PIL import Image
from .engine import StickerEngine, read_color_image, sha256_file, inset_rect
from .batch_project import identity
from .paths import PathManager
from .validator import StaticStickerValidator
from .parallel import ProcessingCancelled


def preview_sticker(project,job_id,frame,should_cancel=None):
    project.validate()
    job=project.job(job_id)
    if type(frame) is not int or frame<1: raise ValueError('Select a sticker number, not Whole sheet')
    if should_cancel and should_cancel(): raise ProcessingCancelled('Cancelled')
    if sha256_file(Path(job.source))!=job.source_hash: raise ValueError('Source changed; reimport the sheet')
    image=read_color_image(job.source)
    if image is None: raise ValueError('Cannot decode source')
    config=project.effective(job,frame)
    engine=StickerEngine(config)
    engine.capture_comparison=True
    if config.analysis_mode=='unframed':
        from .unframed_detection import detect_unframed_regions
        from .engine import unframed_options
        sheet_config=project.effective(job)
        rects,masks,analysis=detect_unframed_regions(image,job.expected_count,
            **unframed_options(sheet_config,job.source_hash,[project.effective(job,int(k)) for k in job.frames]))
        if analysis.get('status')!='ok':
            raise ValueError('Unframed analysis requires review: '+str(analysis))
    else:
        rects=StickerEngine(project.effective(job)).detect_frames(image); masks=None
    if frame>len(rects): raise ValueError('Sticker number not present in sheet')
    from .crop_risk import crop_risk
    x,y,w,h=engine.crop_rect(image,rects[frame-1])
    fx,fy,fw,fh=rects[frame-1]
    crop=image[y:y+h,x:x+w].copy()
    raw_crop=crop.copy()
    if masks is not None:
        from .edge_unmix import apply_unframed_mask
        crop,_=apply_unframed_mask(crop,masks[frame-1],analysis.get('background_rgb'),config.unframed_edge_unmix)
    artwork, source_bg=engine._render_frame_artwork(
        crop,job.source_hash,frame,[x,y,w,h],image[fy:fy+fh,fx:fx+fw])
    rgba=engine.fit_to_canvas(
        artwork,config.output_width,config.output_height,config.fit_margin,source_bg=source_bg)
    underlay=engine.render_underlay(raw_crop,config.output_width,config.output_height,config.fit_margin)
    if should_cancel and should_cancel(): raise ProcessingCancelled('Cancelled')
    source=image[fy:fy+fh,fx:fx+fw]
    source=cv2.cvtColor(source,cv2.COLOR_BGRA2RGBA if source.shape[2]==4 else cv2.COLOR_BGR2RGB)
    aligned_source=cv2.cvtColor(image[y:y+h,x:x+w],cv2.COLOR_BGRA2RGBA if image.shape[2]==4 else cv2.COLOR_BGR2RGBA)
    return {'crop_risk':None if masks is not None else crop_risk(image,(x,y,w,h)),'source_origin':(fx,fy),'aligned_source':aligned_source,'aligned_result':engine.source_aligned_rgba,
            'source_frame':source,'crop_bounds':(x-fx,y-fy,w,h),'rgba':rgba,'artwork':artwork,'render_key':project.render_key(job,frame),'frame_count':len(rects),
            'background_decision':engine.background_decision,'haze_report':engine.haze_report,'underlay':underlay}


def reprocess_sticker(project,job_id,frame,destination,should_cancel=None):
    job=project.job(job_id)
    if not 1<=frame<=len(job.outputs): raise ValueError('Run the whole sheet first; Preview is available before that')
    paths=PathManager.job_paths(Path(job.source).parent,destination)
    result=preview_sticker(project,job_id,frame,should_cancel)
    if result['frame_count']!=len(job.outputs): raise ValueError('Frame count changed; run the whole sheet')
    directory=paths.output/job.id/identity()
    directory.mkdir(parents=True)
    path=directory/f'{frame:02d}.png'
    from .png_io import save_png
    save_png(result['rgba'],path)
    if result.get('underlay') is not None:
        (directory/'underlay').mkdir(); save_png(result['underlay'],directory/'underlay'/f'{frame:02d}.png')
    cut_directory=directory/'cut'; cut_directory.mkdir()
    cut_path=cut_directory/f'{frame:02d}.png'
    save_png(result['artwork'],cut_path)
    validation=StaticStickerValidator().validate(path)
    if not validation.passed: raise ValueError('Technical validation failed: '+', '.join(validation.issues))
    if should_cancel and should_cancel(): raise ProcessingCancelled('Cancelled; saved draft was not applied')
    report={'output':str(path),'cut_output':str(cut_path),'render_key':result['render_key'],'frame':frame,'technical_pass':True,
            'background_decision':result['background_decision'],'haze_report':result['haze_report'],'crop_risk':result['crop_risk']}
    (directory/'sticker_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
