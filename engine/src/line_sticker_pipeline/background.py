"""Headless user guidance: color samples and spatially constrained mask seeds."""
from __future__ import annotations
import re
import cv2
import numpy as np


FIELDS = {'source_sha256', 'frame_order', 'crop_rect', 'x', 'y', 'rgb',
          'scope', 'kind', 'radius'}


def validate_guidance(points: list) -> None:
    if type(points) is not list or len(points) > 4096:
        raise ValueError('guidance must be a list of at most 4096 marks')
    for point in points:
        if type(point) is not dict or set(point) != FIELDS:
            raise ValueError('invalid guidance fields')
        if not isinstance(point['source_sha256'], str) or not re.fullmatch('[0-9a-f]{64}', point['source_sha256']):
            raise ValueError('guidance requires source SHA-256')
        for name in ('frame_order', 'x', 'y', 'radius'):
            if type(point[name]) is not int:
                raise ValueError(f'guidance {name} must be integer')
        if point['frame_order'] < 1 or not 0 <= point['radius'] <= 30:
            raise ValueError('invalid guidance order/radius')
        rect = point['crop_rect']
        if type(rect) is not list or len(rect) != 4 or any(type(v) is not int for v in rect):
            raise ValueError('invalid guidance crop rectangle')
        x, y, w, h = rect
        if x < 0 or y < 0 or w <= 0 or h <= 0 or not (x <= point['x'] < x+w and y <= point['y'] < y+h):
            raise ValueError('guidance point outside crop')
        rgb = point['rgb']
        if type(rgb) is not list or len(rgb) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in rgb):
            raise ValueError('invalid guidance RGB')
        if point['scope'] not in ('frame', 'sheet', 'batch') or point['kind'] not in ('background', 'protect'):
            raise ValueError('invalid guidance kind/scope')
        if point['kind'] == 'protect' and point['scope'] != 'frame':
            raise ValueError('protection must be frame-local')


def sample_rgb(rgb: np.ndarray, x: int, y: int, radius: int = 2) -> list[int]:
    h, w = rgb.shape[:2]
    if not (0 <= x < w and 0 <= y < h) or not 0 <= radius <= 30:
        raise ValueError('sample point/radius outside image')
    patch = rgb[max(0,y-radius):min(h,y+radius+1), max(0,x-radius):min(w,x+radius+1)]
    return np.median(patch.reshape(-1,3), axis=0).astype(np.uint8).tolist()


def resolve_guidance(points, source_sha256, frame_order, crop_rect, by_position=False):
    """Split marks into background colours, seed points and protect points for one crop.

    by_position: Unframed crops follow the segmented artwork, so a crop may move
    when marks change it. Every same-sheet mark is then placed by its sheet
    position in whichever crop contains it. Grid crops are fixed, so a moved
    crop still means the mark is stale and raises.
    """
    colors, seeds, protected = [], [], []
    cx, cy, cw, ch = crop_rect
    for point in points:
        same_source = point['source_sha256'] == source_sha256
        if by_position and same_source and point['kind'] == 'background':
            if point['scope'] in ('batch', 'sheet'):
                colors.append(point['rgb'])
            if cx <= point['x'] < cx + cw and cy <= point['y'] < cy + ch:
                if point['scope'] == 'frame': colors.append(point['rgb'])
                seeds.append((point['x'] - cx, point['y'] - cy, point['radius']))
            continue
        if same_source and point['kind'] == 'protect':
            # Protect marks are sheet positions: they apply to whichever crop
            # contains them, even after a crop moved (a protect mark can
            # itself enlarge an Unframed region).
            if cx <= point['x'] < cx + cw and cy <= point['y'] < cy + ch:
                protected.append((point['x'] - cx, point['y'] - cy, point['radius']))
            continue
        same_frame = same_source and point['frame_order'] == frame_order
        local = same_frame and point['crop_rect'] == list(crop_rect)
        if same_frame and not local:
            raise ValueError('Guidance crop changed. Reopen Background picker and clear/resample this frame.')
        applicable = point['scope'] == 'batch' or (point['scope'] == 'sheet' and same_source) or local
        if applicable and point['kind'] == 'background':
            colors.append(point['rgb'])
        if local:
            mark = (point['x']-crop_rect[0], point['y']-crop_rect[1], point['radius'])
            if point['kind'] == 'background':
                seeds.append(mark)
            else:
                protected.append(mark)
    return colors, seeds, protected


def guided_background(rgb, default_distance, high, colors, seeds, protected):
    """Return distance, selected background mask and foreground protection mask."""
    dist = default_distance.copy()
    for color in colors:
        delta = rgb.astype(np.float32) - np.asarray(color, dtype=np.float32)
        dist = np.minimum(dist, np.sqrt(np.sum(delta*delta, axis=2)))
    protection = np.zeros(rgb.shape[:2], dtype=np.uint8)
    for x, y, radius in protected:
        cv2.circle(protection, (x,y), radius, 1, -1)
    candidate = ((dist <= high) & (protection == 0)).astype(np.uint8)
    _, labels = cv2.connectedComponents(candidate, connectivity=8)
    ids = set(np.unique(np.concatenate((labels[0], labels[-1], labels[:,0], labels[:,-1]))).tolist())
    for x, y, _ in seeds:
        if 0 <= x < rgb.shape[1] and 0 <= y < rgb.shape[0]:
            ids.add(int(labels[y,x]))
    ids.discard(0)
    outside = np.isin(labels, list(ids))
    return dist, outside, protection.astype(bool)
