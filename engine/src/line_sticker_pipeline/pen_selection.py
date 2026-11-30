"""Cubic Bezier selection geometry, independent of the UI.

Each node contains (anchor, incoming control, outgoing control).
"""
import numpy as np


def move_handle(node, part, point, mode='Independent'):
    """Return adjusted handles; Aligned preserves the opposite handle length."""
    if part not in (1, 2) or mode not in ('Independent', 'Aligned', 'Mirrored'):
        raise ValueError('Invalid handle operation')
    data = np.array(node, dtype=float, copy=True)
    target = np.asarray(point, dtype=float)
    if data.shape != (3, 2) or target.shape != (2,) or not np.isfinite(data).all() or not np.isfinite(target).all():
        raise ValueError('Invalid handle geometry')
    opposite = 3-part
    vector = target-data[0]
    length = np.linalg.norm(vector)
    old_length = np.linalg.norm(data[opposite]-data[0])
    data[part] = target
    if mode == 'Mirrored': data[opposite] = data[0]-vector
    elif mode == 'Aligned' and length > 0:
        data[opposite] = data[0]-vector*old_length/length
    return [tuple(p) for p in data.tolist()]


def flatten_closed_path(nodes, tolerance=0.25):
    nodes = np.asarray(nodes, dtype=float)
    if (nodes.ndim != 3 or nodes.shape[1:] != (3, 2)
            or not 3 <= len(nodes) <= 1024 or not np.isfinite(nodes).all()
            or np.abs(nodes).max() > 100000):
        raise ValueError('Pen path requires 3–1024 finite anchors and handles')
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Tolerance must be positive')
    points = [nodes[0, 0].tolist()]

    def segment(a, b, c, d, depth=0):
        # Distance to the chord segment also catches collinear overshoot.
        chord = d-a
        length = float(chord @ chord)
        def distance(p):
            t = np.clip(float((p-a) @ chord)/length, 0, 1) if length else 0
            return np.linalg.norm(p-(a+t*chord))
        if depth >= 12 or max(distance(b), distance(c)) <= tolerance:
            points.append(d.tolist())
            return
        ab, bc, cd = (a+b)/2, (b+c)/2, (c+d)/2
        abc, bcd = (ab+bc)/2, (bc+cd)/2
        mid = (abc+bcd)/2
        segment(a, ab, abc, mid, depth+1)
        segment(mid, bcd, cd, d, depth+1)

    for i, node in enumerate(nodes):
        following = nodes[(i+1) % len(nodes)]
        segment(node[0], node[2], following[1], following[0])
    return points
