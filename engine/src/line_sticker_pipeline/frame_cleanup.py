"""Conservative removal of measured chromatic rules around a detected frame."""
import cv2
import numpy as np


def measured_frame_colors(reference):
    """Return chromatic colors supported by line evidence on all four sides."""
    ref=reference
    hsv=cv2.cvtColor(ref[...,:3],cv2.COLOR_BGR2HSV)
    visible=ref[...,3]>32 if ref.shape[2]==4 else np.ones(ref.shape[:2],bool)
    h,w=ref.shape[:2]; band=max(3,min(20,round(min(h,w)*.04)))
    trim=max(band,round(min(h,w)*.12))
    border=np.zeros((h,w),bool)
    border[:band]=True; border[-band:]=True; border[:,:band]=True; border[:,-band:]=True
    colors=[]
    hue=hsv[...,0].astype(np.int16)
    chromatic=(hsv[...,1]>=35)&visible
    for center in range(0,180,15):
        delta=np.abs(hue-center); delta=np.minimum(delta,180-delta)
        match=(delta<=12)&chromatic
        scores=[match[:band,trim:w-trim].any(axis=0).mean(),match[-band:,trim:w-trim].any(axis=0).mean(),
                match[trim:h-trim,:band].any(axis=1).mean(),match[trim:h-trim,-band:].any(axis=1).mean()]
        interior=match[band:-band,band:-band]
        if min(scores)>=.55 and interior.size and interior.mean()<.35:
            colors.append(np.median(ref[...,:3][match&border],axis=0))
    return colors


def _select_outside_rule(selected, rule, width):
    """Select each side's decoration outside the innermost measured rule pixel.

    Vectorized form of the per-row/per-column scan: for a row with rule pixels
    in its left band, pixels left of the last one (+2 guard) are selected; for
    the right band, pixels right of the first one (-2 guard). Columns likewise.
    """
    h,w=rule.shape
    columns=np.arange(w)[None,:]; rows=np.arange(h)[:,None]
    left=rule[:,:width]; has_left=left.any(axis=1)
    left_last=width-1-np.argmax(left[:,::-1],axis=1)
    left_end=np.minimum(width,left_last+3)
    selected|=has_left[:,None]&(columns<left_end[:,None])
    right=rule[:,-width:]; has_right=right.any(axis=1)
    right_start=np.maximum(w-width,w-width+np.argmax(right,axis=1)-2)
    selected|=has_right[:,None]&(columns>=right_start[:,None])
    top=rule[:width,:]; has_top=top.any(axis=0)
    top_last=width-1-np.argmax(top[::-1,:],axis=0)
    top_end=np.minimum(width,top_last+3)
    selected|=has_top[None,:]&(rows<top_end[None,:])
    bottom=rule[-width:,:]; has_bottom=bottom.any(axis=0)
    bottom_start=np.maximum(h-width,h-width+np.argmax(bottom,axis=0)-2)
    selected|=has_bottom[None,:]&(rows>=bottom_start[None,:])


def clean_printed_frame(crop, reference, protected=(), frame_colors=None):
    """Remove vivid measured frame rules around the crop perimeter.

    ``frame_colors`` may carry ``measured_frame_colors(reference)`` computed by
    the caller so one frame is measured once for both cleanup passes.
    """
    out=cv2.cvtColor(crop,cv2.COLOR_BGR2BGRA) if crop.shape[2]==3 else crop.copy()
    ref=reference if reference is not None else crop
    # Broad deletion still requires vivid evidence. Pale evidence is used only
    # by detached-fragment cleanup below, where it cannot touch main artwork.
    measured=measured_frame_colors(ref) if frame_colors is None else frame_colors
    colors=[color for color in measured
            if cv2.cvtColor(np.uint8([[color]]),cv2.COLOR_BGR2HSV)[0,0,1]>=140]
    h,w=crop.shape[:2]; width=max(2,min(32,round(min(h,w)*.08)))
    perimeter=np.ones((h,w),bool); perimeter[width:-width,width:-width]=False
    hsv_crop=cv2.cvtColor(crop[...,:3],cv2.COLOR_BGR2HSV)
    selected=np.zeros((h,w),bool)
    fragment_color=np.zeros((h,w),bool)
    for color in colors:
        distance=np.linalg.norm(crop[...,:3].astype(np.float32)-color,axis=2)
        color_hsv=cv2.cvtColor(np.uint8([[color]]),cv2.COLOR_BGR2HSV)[0,0]
        hue_delta=np.abs(hsv_crop[...,0].astype(np.int16)-int(color_hsv[0]))
        hue_delta=np.minimum(hue_delta,180-hue_delta)
        fragment_color|=(hue_delta<=15)&(hsv_crop[...,1]>=10)&(hsv_crop[...,2]>=max(80,int(color_hsv[2])-80))&perimeter
        rule=(distance<=160)&(hue_delta<=10)&(hsv_crop[...,1]>=35)&(hsv_crop[...,2]>=max(80,int(color_hsv[2])-80))&perimeter
        selected|=rule
        # The area outside a measured rule is sheet decoration too, including
        # neutral antialiasing. Follow each side locally rather than eroding art.
        _select_outside_rule(selected,rule,width)
    protect=np.zeros((h,w),np.uint8)
    for x,y,radius in protected: cv2.circle(protect,(x,y),radius,1,-1)
    selected&=protect==0
    remaining=((out[...,3]>0)&~selected).astype(np.uint8)
    count,labels,stats,_=cv2.connectedComponentsWithStats(remaining,8)
    for index in range(1,count):
        if stats[index,cv2.CC_STAT_AREA]>128: continue
        x,y,cw,ch=[int(v) for v in stats[index,:4]]
        window=(slice(y,y+ch),slice(x,x+cw))
        component=labels[window]==index
        if (np.all(perimeter[window][component]) and np.any(fragment_color[window]&component)
                and not np.any(protect[window][component])):
            selected[window]|=component
    changed=selected&(out[...,3]>0)
    out[selected,3]=0
    return out,int(changed.sum())


def clean_detached_frame_fragments(rgba, reference, frame_colors=None):
    """Remove frame-supported perimeter fragments without eroding main artwork."""
    colors=measured_frame_colors(reference) if frame_colors is None else frame_colors
    if not colors: return rgba.copy(),0,0
    # Use a stable alpha threshold to identify the main artwork, but retain an
    # exact visibility mask for faint un-premultiplied frame remnants. Those
    # remnants can look vivid in some viewers even when alpha is only 1..8.
    visible=(rgba[...,3]>8).astype(np.uint8)
    any_visible=rgba[...,3]>0
    count,labels,stats,_=cv2.connectedComponentsWithStats(visible,8)
    largest=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA])) if count>1 else 0
    h,w=visible.shape; selected=[]; selected_mask=np.zeros((h,w),bool); selected_components=0
    evidence=[]
    for color in colors:
        hsv=cv2.cvtColor(np.uint8([[color]]),cv2.COLOR_BGR2HSV)[0,0]
        evidence.append((np.asarray(color,dtype=np.float32),int(hsv[0])))
    rgb=rgba[...,:3]
    hsv_rgb=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    for index in range(1,count):
        if index==largest: continue
        x,y,cw,ch,area=[int(v) for v in stats[index]]
        if area>128 or max(cw,ch)>24: continue
        if not (x==0 or y==0 or x+cw==w or y+ch==h): continue
        window=(slice(y,y+ch),slice(x,x+cw))
        component=labels[window]==index
        if int(np.median(hsv_rgb[window][...,1][component]))<25: continue
        median_rgb=np.median(rgb[window][component],axis=0)
        median_bgr=median_rgb[::-1].astype(np.float32)
        hue=int(cv2.cvtColor(np.uint8([[median_rgb]]),cv2.COLOR_RGB2HSV)[0,0,0])
        matched=False
        for color_bgr,color_hue in evidence:
            hue_delta=min(abs(hue-color_hue),180-abs(hue-color_hue))
            if hue_delta<=16 and np.linalg.norm(median_bgr-color_bgr)<=125:
                matched=True; break
        if matched: selected.append(index)
    if selected:
        selected_mask|=np.isin(labels,selected); selected_components+=len(selected)

    # Some rule remnants are alpha-connected to artwork through neutral
    # antialiasing. Select only compact frame-color components wholly inside a
    # narrow perimeter; any matching color extending into the interior stays.
    band=max(4,min(24,round(min(h,w)*.065)))
    perimeter=np.ones((h,w),bool)
    if h>2*band and w>2*band: perimeter[band:-band,band:-band]=False
    bgr=rgb[...,::-1].astype(np.float32)
    frame_match=np.zeros((h,w),bool)
    for color_bgr,color_hue in evidence:
        hue_delta=np.abs(hsv_rgb[...,0].astype(np.int16)-color_hue)
        hue_delta=np.minimum(hue_delta,180-hue_delta)
        distance=np.linalg.norm(bgr-color_bgr.reshape(1,1,3),axis=2)
        frame_match|=(hue_delta<=14)&(hsv_rgb[...,1]>=25)&(distance<=135)&(visible>0)
    n2,labels2,stats2,_=cv2.connectedComponentsWithStats(frame_match.astype(np.uint8),8)
    color_components=[]
    for index in range(1,n2):
        x,y,cw,ch,area=[int(v) for v in stats2[index]]
        if area>max(700,round(h*w*.02)): continue
        window=(slice(y,y+ch),slice(x,x+cw))
        component=labels2[window]==index
        if not np.all(perimeter[window][component]): continue
        if not (x==0 or y==0 or x+cw==w or y+ch==h): continue
        # Accept compact specks or a very sparse rule spanning the perimeter.
        if max(cw,ch)>90 and area/(cw*ch)>.035: continue
        if np.all(selected_mask[window][component]): continue
        color_components.append(index)
    if color_components:
        exact=np.isin(labels2,color_components)
        expanded=cv2.dilate(exact.astype(np.uint8),np.ones((3,3),np.uint8),iterations=1).astype(bool)
        # Expansion is restricted to the perimeter and cannot reach interior artwork.
        selected_mask|=expanded&perimeter&(visible>0)
        selected_components+=len(color_components)

    # A renderer can expose vivid RGB stored under almost-transparent frame
    # pixels. Remove only alpha 1..8 pixels whose color matches the measured
    # frame and whose component reaches the crop boundary. This deliberately
    # cannot alter opaque artwork or its normal antialiasing.
    faint_match=np.zeros((h,w),bool)
    faint_visible=(rgba[...,3]>0)&(rgba[...,3]<=8)
    for color_bgr,color_hue in evidence:
        hue_delta=np.abs(hsv_rgb[...,0].astype(np.int16)-color_hue)
        hue_delta=np.minimum(hue_delta,180-hue_delta)
        distance=np.linalg.norm(bgr-color_bgr.reshape(1,1,3),axis=2)
        faint_match|=(hue_delta<=14)&(hsv_rgb[...,1]>=25)&(distance<=135)&faint_visible&perimeter
    n3,labels3,stats3,_=cv2.connectedComponentsWithStats(faint_match.astype(np.uint8),8)
    faint_components=[]
    for index in range(1,n3):
        x,y,cw,ch,area=[int(v) for v in stats3[index]]
        if area>max(700,round(h*w*.02)): continue
        if x==0 or y==0 or x+cw==w or y+ch==h: faint_components.append(index)
    if faint_components:
        exact=np.isin(labels3,faint_components)
        expanded=cv2.dilate(exact.astype(np.uint8),np.ones((3,3),np.uint8),iterations=1).astype(bool)
        selected_mask|=expanded&faint_visible&perimeter
        selected_components+=len(faint_components)

    # Background matting can leave disconnected, nearly transparent islands
    # whose stored RGB is still vivid. Preserve the largest artwork component
    # and every island with meaningful opacity; discard only islands that never
    # exceed 16/255 alpha. This is an alpha-topology cleanup, not erosion.
    # Evaluate topology after the scheduled frame-color removal. Otherwise a
    # faint remnant can still appear connected through pixels that are about to
    # become transparent, then turn into a new island only after this function.
    remaining_visible=any_visible&~selected_mask
    n4,labels4,stats4,_=cv2.connectedComponentsWithStats(remaining_visible.astype(np.uint8),8)
    main=1+int(np.argmax(stats4[1:,cv2.CC_STAT_AREA])) if n4>1 else 0
    faint_islands=[]; island_windows={}
    for index in range(1,n4):
        if index==main or int(stats4[index,cv2.CC_STAT_AREA])>4096: continue
        x,y,cw,ch=[int(v) for v in stats4[index,:4]]
        window=(slice(y,y+ch),slice(x,x+cw))
        component=labels4[window]==index
        if int(rgba[...,3][window][component].max())<=16:
            faint_islands.append(index); island_windows[index]=(window,component)
    if faint_islands:
        island_mask=np.isin(labels4,faint_islands)
        new_islands=[index for index in faint_islands
                     if not np.all(selected_mask[island_windows[index][0]][island_windows[index][1]])]
        selected_mask|=island_mask
        selected_components+=len(new_islands)

    # Break one-pixel alpha threads that can connect remote matte residue to
    # the artwork. A three-pixel support zone keeps normal edge antialiasing;
    # only alpha <=16 outside that zone is eligible, so opaque artwork cannot
    # be changed by this step.
    meaningful=(rgba[...,3]>16)&~selected_mask
    support=cv2.dilate(meaningful.astype(np.uint8),np.ones((7,7),np.uint8),iterations=1).astype(bool)
    orphan_faint=any_visible&(rgba[...,3]<=16)&~support&~selected_mask
    if orphan_faint.any():
        n5,_,_,_=cv2.connectedComponentsWithStats(orphan_faint.astype(np.uint8),8)
        selected_mask|=orphan_faint
        selected_components+=max(0,n5-1)
    if not selected_mask.any(): return rgba.copy(),0,0
    out=rgba.copy(); pixels=int(np.count_nonzero(selected_mask&any_visible))
    out[selected_mask]=0
    return out,selected_components,pixels
