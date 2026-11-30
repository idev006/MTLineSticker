"""Explicit removal of detached corner badges such as sheet index numbers."""
import cv2
import numpy as np


def remove_corner_badges(rgba):
    """Remove small alpha components anchored in the top-left corner.

    This runs only for the explicit Remove corner numbers option. Large or
    central components are never selected, so the main sticker is preserved.
    """
    if rgba.ndim!=3 or rgba.shape[2]!=4: raise ValueError('expected RGBA artwork')
    h,w=rgba.shape[:2]
    visible=(rgba[...,3]>0).astype(np.uint8)
    count,labels,stats,_=cv2.connectedComponentsWithStats(visible,8)
    selected=[]
    max_right=max(32,round(w*.30)); max_bottom=max(32,round(h*.30))
    max_area=max(128,round(h*w*.08)); min_area=max(12,round(h*w*.0001))
    anchor_x=max(3,round(w*.04)); anchor_y=max(3,round(h*.04))
    for index in range(1,count):
        x,y,cw,ch,area=[int(v) for v in stats[index]]
        if not min_area<=area<=max_area: continue
        if x>anchor_x or y>anchor_y: continue
        if x+cw>max_right or y+ch>max_bottom: continue
        if cw>round(w*.28) or ch>round(h*.28): continue
        selected.append(index)
    out=rgba.copy()
    if selected:
        mask=np.isin(labels,selected)
    else:
        # A printed frame or low-saturation antialiasing can connect the badge
        # alpha to the main sticker. Find a compact saturated enclosure at the
        # corner, then erase its complete bounding box including the number.
        hsv=cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2HSV)
        chroma=((hsv[...,1]>=45)&(rgba[...,3]>0)).astype(np.uint8)
        chroma[max_bottom:,:]=0; chroma[:,max_right:]=0
        n2,labels2,stats2,_=cv2.connectedComponentsWithStats(chroma,8)
        boxes=[]
        for index in range(1,n2):
            x,y,cw,ch,area=[int(v) for v in stats2[index]]
            if not min_area<=area<=max_area: continue
            if x>anchor_x or y>anchor_y or x+cw>max_right or y+ch>max_bottom: continue
            if cw>round(w*.22) or ch>round(h*.22): continue
            if cw<8 or ch<8 or area/(cw*ch)<.18: continue
            boxes.append((x,y,cw,ch))
        if not boxes: return out,0,0
        mask=np.zeros((h,w),bool)
        for x,y,cw,ch in boxes:
            x0=max(0,x-2); y0=max(0,y-2); x1=min(w,x+cw+2); y1=min(h,y+ch+2)
            mask[y0:y1,x0:x1]=True
        selected=list(range(len(boxes)))
    pixels=int(np.count_nonzero(mask & (out[...,3]>0)))
    out[mask]=0
    return out,len(selected),pixels
