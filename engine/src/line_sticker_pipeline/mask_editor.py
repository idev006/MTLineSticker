"""Headless, reversible alpha and selected-color editor for exported stickers."""
from pathlib import Path
import json
import uuid
from copy import deepcopy
from .paths import PathManager
from .edit_state import save_state, load_state, validate_nodes, digest
import hashlib
import cv2
import numpy as np
from PIL import Image
from .validator import StaticStickerValidator


class MaskSession:
    def __init__(self,path):
        self.path=PathManager.resolve(path)
        self.digest=hashlib.sha256(self.path.read_bytes()).hexdigest()
        with Image.open(self.path) as im: current=np.array(im.convert('RGBA'))
        self.original=current.copy()
        metadata=self.path.parent/'edit.json'; owned_revision=False
        if metadata.exists():
            info=json.loads(metadata.read_text(encoding='utf-8'))
            if info.get('output')==self.path.name:
                owned_revision=True
                with Image.open(self.path.parent/'original.png') as im: self.original=np.array(im.convert('RGBA'))
                if self.original.shape!=current.shape: raise ValueError('Invalid original dimensions')
        # Unmasked source pixels aligned with this output, written by the
        # Engine as underlay/NN.png and carried into each revision.
        self.underlay=None
        candidate=(self.path.parent/'underlay.png') if owned_revision else (self.path.parent/'underlay'/self.path.name)
        if candidate.is_file():
            with Image.open(candidate) as im: underlay=np.array(im.convert('RGBA'))
            if underlay.shape==current.shape: self.underlay=underlay
        self.rgb=current[...,:3].copy()
        self.alpha=current[...,3].copy(); self.saved=current.copy()
        self.selection=np.zeros(self.alpha.shape,bool); self.selection_active=False; self.feather=0; self.undo_stack=[]; self.redo_stack=[]
        self.pen_nodes=[]
        if owned_revision and ((self.path.parent/'editor-state.json').exists() or info.get('editor_state_sha256')):
            self.selection,self.selection_active,self.feather,self.pen_nodes=load_state(self.path,self.alpha.shape,info.get('editor_state_sha256'))
        self.saved_state=self.state_snapshot()

    def state_snapshot(self):
        return self.selection.copy(),self.selection_active,self.feather,deepcopy(self.pen_nodes)

    @property
    def state_dirty(self):
        selection,active,feather,nodes=self.saved_state
        return (not np.array_equal(self.selection,selection) or self.selection_active!=active
                or self.feather!=feather or self.pen_nodes!=nodes)

    def remember_path(self,nodes):
        validated=validate_nodes(nodes)
        if validated!=self.pen_nodes:
            self.checkpoint(); self.pen_nodes=validated


    @property
    def dirty(self): return not np.array_equal(self.rgba(),self.saved)

    def rgba(self):
        return np.dstack([self.rgb,self.alpha])

    def snapshot(self):
        return self.rgba(),self.selection.copy(),self.selection_active,self.feather,deepcopy(self.pen_nodes)

    def restore_snapshot(self,state):
        pixels,selection,active,feather,nodes=state
        self.set_pixels(pixels); self.selection=selection.copy()
        self.selection_active=active; self.feather=feather; self.pen_nodes=deepcopy(nodes)

    def checkpoint(self):
        self.undo_stack.append(self.snapshot()); self.undo_stack=self.undo_stack[-50:]; self.redo_stack=[]

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.snapshot()); self.restore_snapshot(self.undo_stack.pop())

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.snapshot()); self.restore_snapshot(self.redo_stack.pop())

    def set_pixels(self,rgba):
        self.rgb=rgba[...,:3].copy(); self.alpha=rgba[...,3].copy()

    def replace_color(self,color):
        if len(color)!=3 or any(type(c) is not int or not 0<=c<=255 for c in color):
            raise ValueError('Color must contain three RGB integers')
        if self.selection.any():
            self.checkpoint()
            weight=self.selection_weights()[...,None]
            self.rgb=np.rint(self.rgb*(1-weight)+np.asarray(color)*weight).astype(np.uint8)
            self.clear_selection(False)

    def select(self,x,y,tolerance,scope='connected',texture=False):
        """Select by colour distance to the clicked pixel.

        texture=True compares a 5 px median-smoothed copy instead of raw
        pixels. Patterned areas (brocade, glitter, halftone) then connect,
        where raw neighbours differ by more than any useful tolerance.
        """
        if not 0<=tolerance<=255: raise ValueError('Tolerance must be 0–255')
        if scope not in ('connected','all'): raise ValueError('Invalid selection scope')
        self.checkpoint()
        self.selection[:]=False; self.selection_active=True
        if not (0<=y<self.alpha.shape[0] and 0<=x<self.alpha.shape[1]) or self.alpha[y,x]==0: return
        source=cv2.medianBlur(np.ascontiguousarray(self.rgb),5) if texture else self.rgb
        rgb=source.astype(np.float32)
        candidate=((np.linalg.norm(rgb-rgb[y,x],axis=2)<=tolerance)&(self.alpha>0)).astype(np.uint8)
        if scope=='all':
            self.selection=candidate.astype(bool); return
        _,labels=cv2.connectedComponents(candidate,connectivity=4)
        self.selection=labels==labels[y,x]

    def erase_selection(self):
        if self.selection.any():
            self.checkpoint(); self.alpha=np.rint(self.alpha*(1-self.selection_weights())).astype(np.uint8)
            self.clear_selection(False)

    def brush(self,start,end,radius,restore=False):
        if not 1<=radius<=50: raise ValueError('Brush radius must be 1–50')
        mask=np.zeros(self.alpha.shape,np.uint8)
        cv2.line(mask,tuple(start),tuple(end),1,2*radius+1)
        region=(mask>0)&(self.selection_weights()>0)
        self.alpha[region]=self.original[...,3][region] if restore else 0

    def selection_weights(self):
        if not self.selection_active and not self.selection.any():
            return np.ones(self.alpha.shape,np.float32)
        if not self.feather: return self.selection.astype(np.float32)
        padded=np.pad(self.selection.astype(np.uint8),1)
        distance=cv2.distanceTransform(padded,cv2.DIST_L2,5)[1:-1,1:-1]
        return np.clip(distance/(self.feather+1),0,1)*self.selection

    def pen_selection(self,nodes,mode='replace'):
        from .pen_selection import flatten_closed_path
        validated=validate_nodes(nodes)
        self.polygon_selection(flatten_closed_path(validated),mode)
        self.pen_nodes=validated

    def polygon_selection(self,points,mode='replace'):
        if mode not in ('replace','add','subtract','intersect'): raise ValueError('Invalid selection mode')
        vertices=np.asarray(points,dtype=np.float64)
        if vertices.ndim!=2 or vertices.shape[1]!=2 or len(vertices)<3 or not np.isfinite(vertices).all():
            raise ValueError('Selection requires at least three finite points')
        vertices=np.rint(np.clip(vertices,-100000,100000)).astype(np.int32)
        if np.linalg.matrix_rank(vertices.astype(float)-vertices[0])<2: raise ValueError('Selection requires an enclosed area')
        mask=np.zeros(self.alpha.shape,np.uint8); cv2.fillPoly(mask,[vertices],1)
        self.checkpoint(); mask=mask.astype(bool)
        if mode=='replace': self.selection=mask
        elif mode=='add': self.selection|=mask
        elif mode=='subtract': self.selection&=~mask
        else: self.selection&=mask
        self.selection_active=True

    def clear_selection(self,record=True):
        if record and (self.selection_active or self.selection.any()): self.checkpoint()
        self.selection[:]=False; self.selection_active=False

    def invert_selection(self):
        self.checkpoint(); self.selection=~self.selection; self.selection_active=True

    def set_feather(self,value):
        if type(value) is not int or not 0<=value<=30: raise ValueError('Feather must be 0–30 px')
        if value!=self.feather: self.checkpoint(); self.feather=value

    def save(self):
        if self.path.name.casefold() in ('original.png','mask.png','selection.png'):
            raise ValueError('Reserved editor-state filename; use a numbered sticker output')
        if hashlib.sha256(self.path.read_bytes()).hexdigest()!=self.digest:
            raise ValueError('Output changed externally; reopen editor')
        directory=self.path.parent/'edits'/uuid.uuid4().hex
        directory.mkdir(parents=True)
        path=directory/self.path.name
        from .png_io import save_png
        save_png(self.rgba(),path)
        validation=StaticStickerValidator().validate(path)
        if not validation.passed:
            raise ValueError('Cannot save: '+', '.join(validation.issues))
        Image.fromarray(self.original).save(directory/'original.png')
        if self.underlay is not None:
            Image.fromarray(self.underlay).save(directory/'underlay.png')
        Image.fromarray(self.alpha).save(directory/'mask.png')
        save_state(directory,path,self.selection,self.selection_active,self.feather,self.pen_nodes)
        (directory/'edit.json').write_text(json.dumps({'output':path.name,'parent':str(self.path),
            'parent_sha256':self.digest,'operation':'manual-pixel-edit',
            'editor_state_schema':1,'editor_state_sha256':digest(directory/'editor-state.json')},indent=2),encoding='utf-8')
        return str(path)
