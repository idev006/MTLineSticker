"""Read-only cyan-edge localization, in input pixel coordinates."""
import cv2
import numpy as np


def edge_masks(rgba):
    a=np.asarray(rgba)
    if a.ndim!=3 or a.shape[2]!=4:
        raise ValueError('Expected HxWx4 RGBA')
    rgb=a[:,:,:3].astype(np.int16); alpha=a[:,:,3]
    near=cv2.dilate((alpha<=8).astype(np.uint8),np.ones((5,5),np.uint8),
                    borderType=cv2.BORDER_CONSTANT,borderValue=0)>0
    r,g,b=rgb.transpose(2,0,1)
    candidate=near & (alpha>24) & (g-r>18) & (b-r>8) & (g>150) & (b>140) & (r<230)
    return candidate,candidate & (alpha>96)


def summarize_edges(rgba):
    candidate,strong=edge_masks(rgba)
    y,x=np.where(candidate)
    return {'candidate_pixels':int(candidate.sum()),'strong_pixels':int(strong.sum()),
            'bounds_xyxy':None if not len(x) else [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],
            'coordinate_space':'input image pixels; bounds right/bottom exclusive',
            'warning':'Candidate color can be artwork. Not proof of contamination; do not auto-delete.'}
