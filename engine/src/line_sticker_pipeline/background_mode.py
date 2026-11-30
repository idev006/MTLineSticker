"""Conservative decisions; uncertain images are preserved for manual review."""
import numpy as np

MODES={'auto','remove','keep'}

def decide_background(image,mode):
    if mode not in MODES: raise ValueError('Invalid background mode')
    if mode=='keep': return 'preserve', 'Background removal disabled'
    if mode=='remove': return 'remove', 'Explicit background removal'
    if image.shape[2]==4 and np.any(image[...,3]<255):
        return 'preserve', 'Existing alpha preserved; inspect remaining background visually'
    rgb=image[...,:3].astype(np.float32)
    edge=np.concatenate((rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]))
    median=np.median(edge,axis=0)
    uniform=np.mean(np.linalg.norm(edge-median,axis=1)<=12)
    # A near-white backdrop cannot safely be distinguished from a white die-cut.
    if uniform>=.9 and np.linalg.norm(255-median)>=100:
        return 'remove','Uniform non-white border background detected'
    return 'review','Uncertain background: pixels preserved; select Remove bg and sample color if needed'

def preserved_rgba(crop):
    rgb=crop[...,:3][...,::-1].copy()
    alpha=crop[...,3].copy() if crop.shape[2]==4 else np.full(crop.shape[:2],255,np.uint8)
    rgba=np.dstack((rgb,alpha))
    ys,xs=np.where(alpha>0)
    if len(xs): rgba=rgba[ys.min():ys.max()+1,xs.min():xs.max()+1]
    return rgba
