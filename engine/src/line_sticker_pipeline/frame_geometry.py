"""Measure straight frame rules; never classify interior art by frame color."""
import cv2
import numpy as np


def inner_bounds(reference, clearance=1):
    """Return exclusive inner bounds, or fail when any side is ambiguous."""
    h,w=reference.shape[:2]
    rgb=reference[...,:3]
    visible=reference[...,3]>32 if reference.shape[2]==4 else np.ones((h,w),bool)
    hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
    gray=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY)
    masks=[(gray<=85)&visible]
    from .frame_cleanup import measured_frame_colors
    for color in measured_frame_colors(reference):
        hue=int(cv2.cvtColor(np.uint8([[color]]),cv2.COLOR_BGR2HSV)[0,0,0])
        delta=np.abs(hsv[...,0].astype(int)-hue)
        masks.append((np.minimum(delta,180-delta)<=12)&(hsv[...,1]>=35)&visible)
    trim=max(8,round(min(h,w)*.15))
    depth=max(4,min(48,round(min(h,w)*.12)))
    edges=[]
    for side in range(4):
        candidates=[]
        for mask in masks:
            profile=(mask[:depth,trim:w-trim].mean(axis=1) if side==0 else
                     mask[-depth:,trim:w-trim][::-1].mean(axis=1) if side==1 else
                     mask[trim:h-trim,:depth].mean(axis=0) if side==2 else
                     mask[trim:h-trim,-depth:][:,::-1].mean(axis=0))
            strong=np.flatnonzero(profile>=.65)
            if not len(strong) or strong[0]>max(4,depth//3): continue
            end=int(strong[0])
            for value in strong[1:]:
                if value-end>2: break
                end=int(value)
            if end>=depth-1: continue
            candidates.append(end+1+clearance)
        if not candidates:
            raise ValueError('Cannot confidently measure inner frame border; use Fixed inset and inspect Preview.')
        edges.append(max(candidates))
    top,bottom,left,right=edges
    if left+right>=w or top+bottom>=h: raise ValueError('Frame clearance leaves no artwork area')
    return left,top,w-right,h-bottom


def clean_connected_rule(crop, reference, clearance=1, protected=False,
                         extra=(0,0,0,0), hue_tolerance=12, band_limit=48):
    """Clear only hue-connected perimeter rule remnants, never scanline exteriors.

    White backing and transparent gaps isolate same-color lettering. Explicit
    protection preserves marked pixels; it cannot restore geometrically cropped art.
    """
    if protected is True or reference is None:
        return crop.copy(), 0
    from .frame_cleanup import measured_frame_colors
    left,top,right,bottom=inner_bounds(reference,clearance)
    hsv=cv2.cvtColor(reference[...,:3],cv2.COLOR_BGR2HSV)
    h,w=reference.shape[:2]
    visible=reference[...,3]>0 if reference.shape[2]==4 else np.ones((h,w),bool)
    band=max(1,min(band_limit,round(min(h,w)*.12)))
    perimeter=np.ones((h,w),bool)
    perimeter[band:h-band,band:w-band]=False
    seeds=np.ones((h,w),bool)
    seeds[top:bottom,left:right]=False
    removal=np.zeros((h,w),bool)
    for color in measured_frame_colors(reference):
        hue=int(cv2.cvtColor(np.uint8([[color]]),cv2.COLOR_BGR2HSV)[0,0,0])
        delta=np.abs(hsv[...,0].astype(int)-hue)
        mask=(np.minimum(delta,180-delta)<=hue_tolerance)&(hsv[...,1]>=35)&visible&perimeter
        _,labels=cv2.connectedComponents(mask.astype(np.uint8),connectivity=8)
        # Additional straight rules may be disconnected from the outer rule.
        # Seed only lines spanning most of the side; isolated lettering is not
        # evidence of a rule. Low-alpha pixels count as visible remnants here.
        rule_seeds=seeds.copy()
        trim=max(8,round(min(h,w)*.15))
        rows=np.flatnonzero(mask[:,trim:w-trim].mean(axis=1)>=.65)
        cols=np.flatnonzero(mask[trim:h-trim,:].mean(axis=0)>=.65)
        rule_seeds[rows,:]=True; rule_seeds[:,cols]=True
        ids=np.unique(labels[mask&rule_seeds]); ids=ids[ids!=0]
        removal|=np.isin(labels,ids)
    left+=extra[0]; top+=extra[1]; right-=extra[2]; bottom-=extra[3]
    removal=removal[top:bottom,left:right].copy()
    protection=np.zeros(removal.shape,np.uint8)
    for px,py,radius in protected or []:
        cv2.circle(protection,(px,py),radius,1,-1)
    removal &= protection==0
    if removal.shape!=crop.shape[:2]:
        raise ValueError('Frame cleanup crop does not match measured bounds')
    result=crop.copy()
    if result.shape[2]==3:
        result=np.dstack((result,np.full(result.shape[:2],255,np.uint8)))
    count=int(np.count_nonzero(removal&(result[...,3]>0)))
    result[removal,3]=0
    return result,count


def validate_crop_options(config):
    if type(config.crop_separate_sides) is not bool:
        raise ValueError('Separate sides must be boolean')
    for key in ('crop_top','crop_right','crop_bottom','crop_left'):
        value=getattr(config,key)
        if type(value) is not int or not 0<=value<=1000:
            raise ValueError(f'{key}: expected 0-1000 source pixels')
    if type(config.frame_hue_tolerance) is not int or not 0<=config.frame_hue_tolerance<=45:
        raise ValueError('Frame hue tolerance must be 0-45')
    if type(config.frame_cleanup_band) is not int or not 1<=config.frame_cleanup_band<=48:
        raise ValueError('Frame cleanup band must be 1-48 source pixels')
