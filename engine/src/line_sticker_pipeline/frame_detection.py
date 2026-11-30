"""Detect four-sided ink frames without treating artwork bounds as frames."""
import cv2
import numpy as np


def _strong_line_runs(projection, threshold=.70, max_thickness=12):
    """Return compact inclusive runs whose coverage proves a grid rule."""
    indices=np.flatnonzero(projection>=threshold)
    if not len(indices): return []
    runs=[]; start=previous=int(indices[0])
    for value in indices[1:]:
        value=int(value)
        if value>previous+1:
            if previous-start+1<=max_thickness: runs.append((start,previous))
            start=value
        previous=value
    if previous-start+1<=max_thickness: runs.append((start,previous))
    return runs


def _paired_grid_axis(runs, minimum, limit):
    """Pair alternating frame sides and reject irregular line arrangements."""
    if len(runs)<4 or len(runs)%2: return []
    pairs=[]
    for index in range(0,len(runs),2):
        first,last=runs[index],runs[index+1]
        size=last[1]-first[0]+1
        if size<minimum: return []
        pairs.append((first[0],last[1],size))
    sizes=np.asarray([pair[2] for pair in pairs],dtype=np.float32)
    median=float(np.median(sizes))
    # AI-generated grids may leave the final row taller than the others. Keep
    # a bounded tolerance while the repeated gutters still have to be regular.
    if median<=0 or np.max(np.abs(sizes-median))/median>.28: return []
    gaps=[pairs[index+1][0]-pairs[index][1]-1 for index in range(len(pairs)-1)]
    if gaps and (min(gaps)<1 or max(gaps)>max(24,round(median*.18))): return []
    if pairs[0][0]<0 or pairs[-1][1]>=limit: return []
    return pairs


def _projection_grid_frames(dark,min_width,min_height):
    """Recover a tight regular grid when artwork merges contour boundaries."""
    height,width=dark.shape
    vertical=_paired_grid_axis(_strong_line_runs(dark.mean(axis=0)),min_width,width)
    horizontal=_paired_grid_axis(_strong_line_runs(dark.mean(axis=1)),min_height,height)
    if len(vertical)<2 or len(horizontal)<2: return []
    if len(vertical)*len(horizontal)>80: return []
    return [(left,top,right-left+1,bottom-top+1)
            for top,bottom,_ in horizontal for left,right,_ in vertical]


def _cluster_origins(rects, axis, tolerance):
    """Cluster near-equal cell origins without merging neighboring columns."""
    size_axis=2 if axis==0 else 3
    values=sorted((rect[axis],rect[size_axis]) for rect in rects)
    groups=[]
    for origin,size in values:
        if groups and abs(origin-float(np.median([item[0] for item in groups[-1]])))<=tolerance:
            groups[-1].append((origin,size))
        else:
            groups.append([(origin,size)])
    return [(int(round(float(np.median([item[0] for item in group])))),
             float(np.median([item[1] for item in group]))) for group in groups]


def _regular_axis(groups):
    if len(groups)<2: return False
    pitches=np.diff([origin for origin,_ in groups]).astype(float)
    median=float(np.median(pitches))
    sizes=np.asarray([size for _,size in groups],dtype=float)
    median_size=float(np.median(sizes))
    if median<=0 or median_size<=0: return False
    if np.max(np.abs(pitches-median))/median>.12: return False
    if np.max(np.abs(sizes-median_size))/median_size>.12: return False
    gaps=pitches-(sizes[:-1]+sizes[1:])*.5
    return bool(np.all(gaps>=1) and np.max(gaps)<=max(24,median_size*.20))


def _side_support(dark, rect):
    """Measure existing dark-line evidence on all four candidate sides."""
    x,y,w,h=rect; height,width=dark.shape
    if x<0 or y<0 or w<=0 or h<=0 or x+w>width or y+h>height: return None
    trim=max(8,round(min(w,h)*.12))
    band=max(3,min(8,round(min(w,h)*.015)))
    roi=dark[y:y+h,x:x+w]
    if w<=2*trim or h<=2*trim: return None
    return (roi[:band,trim:w-trim].any(axis=0).mean(),
            roi[-band:,trim:w-trim].any(axis=0).mean(),
            roi[trim:h-trim,:band].any(axis=1).mean(),
            roi[trim:h-trim,-band:].any(axis=1).mean())


def _recover_lattice_holes(dark, frames):
    """Recover only low-count holes with regular peer geometry and four sides."""
    if len(frames)<5: return []
    median_w=float(np.median([rect[2] for rect in frames]))
    median_h=float(np.median([rect[3] for rect in frames]))
    if (max(abs(rect[2]-median_w) for rect in frames)/median_w>.12
            or max(abs(rect[3]-median_h) for rect in frames)/median_h>.12):
        return []
    columns=_cluster_origins(frames,0,max(3,median_w*.12))
    rows=_cluster_origins(frames,1,max(3,median_h*.12))
    if len(columns)<3 or len(rows)<2 or len(columns)*len(rows)>80: return []
    if not _regular_axis(columns) or not _regular_axis(rows): return []
    occupancy={}
    for rect in frames:
        col=min(range(len(columns)),key=lambda i:abs(columns[i][0]-rect[0]))
        row=min(range(len(rows)),key=lambda i:abs(rows[i][0]-rect[1]))
        if abs(columns[col][0]-rect[0])>median_w*.12 or abs(rows[row][0]-rect[1])>median_h*.12:
            return []
        if (row,col) in occupancy: return []
        occupancy[row,col]=rect
    holes=[(row,col) for row in range(len(rows)) for col in range(len(columns))
           if (row,col) not in occupancy]
    if not holes or len(holes)>max(1,int(len(rows)*len(columns)*.125)): return []

    recovered=[]
    for row,col in holes:
        neighbors=[(row,col-1),(row,col+1),(row-1,col),(row+1,col)]
        available=[slot for slot in neighbors if 0<=slot[0]<len(rows) and 0<=slot[1]<len(columns)]
        if len(available)<3 or any(slot not in occupancy for slot in available): continue
        w=int(round(float(np.median([rect[2] for rect in frames]))))
        h=int(round(float(np.median([rect[3] for rect in frames]))))
        rect=(columns[col][0],rows[row][0],w,h)
        if any(_overlaps(rect,existing) for existing in frames+recovered): continue
        support=_side_support(dark,rect)
        if support is None or min(support)<.70: continue
        recovered.append(rect)
    return recovered


def _recover_color_supported_lattice_holes(color_masks, frames):
    """Recover a few grid holes only when peers and each candidate share a color rule."""
    if len(frames)<6: return []
    median_w=float(np.median([rect[2] for rect in frames]))
    median_h=float(np.median([rect[3] for rect in frames]))
    if (max(abs(rect[2]-median_w) for rect in frames)/median_w>.12
            or max(abs(rect[3]-median_h) for rect in frames)/median_h>.12):
        return []
    columns=_cluster_origins(frames,0,max(3,median_w*.12))
    rows=_cluster_origins(frames,1,max(3,median_h*.12))
    if len(columns)<3 or len(rows)<2 or len(columns)*len(rows)>80: return []
    if not _regular_axis(columns) or not _regular_axis(rows): return []

    occupancy={}
    for rect in frames:
        col=min(range(len(columns)),key=lambda i:abs(columns[i][0]-rect[0]))
        row=min(range(len(rows)),key=lambda i:abs(rows[i][0]-rect[1]))
        if abs(columns[col][0]-rect[0])>median_w*.12 or abs(rows[row][0]-rect[1])>median_h*.12:
            return []
        if (row,col) in occupancy: return []
        occupancy[row,col]=rect
    holes=[(row,col) for row in range(len(rows)) for col in range(len(columns))
           if (row,col) not in occupancy]
    total=len(rows)*len(columns)
    # This path permits two cells only when their own colored boundaries are
    # present. The original dark path retains its stricter 12.5%/three-peer gate.
    if not holes or len(holes)>2 or len(holes)/total>.25 or len(occupancy)<6: return []

    candidates=[]
    for row,col in holes:
        neighbors=((row,col-1),(row,col+1),(row-1,col),(row+1,col))
        if not any(slot in occupancy for slot in neighbors): return []
        rect=(columns[col][0],rows[row][0],int(round(median_w)),int(round(median_h)))
        if any(_overlaps(rect,existing) for existing in frames+candidates): return []
        candidates.append(rect)

    minimum_peer_agreement=max(5,int(np.ceil(len(frames)*.8)))
    for color_mask in color_masks:
        peer_count=sum(
            (support:=_side_support(color_mask,rect)) is not None and min(support)>=.70
            for rect in frames
        )
        if peer_count<minimum_peer_agreement: continue
        if all((support:=_side_support(color_mask,rect)) is not None and min(support)>=.70
               for rect in candidates):
            return candidates
    return []


def _contains(parent,child):
    x,y,w,h=parent; a,b,c,d=child
    return a>=x and b>=y and a+c<=x+w and b+d<=y+h


def _overlaps(first,second):
    x,y,w,h=first; a,b,c,d=second
    return min(x+w,a+c)>max(x,a) and min(y+h,b+d)>max(y,b)


def _is_grid_container(parent,candidates):
    """Only discard a group boundary with independently corroborated cells.

    Candidates already proved all four ink sides. External peers prevent a
    pair of rectangular details inside one artwork from implying a split.
    """
    px,py,pw,ph=parent
    contained=[r for r in candidates if r!=parent and _contains(parent,r)]
    external=[r for r in candidates if not _overlaps(parent,r)]
    if len(contained)<2 or not external: return False
    for vertical in (True,False):
        span_index=2 if vertical else 3
        axis_index=1 if vertical else 0
        size_index=3 if vertical else 2
        # Children must span the parent across the non-splitting axis.
        children=[r for r in contained if r[span_index]>=parent[span_index]*.8
                  and r[2]*r[3]<pw*ph*.75]
        partition=[]
        for child in sorted(children,key=lambda r:r[2]*r[3],reverse=True):
            if not any(_overlaps(child,old) for old in partition): partition.append(child)
        if len(partition)<2: continue
        partition.sort(key=lambda r:r[axis_index])
        sizes=np.asarray([r[size_index] for r in partition],dtype=float)
        median=float(np.median(sizes))
        if np.max(np.abs(sizes-median))/median>.20: continue
        gaps=[b[axis_index]-a[axis_index]-a[size_index] for a,b in zip(partition,partition[1:])]
        if min(gaps)<1 or max(gaps)>max(24,median*.15): continue
        margin=max(12,parent[size_index]*.05)
        if partition[0][axis_index]-parent[axis_index]>margin: continue
        last=partition[-1]
        if parent[axis_index]+parent[size_index]-last[axis_index]-last[size_index]>margin: continue
        if sum(r[2]*r[3] for r in partition)<pw*ph*.75: continue
        def corroborated(child):
            for peer in external:
                if abs(peer[2]-child[2])>child[2]*.15 or abs(peer[3]-child[3])>child[3]*.15: continue
                if abs(peer[axis_index]-child[axis_index])<=max(4,child[size_index]*.1): return True
            return False
        if all(corroborated(child) for child in partition): return True
    return False


def detect_ink_frames_with_diagnostics(image):
    bgr=image[...,:3].copy()
    visible=image[...,3]>32 if image.shape[2]==4 else np.ones(image.shape[:2],bool)
    gray=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
    hsv=cv2.cvtColor(bgr,cv2.COLOR_BGR2HSV)
    masks=[((gray<=85)&visible).astype(np.uint8)*255]
    # Overlapping hue bands include pale colored rules without merging every
    # differently colored object into one foreground component.
    for center in range(0,180,15):
        delta=np.abs(hsv[...,0].astype(np.int16)-center)
        delta=np.minimum(delta,180-delta)
        masks.append(((delta<=12)&(hsv[...,1]>=35)&visible).astype(np.uint8)*255)
    height,width=gray.shape
    min_width=max(40,min(200,round(width*.10)))
    min_height=max(40,min(150,round(height*.05)))
    min_area=min(30000,max(1600,round(width*height*.005)))
    candidates=[]
    for mask in masks:
        closed=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
        contours,_=cv2.findContours(closed,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            x,y,w,h=cv2.boundingRect(contour)
            if w<min_width or h<min_height or w*h<min_area or not .55<=w/h<=1.20:
                continue
            if w>width*.98 and h>height*.98: continue
            # Ignore rounded corners; require ink along each straight side.
            trim=max(8,round(min(w,h)*.12))
            band=max(3,min(8,round(min(w,h)*.015)))
            roi=closed[y:y+h,x:x+w]>0
            scores=[roi[:band,trim:w-trim].any(axis=0).mean(),
                    roi[-band:,trim:w-trim].any(axis=0).mean(),
                    roi[trim:h-trim,:band].any(axis=1).mean(),
                    roi[trim:h-trim,-band:].any(axis=1).mean()]
            if min(scores)>=.70: candidates.append((x,y,w,h))
    unique=[]
    for rect in sorted(set(candidates),key=lambda r:r[2]*r[3],reverse=True):
        x,y,w,h=rect
        if any(abs(x-a)<12 and abs(y-b)<12 and abs(w-c)<24 and abs(h-d)<24 for a,b,c,d in unique): continue
        unique.append(rect)
    kept=[]
    for rect in unique:
        if _is_grid_container(rect,unique): continue
        x,y,w,h=rect
        if any(x>=a and y>=b and x+w<=a+c and y+h<=b+d for a,b,c,d in kept): continue
        kept.append(rect)
    rows=[]
    for rect in sorted(kept,key=lambda r:r[1]):
        if not rows or abs(rect[1]-rows[-1][0][1])>min(rect[3],rows[-1][0][3])*.25: rows.append([])
        rows[-1].append(rect)
    contour_frames=[r for row in rows for r in sorted(row,key=lambda r:r[0])]
    grid_frames=_projection_grid_frames((gray<=85)&visible,min_width,min_height)
    frames=grid_frames if grid_frames and len(grid_frames)>=len(contour_frames) else contour_frames
    recovered=_recover_lattice_holes((gray<=85)&visible,frames)
    color_recovered=_recover_color_supported_lattice_holes([mask>0 for mask in masks[1:]],frames)
    recovered=sorted(set(recovered+color_recovered),key=lambda r:(r[1],r[0]))
    ordered=sorted(set(frames+recovered),key=lambda r:(r[1],r[0]))
    return ordered,sorted(recovered,key=lambda r:(r[1],r[0]))


def detect_ink_frames(image):
    """Backward-compatible frame list API; diagnostics are available separately."""
    return detect_ink_frames_with_diagnostics(image)[0]
