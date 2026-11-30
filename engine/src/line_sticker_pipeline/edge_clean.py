"""Conservative decontamination of background mixed with a white outline."""
import cv2
import numpy as np


def clean_white_edge(rgb, alpha, backgrounds, protected, strength=0, radius=2):
    if not 0 <= strength <= 100 or not 1 <= radius <= 5:
        raise ValueError('Clean edge strength must be 0–100 and radius 1–5')
    out=rgb.copy(); opacity=alpha.copy()
    if strength == 0: return out, opacity
    pixels=rgb.astype(np.float32)
    white=(pixels.min(axis=2)>=240) & (np.ptp(pixels,axis=2)<=12) & (alpha>=250)
    kernel=np.ones((radius*2+1,radius*2+1),np.uint8)
    near_white=cv2.dilate(white.astype(np.uint8),kernel)>0
    near_clear=cv2.dilate((alpha<=2).astype(np.uint8),kernel)>0
    eligible=near_white & near_clear & ~white & ~protected & (alpha>2)
    best=np.full(alpha.shape,np.inf,dtype=np.float32)
    coverage=np.ones(alpha.shape,dtype=np.float32)
    for bg in backgrounds:
        bg=np.asarray(bg,dtype=np.float32)
        direction=255-bg; denominator=float(direction@direction)
        if denominator<1600: continue
        t=np.sum((pixels-bg)*direction,axis=2)/denominator
        residual=np.linalg.norm(pixels-(bg+t[...,None]*direction),axis=2)
        take=eligible & (t>.2) & (t<.98) & (residual<18) & (residual<best)
        best[take]=residual[take]; coverage[take]=t[take]
    selected=np.isfinite(best)
    amount=strength/100
    out[selected]=np.rint(pixels[selected]*(1-amount)+255*amount).astype(np.uint8)
    opacity[selected]=np.rint(alpha[selected]*((1-amount)+coverage[selected]*amount)).astype(np.uint8)
    return out,opacity
