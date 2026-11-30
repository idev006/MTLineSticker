"""Exact pixel-cell boundary segments for a boolean selection, including holes."""
import numpy as np


def boundary_segments(mask):
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 2: raise ValueError('Selection must be two-dimensional')
    horizontal = np.diff(np.pad(mask.astype(np.int8), ((1,1),(0,0))), axis=0) != 0
    vertical = np.diff(np.pad(mask.astype(np.int8), ((0,0),(1,1))), axis=1) != 0
    segments = []
    for y, row in enumerate(horizontal):
        changes = np.diff(np.r_[False,row,False].astype(np.int8))
        for start,end in zip(np.flatnonzero(changes==1),np.flatnonzero(changes==-1)):
            segments.append((int(start),y,int(end),y))
    for x, column in enumerate(vertical.T):
        changes = np.diff(np.r_[False,column,False].astype(np.int8))
        for start,end in zip(np.flatnonzero(changes==1),np.flatnonzero(changes==-1)):
            segments.append((x,int(start),x,int(end)))
    return segments
