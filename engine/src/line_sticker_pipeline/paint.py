"""A non-accumulating-opacity stroke, independent of mouse event frequency."""
import numpy as np


class PaintStroke:
    def __init__(self,session,color,diameter,opacity,hardness,lock_alpha=True,mode='paint'):
        if not 1<=diameter<=100 or not 0<=opacity<=100 or not 0<=hardness<=100:
            raise ValueError('Invalid paint size/opacity/hardness')
        if len(color)!=3 or any(type(c) is not int or not 0<=c<=255 for c in color):
            raise ValueError('Invalid paint RGB')
        if mode not in ('paint','erase','restore','source'): raise ValueError('Invalid stroke mode')
        if mode=='source' and getattr(session,'underlay',None) is None:
            raise ValueError('No source pixels for this sticker; reprocess it to enable restoring from the sheet')
        self.mode=mode; self.limit=session.selection_weights().copy()
        self.session=session; self.base=session.rgba().astype(np.float32)
        self.color=np.asarray(color,np.float32); self.radius=diameter/2
        self.opacity=opacity/100; self.hardness=hardness/100; self.lock=lock_alpha
        self.coverage=np.zeros(session.alpha.shape,np.float32)
        self.yy,self.xx=np.indices(session.alpha.shape,dtype=np.float32)
        session.checkpoint()

    def segment(self,start,end):
        x,y=start; dx=end[0]-x; dy=end[1]-y
        t=np.clip(((self.xx-x)*dx+(self.yy-y)*dy)/max(dx*dx+dy*dy,1e-9),0,1)
        distance=np.hypot(self.xx-(x+t*dx),self.yy-(y+t*dy))
        inner=self.radius*self.hardness
        coverage=np.clip((self.radius-distance)/max(self.radius-inner,.5),0,1)
        self.coverage=np.maximum(self.coverage,coverage)
        weight=(self.coverage*self.opacity*self.limit)[...,None]
        old_alpha=self.base[...,3:4]/255
        if self.mode=='source':
            # Blend toward the unmasked sheet pixels (colour and opacity),
            # premultiplied so partially transparent edges stay clean.
            source=self.session.underlay.astype(np.float32)
            src_a=source[...,3:4]/255
            a=old_alpha*(1-weight)+src_a*weight
            rgb=np.divide(self.base[...,:3]*old_alpha*(1-weight)+source[...,:3]*src_a*weight,
                          np.maximum(a,1e-8))
            rgb=np.where(a>0,rgb,self.base[...,:3])
            self.session.rgb=np.rint(np.clip(rgb,0,255)).astype(np.uint8)
            self.session.alpha=np.rint(np.clip(a[...,0]*255,0,255)).astype(np.uint8)
            return
        if self.mode in ('erase','restore'):
            target=0 if self.mode=='erase' else self.session.original[...,3]
            alpha=self.base[...,3]*(1-weight[...,0])+target*weight[...,0]
            self.session.alpha=np.rint(np.clip(alpha,0,255)).astype(np.uint8)
            self.session.rgb=self.base[...,:3].astype(np.uint8)
            return
        if self.lock:
            weight=weight*(old_alpha>0)
            rgb=self.base[...,:3]*(1-weight)+self.color*weight
            alpha=self.base[...,3]
        else:
            a=weight+old_alpha*(1-weight)
            rgb=np.divide(self.color*weight+self.base[...,:3]*old_alpha*(1-weight),
                          np.maximum(a,1e-8))
            rgb=np.where(weight>0,rgb,self.base[...,:3])
            alpha=a[...,0]*255
        self.session.rgb=np.rint(np.clip(rgb,0,255)).astype(np.uint8)
        self.session.alpha=np.rint(np.clip(alpha,0,255)).astype(np.uint8)
