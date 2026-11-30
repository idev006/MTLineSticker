"""Read-only alpha evidence at crop boundaries; never an artwork classifier."""
import numpy as np


def crop_risk(image, crop):
    x, y, w, h = map(int, crop)
    height, width = image.shape[:2]
    if w < 1 or h < 1 or x < 0 or y < 0 or x+w > width or y+h > height:
        raise ValueError('Crop risk bounds must stay inside source image')
    report = {'status': 'indeterminate_no_alpha', 'threshold': 200,
              'edge_pixels': 0, 'continuing_pixels': 0, 'segments': [],
              'source_boundary_sides': [],
              'warning': 'Alpha evidence only: frame ink and artwork can both trigger this warning. No proof of missing artwork.'}
    if image.ndim != 3 or image.shape[2] != 4:
        return report
    alpha = image[..., 3]
    edges = [('top', np.arange(x,x+w), np.full(w,y), 0,-1),
             ('bottom', np.arange(x,x+w), np.full(w,y+h-1), 0,1),
             ('left', np.full(h,x), np.arange(y,y+h), -1,0),
             ('right', np.full(h,x+w-1), np.arange(y,y+h), 1,0)]
    # Count corners once; segments intentionally retain the geometry of each side.
    hits, continuing = set(), set()
    for name, xx, yy, dx, dy in edges:
        mask = alpha[yy,xx] > report['threshold']
        ox, oy = xx+dx, yy+dy
        inside = (ox>=0)&(oy>=0)&(ox<width)&(oy<height)
        if not inside.all(): report['source_boundary_sides'].append(name)
        for i in np.flatnonzero(mask):
            point = (int(xx[i]),int(yy[i])); hits.add(point)
            if inside[i] and alpha[oy[i],ox[i]]>report['threshold']: continuing.add(point)
        changes = np.diff(np.r_[False,mask,False].astype(np.int8))
        for start,end in zip(np.flatnonzero(changes==1),np.flatnonzero(changes==-1)):
            report['segments'].append([int(xx[start]),int(yy[start]),int(xx[end-1]),int(yy[end-1])])
    report.update(status='review_required' if hits else 'no_opaque_edge_signal',
                  edge_pixels=len(hits), continuing_pixels=len(continuing))
    return report
