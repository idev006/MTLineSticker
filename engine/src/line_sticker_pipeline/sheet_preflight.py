"""Read-only sheet geometry inspection shared by UI and batch validation."""
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np
from .engine import StickerEngine, read_color_image, sha256_file


def preflight_signature(project, job) -> str:
    """Fingerprint the inspected source identity, count and effective settings."""
    from dataclasses import asdict
    def settings(config):
        # Edge unmix happens after segmentation, so it cannot change what
        # Inspect showed; leave it out so toggling it never forces re-Inspect.
        values=asdict(config); values.pop('unframed_edge_unmix'); return values
    payload={'source_sha256':job.source_hash,'expected_count':job.expected_count,
             'sheet':settings(project.effective(job)),
             'stickers':{key:settings(project.effective(job,int(key))) for key in sorted(job.frames,key=int)}}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()


def inspect_sheet(project, job_id, suggest_mode=False):
    job = project.job(job_id)
    if sha256_file(Path(job.source)) != job.source_hash:
        raise ValueError('Source changed; reimport the sheet')
    image = read_color_image(job.source)
    if image is None:
        raise ValueError('Cannot decode source')
    config=project.effective(job)
    signature=preflight_signature(project,job)
    if config.analysis_mode=='unframed':
        from .unframed_detection import detect_unframed_regions, masks_sha256
        from .engine import unframed_options
        rects,masks,analysis=detect_unframed_regions(image,job.expected_count,
            **unframed_options(config,job.source_hash,[project.effective(job,int(k)) for k in job.frames]))
        report=geometry_report(image,rects,lambda i: project.effective(job,i),job.expected_count,
                               unframed=True)
        report['analysis_mode']='unframed'; report['analysis']=analysis
        report['signature']=signature
        report['mask_sha256']=masks_sha256(masks)
        for frame,mask in zip(report['frames'],masks): frame['mask']=mask
        return image,report
    rects, inferred = StickerEngine(config).detect_frame_diagnostics(image)
    report=geometry_report(image, rects, lambda i: project.effective(job, i), job.expected_count, inferred)
    report['analysis_mode']='grid'
    report['signature']=signature
    if suggest_mode:
        suggestion=unframed_suggestion(image,len(rects),job.expected_count)
        if suggestion: report['unframed_suggestion']=suggestion
    return image, report


def unframed_suggestion(image, grid_count, expected_count=0):
    """Suggest Unframed mode when it explains the sheet better than Grid.

    Sheets without printed frames make Grid find a few accidental boxes and
    block processing without saying why. Unframed analysis is advisory here:
    it is suggested only when it is locally confident and matches the
    expected count when one is set.

    'certain' is True when the counts differ. When both modes find the same
    number the sheet may be framed or not (measured: Grid boxes on frameless
    sheets and real frames on some printed sheets overlap in every simple
    geometric test), so the dialog asks the user to look instead of guessing.
    """
    from .unframed_detection import detect_unframed_regions
    try:
        rects,_,analysis=detect_unframed_regions(image,expected_count)
    except (ValueError,cv2.error):
        return None
    count=len(rects)
    if analysis.get('status')!='ok' or not count:
        return None
    if expected_count and count!=expected_count:
        return None
    return {'count':count,'grid_count':grid_count,'certain':count!=grid_count}


def geometry_report(image, rects, config_for_frame, expected_count=0, inferred_rects=(), unframed=False):
    errors, warnings, frames = [], [], []
    inferred_rects=set(inferred_rects)
    if not rects:
        errors.append('No frames detected')
    if expected_count and len(rects) != expected_count:
        errors.append(f'Expected {expected_count} stickers; detected {len(rects)}. Inspect the sheet before processing.')
    median = np.median([w*h for x,y,w,h in rects]) if rects else 0
    for index, rect in enumerate(rects, 1):
        x,y,w,h = rect
        inferred=rect in inferred_rects
        if inferred:
            warnings.append(f'Sticker {index}: frame reconstructed from neighboring grid evidence; inspect before processing.')
        crop = None
        try:
            crop = StickerEngine(config_for_frame(index)).crop_rect(image, rect)
        except ValueError as exc:
            errors.append(f'Sticker {index}: {exc}')
        if median and (w*h < median*.5 or w*h > median*2):
            warnings.append(f'Sticker {index}: unusual frame area; inspect artwork and detection.')
        for ox,oy,ow,oh in rects[:index-1]:
            overlap_w=max(0,min(x+w,ox+ow)-max(x,ox))
            overlap_h=max(0,min(y+h,oy+oh)-max(y,oy))
            if overlap_w*overlap_h and (not unframed or overlap_w*overlap_h>.02*min(w*h,ow*oh)):
                warnings.append(f'Sticker {index}: overlapping detected frames.')
                break
        haze_report=None; edge_report=None
        if crop and not unframed:
            from .crop_risk import crop_risk
            edge_report=crop_risk(image,crop)
            if edge_report["edge_pixels"]:
                warnings.append(f'Sticker {index}: {edge_report["edge_pixels"]} opaque crop-edge pixels; inspect magenta markers (frame ink or artwork).')
            from .alpha_haze import haze_candidates
            config=config_for_frame(index)
            cx,cy,cw,ch=crop
            # Preflight is advisory and never deletes pixels or changes count safety.
            _,haze_report=haze_candidates(image[cy:cy+ch,cx:cx+cw],
                config.alpha_haze_threshold,config.alpha_haze_guard)
            if haze_report['candidate_pixels']:
                warnings.append(f'Sticker {index}: possible alpha haze ({haze_report["candidate_pixels"]} pixels before Protect); inspect Preview.')
            elif haze_report['status']=='insufficient_foreground':
                warnings.append(f'Sticker {index}: alpha haze inspection lacks an opaque foreground core; inspect Preview.')
        frames.append({'number':index,'frame':tuple(map(int,rect)),'inferred':inferred,
                       'crop':tuple(map(int,crop)) if crop else None,'haze_report':haze_report,'crop_risk':edge_report})
    return {'count':len(rects),'expected':expected_count,'frames':frames,'errors':errors,'warnings':warnings}
