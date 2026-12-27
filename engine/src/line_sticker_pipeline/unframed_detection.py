"""Deterministic segmentation for sticker sheets without printed grid lines.

This first pass estimates a flat background from the image border and labels
foreground connected components. Ambiguous/contacting silhouettes are reported
for review instead of being split by a learned model.
"""
from __future__ import annotations

import cv2
import numpy as np
import hashlib

NEAR_BACKGROUND = 72      # colour distance from the sheet that counts as background


def analysis_status(report: dict, expected_count: int = 0) -> str:
    """Apply the unframed confidence/count gate without changing candidates."""
    if report.get('uniformity',0) < .72:
        return 'uncertain_background'
    if report.get('light_background'):
        return 'light_background'
    count=report.get('region_count',0)
    if (not count or report.get('overlap',False) or
            (expected_count and count!=expected_count) or
            report.get('unassigned_alpha_fraction',0) > .02):
        return 'review_required'
    return 'ok'


def analysis_reason(report: dict, expected_count: int = 0) -> str:
    """Explain which local condition blocks an unframed export."""
    if report.get('uniformity', 0) < .72:
        return f"Sheet border is not sufficiently uniform ({report.get('uniformity', 0):.2f}; minimum 0.72)"
    if report.get('light_background'):
        return 'Sheet background is too close to white; white die-cut borders would be removed'
    count = report.get('region_count', 0)
    if not count:
        return 'No sticker regions detected'
    if report.get('overlap', False):
        return 'Detected sticker bounds overlap'
    if expected_count and count != expected_count:
        return f'Expected {expected_count} stickers; detected {count}'
    if report.get('unassigned_alpha_fraction',0) > .02:
        return 'Visible alpha outside detected stickers exceeds 2%; inspect the source'
    return ''


def masks_sha256(masks) -> str:
    """Hash ordered binary masks including shape, for Inspect/Run parity checks."""
    digest=hashlib.sha256()
    for mask in masks:
        array=np.ascontiguousarray(mask, dtype=np.uint8)
        digest.update(np.asarray(array.shape,dtype=np.int64).tobytes())
        digest.update(array.tobytes())
    return digest.hexdigest()


def _reading_order(regions):
    regions.sort(key=lambda item: item[0][1])
    rows = []
    for item in regions:
        if not rows or abs(item[0][1] - np.median([v[0][1] for v in rows[-1]])) > item[0][3] * .25:
            rows.append([])
        rows[-1].append(item)
    return [item for row in rows for item in sorted(row, key=lambda value: value[0][0])]


def _tight_region(mask, x, y):
    ys, xs = np.where(mask > 0)
    if not len(xs):
        return None
    left, top, right, bottom = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return ((x + left, y + top, right - left, bottom - top),
            mask[top:bottom, left:right].copy(), len(xs))


def _recover_bridged_regions(regions):
    """Split a double-width connected component only at a peer-supported valley."""
    if len(regions) < 4:
        return regions, []
    nominal = float(np.median([rect[2] for rect, _, _ in regions]))
    recovered, seams = [], []
    for rect, mask, area in regions:
        x, y, w, h = rect
        if not 1.7 * nominal <= w <= 2.3 * nominal:
            recovered.append((rect, mask, area))
            continue
        midpoint = x + w / 2
        peer_edges = []
        for other, _, _ in regions:
            ox, oy, ow, oh = other
            if other == rect or not (oy >= y + h or oy + oh <= y):
                continue
            peer_edges.extend(edge for edge in (ox, ox + ow)
                              if abs(edge - midpoint) <= nominal * .15)
        if not peer_edges:
            recovered.append((rect, mask, area))
            continue
        predicted = int(round(float(np.median(peer_edges)))) - x
        left = max(int(w * .35), predicted - 16)
        right = min(int(w * .65), predicted + 17)
        column_area = np.count_nonzero(mask, axis=0)
        if left >= right:
            recovered.append((rect, mask, area))
            continue
        valley = column_area[left:right]
        minima = np.flatnonzero(valley == valley.min()) + left
        seam = int(min(minima, key=lambda column: abs(column - predicted)))
        left_area = int(np.count_nonzero(mask[:, :seam]))
        right_area = area - left_area
        if (column_area[seam] > min(h * .20, float(np.median(column_area)) * .25) or
                min(left_area, right_area) < area * .30 or
                not (.7 * nominal <= seam <= 1.3 * nominal) or
                not (.7 * nominal <= w - seam <= 1.3 * nominal)):
            recovered.append((rect, mask, area))
            continue
        first = _tight_region(mask[:, :seam], x, y)
        second = _tight_region(mask[:, seam:], x + seam, y)
        if first is None or second is None:
            recovered.append((rect, mask, area))
            continue
        recovered.extend((first, second))
        seams.append(x + seam)
    return _reading_order(recovered), seams


def _bounds_overlap_significantly(rects):
    """A few pixels of overlapping boxes are harmless when masks are distinct."""
    for index, first in enumerate(rects):
        x, y, w, h = first
        for second in rects[index + 1:]:
            ox, oy, ow, oh = second
            overlap_w = max(0, min(x + w, ox + ow) - max(x, ox))
            overlap_h = max(0, min(y + h, oy + oh) - max(y, oy))
            if overlap_w * overlap_h > .02 * min(w * h, ow * oh):
                return True
    return False


def _detect_alpha_regions(image, expected_count: int, uniformity: float):
    """Use visible alpha for sheets whose perimeter is transparent.

    A solid alpha core separates adjacent stickers despite low-alpha halos.
    Nearby halo pixels retain their original alpha, while distant stray pixels
    remain outside the proposed masks and contribute to a review gate.
    """
    alpha = image[..., 3]
    h, w = alpha.shape
    visible = alpha[alpha > 16]
    threshold = int(np.clip(round(float(np.percentile(visible, 90)) * .8), 48, 220)) if visible.size else 200
    _, labels, stats, centroids = cv2.connectedComponentsWithStats(
        (alpha > threshold).astype(np.uint8), 8)
    min_area = max(400, int(h * w * .002))
    components = sorted((i for i in range(1, len(stats)) if stats[i, cv2.CC_STAT_AREA] >= min_area),
                        key=lambda i: int(stats[i, cv2.CC_STAT_AREA]), reverse=True)
    major_floor = max(min_area, int(stats[components[0], cv2.CC_STAT_AREA] * .10)) if components else min_area
    groups = [[i] for i in components if stats[i, cv2.CC_STAT_AREA] >= major_floor]
    for satellite in (i for i in components if stats[i, cv2.CC_STAT_AREA] < major_floor):
        cx, cy = centroids[satellite]
        hosts = []
        for index, group in enumerate(groups):
            x = min(int(stats[i, cv2.CC_STAT_LEFT]) for i in group)
            y = min(int(stats[i, cv2.CC_STAT_TOP]) for i in group)
            right = max(int(stats[i, cv2.CC_STAT_LEFT] + stats[i, cv2.CC_STAT_WIDTH]) for i in group)
            bottom = max(int(stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT]) for i in group)
            if x <= cx < right and y <= cy < bottom:
                hosts.append(index)
        if len(hosts) == 1:
            groups[hosts[0]].append(satellite)
        else:
            groups.append([satellite])

    owner = np.zeros((h, w), np.int32)
    best_distance = np.full((h, w), np.inf, np.float32)
    kernel = np.ones((7, 7), np.uint8)
    for order, group in enumerate(groups, 1):
        x0 = max(0, min(int(stats[i, cv2.CC_STAT_LEFT]) for i in group) - 3)
        y0 = max(0, min(int(stats[i, cv2.CC_STAT_TOP]) for i in group) - 3)
        x1 = min(w, max(int(stats[i, cv2.CC_STAT_LEFT] + stats[i, cv2.CC_STAT_WIDTH]) for i in group) + 3)
        y1 = min(h, max(int(stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT]) for i in group) + 3)
        core = np.isin(labels[y0:y1, x0:x1], group).astype(np.uint8)
        candidate = (cv2.dilate(core, kernel) > 0) & (alpha[y0:y1, x0:x1] > 2)
        distance = cv2.distanceTransform(1 - core, cv2.DIST_L2, 3)
        local_best = best_distance[y0:y1, x0:x1]
        take = candidate & (distance < local_best)
        local_owner = owner[y0:y1, x0:x1]
        local_owner[take] = order
        local_best[take] = distance[take]

    regions = []
    for order in range(1, len(groups) + 1):
        ys, xs = np.where(owner == order)
        if not len(xs):
            continue
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        regions.append(((x0, y0, x1 - x0, y1 - y0),
                        (owner[y0:y1, x0:x1] == order).astype(np.uint8) * 255,
                        len(xs)))
    regions = _reading_order(regions)
    rects = [r for r, _, _ in regions]
    masks = [m for _, m, _ in regions]
    alpha_weight = int(alpha.astype(np.uint64).sum())
    unassigned_weight = int(alpha[owner == 0].astype(np.uint64).sum())
    report = {'mode': 'unframed', 'background_kind': 'alpha', 'uniformity': uniformity,
              'region_count': len(rects), 'expected_count': int(expected_count),
              'overlap': False, 'areas': [area for _, _, area in regions],
              'core_alpha_threshold': threshold,
              'satellite_components_attached': sum(len(group) - 1 for group in groups),
              'ambiguous_background_pixels': int(np.count_nonzero((alpha > 2) & (owner == 0))),
              'unassigned_alpha_fraction': unassigned_weight / alpha_weight if alpha_weight else 0.0}
    report['status'] = analysis_status(report, expected_count)
    report['reason'] = analysis_reason(report, expected_count)
    return rects, masks, report


POCKET_MIN_CORE_PIXELS = 30
# Shaded sheet colour: a drop shadow darkens the sheet to k*bg (measured
# k 0.68-0.80, residual 5-22 on a 244,16,233 sheet). Accepted only as a rim
# within SHADE_RIM_PX of background already found. Not used for enclosed
# pockets: a pink caption on a magenta sheet is also k*bg (measured on
# No.1 sheet 2, the caption letters were erased), so colour cannot tell them
# apart there.
SHADE_MIN_SCALE = .45
SHADE_MAX_SCALE = .97
SHADE_MAX_RESIDUAL = 22
SHADE_RIM_PX = 6
# Protect marks are at least this wide so one click covers a visible bite.
PROTECT_MIN_RADIUS = 4
POCKET_MIN_CORE_FRACTION = .6
POCKET_MAX_MEDIAN_DELTA = 16
# A shadow that runs on from background the other rules already cleared.
# Being joined to cleared background is what tells it from a caption in the
# same colour, which its white outline separates from the sheet.
SHADOW_SEED_PIXELS = 30
SHADOW_REACH_PX = 60
# On a grey sheet every grey in the artwork is k*bg, so the rule needs a colour.
SHADOW_MIN_CHROMA = 80
# The core of a shadow is darker than SHADE_*, so its hue must match more closely.
SHADOW_DARK_SCALE = .35
SHADOW_DARK_RESIDUAL = 16
LEFTOVER_MIN_PIXELS = 50
# An enclosed area of this size with little flat sheet colour is a caption that
# only passes through it (measured: letters 40% exact and 56% exact or shade at
# most, shaded pockets 46% and 96%).
CAPTION_MIN_PIXELS = 300
CAPTION_MAX_EXACT = .5
CAPTION_MAX_FLAT = .75


def _enclosed_background_pockets(bg_labels, edge_labels, delta):
    """Near-background regions not touching the sheet edge that are flat sheet colour.

    A pocket between die-cut elements is almost entirely exact sheet colour
    (measured 83-94% within 16, median 6-11). Caption text in a colour close to
    the sheet stays artwork: it is mostly 16-72 away (measured 4-30% exact,
    median 21-39), so it fails both the fraction and the median test.
    """
    count = int(bg_labels.max()) + 1
    if count <= 1:
        return np.zeros(delta.shape, bool)
    flat = bg_labels.ravel()
    area = np.bincount(flat, minlength=count)
    core = np.bincount(flat[(delta <= 16).ravel()], minlength=count)
    candidates = np.flatnonzero((core >= POCKET_MIN_CORE_PIXELS) & (core >= POCKET_MIN_CORE_FRACTION * area))
    edge = set(int(v) for v in edge_labels)
    pockets = []
    for label in candidates:
        if label == 0 or int(label) in edge:
            continue
        ys, xs = np.nonzero(bg_labels == label)
        if np.median(delta[ys, xs]) <= POCKET_MAX_MEDIAN_DELTA:
            pockets.append(int(label))
    return np.isin(bg_labels, pockets) if pockets else np.zeros(delta.shape, bool)


def _shaded_background(rgb, bg):
    """Pixels that are a darker shade of the sheet colour (k*bg), and the same with shadow cores."""
    bgf = bg.astype(np.float32)
    k = (rgb.astype(np.float32) @ bgf) / max(float(bgf @ bgf), 1.0)
    residual = np.max(np.abs(rgb - k[..., None] * bgf), axis=2)
    shade = (k >= SHADE_MIN_SCALE) & (k <= SHADE_MAX_SCALE) & (residual <= SHADE_MAX_RESIDUAL)
    dark = (k >= SHADOW_DARK_SCALE) & (k <= SHADE_MAX_SCALE) & (residual <= SHADOW_DARK_RESIDUAL)
    return shade, shade | dark


def _caption_pixels(sheet_like, near, delta):
    """Enclosed areas close to the sheet colour that are lettering, not a pocket."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats((near | sheet_like).astype(np.uint8), connectivity=8)
    if count <= 1:
        return np.zeros(delta.shape, bool)
    area = stats[:, cv2.CC_STAT_AREA]
    flat = np.bincount(labels[sheet_like], minlength=count)
    exact = np.bincount(labels[delta <= 16], minlength=count)
    caption = (area >= CAPTION_MIN_PIXELS) & (exact < CAPTION_MAX_EXACT * area) & (flat < CAPTION_MAX_FLAT * area)
    caption[0] = False
    caption[np.unique(np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1])))] = False
    return caption[labels]


def _joined_shadow(foreground, shade):
    """Shaded sheet colour still in the foreground but joined to cleared background."""
    cleared = (foreground == 0).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(cleared, connectivity=4)
    large = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] >= SHADOW_SEED_PIXELS)
    seed = np.isin(labels, large[large != 0])
    near = cv2.distanceTransform((~seed).astype(np.uint8), cv2.DIST_L2, 5) <= SHADOW_REACH_PX
    candidate = shade & (foreground > 0) & near
    _, joined = cv2.connectedComponents((seed | candidate).astype(np.uint8), connectivity=4)
    keep = np.unique(joined[seed])
    return np.isin(joined, keep[keep != 0]) & candidate


def _leftover_background(mask, sheet_like):
    """Pixels of one sticker in solid patches of sheet colour or its shade."""
    solid = cv2.morphologyEx(((mask > 0) & sheet_like).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, _, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    return int(sum(int(a) for a in stats[1:, cv2.CC_STAT_AREA] if a >= LEFTOVER_MIN_PIXELS))


def protect_disc_mask(shape, protect):
    """Sheet-coordinate discs (x, y, radius) the user marked as artwork."""
    mask = np.zeros(shape[:2], np.uint8)
    for x, y, radius in protect or ():
        cv2.circle(mask, (int(x), int(y)), max(int(radius), PROTECT_MIN_RADIUS), 1, -1)
    return mask.astype(bool)


def detect_unframed_regions(image, expected_count: int = 0, protect=(), pocket_cleanup: bool = True,
                            shadow_rim: bool = True, background_seeds=()):
    """Return (rectangles, masks, diagnostics) for a flat-background sheet.

    Input is OpenCV BGR/BGRA. Each returned mask is local to its rectangle.
    protect: user marks (x, y, radius) in sheet pixels that must stay artwork.
    pocket_cleanup / shadow_rim: per-sheet switches for the two rules most
    likely to remove artwork that happens to be sheet-coloured.
    background_seeds: user marks (x, y, radius) on sheet background that the
    rules kept, e.g. an enclosed drop-shadow pocket. The clicked connected area
    of sheet colour or its shade (never confident foreground) becomes
    background. Protect marks still win.
    """
    if image is None or image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError('Expected a BGR or BGRA image')
    if image.shape[2] == 4:
        alpha = image[..., 3]
        alpha_edge = np.concatenate((alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]))
        transparent_border = float(np.mean(alpha_edge <= 32))
        if transparent_border >= .72:
            return _detect_alpha_regions(image, expected_count, transparent_border)
    rgb = image[..., :3][..., ::-1].astype(np.int16)
    h, w = rgb.shape[:2]
    edge = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    bg = np.median(edge, axis=0)
    # Require a genuinely flat border; do not silently guess on textured scenes.
    distances = np.max(np.abs(edge - bg), axis=1)
    uniformity = float(np.mean(distances <= 24))
    if uniformity < .72:
        report = {'mode': 'unframed', 'status': 'uncertain_background',
                  'uniformity': uniformity, 'background_rgb': bg.astype(int).tolist(),
                  'region_count': 0, 'expected_count': int(expected_count)}
        report['reason'] = analysis_reason(report, expected_count)
        return [], [], report
    if float(np.max(255 - bg)) <= NEAR_BACKGROUND:
        # White is then 'near background': the die-cut border and white details
        # would be cut away. Fail closed rather than return a plausible result.
        report = {'mode': 'unframed', 'status': 'light_background', 'light_background': True,
                  'uniformity': uniformity, 'background_rgb': bg.astype(int).tolist(),
                  'region_count': 0, 'expected_count': int(expected_count)}
        report['reason'] = analysis_reason(report, expected_count)
        return [], [], report
    delta = np.max(np.abs(rgb - bg), axis=2)
    # Remove near-background pixels only when connected to the sheet boundary;
    # similarly-colored artwork enclosed by a white die-cut stays foreground.
    near_bg = (delta <= NEAR_BACKGROUND).astype(np.uint8)
    if image.shape[2] == 4:
        near_bg &= (image[..., 3] > 16).astype(np.uint8)
    # Seal one-pixel breaks in high-confidence foreground/white die-cut edges
    # before exterior flood classification. This prevents similarly colored
    # caption pixels (e.g. pink text on magenta) from being eaten through gaps.
    confident_fg = (delta > 110).astype(np.uint8)
    if image.shape[2] == 4:
        confident_fg &= (image[..., 3] > 16).astype(np.uint8)
    confident_fg = cv2.dilate(confident_fg, np.ones((3, 3), np.uint8), iterations=1)
    near_bg[confident_fg > 0] = 0
    n_bg, bg_labels = cv2.connectedComponents(near_bg, 8)
    edge_labels = np.unique(np.concatenate((bg_labels[0], bg_labels[-1], bg_labels[:, 0], bg_labels[:, -1])))
    connected_bg = np.isin(bg_labels, edge_labels[edge_labels != 0])
    # Exact/near-exact backdrop is background even when an outline encloses it;
    # this clears flat-color pockets between die-cut elements.
    shade, shadow = _shaded_background(rgb, bg)
    if image.shape[2] == 4:
        shade &= image[..., 3] > 16
        shadow &= image[..., 3] > 16
    # Exclude only the confident foreground itself, not its 1 px seal: the
    # shadow sits right against the white outline and cannot cross it.
    shade &= delta <= 110
    colourful = float(bg.max() - bg.min()) >= SHADOW_MIN_CHROMA
    caption = np.zeros(delta.shape, bool)
    if pocket_cleanup:
        if colourful:
            caption = _caption_pixels((delta <= 16) | shade, delta <= 72, delta)
        connected_bg |= (delta <= 16) & ~caption
        pocket = _enclosed_background_pockets(bg_labels, edge_labels, delta)
    else:
        pocket = np.zeros(delta.shape, bool)
    # Drop-shadow handling (see SHADE_*): a shaded rim touching the exterior.
    exterior0 = np.isin(bg_labels, edge_labels[edge_labels != 0])
    rim_zone = cv2.dilate(exterior0.astype(np.uint8),
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * SHADE_RIM_PX + 1,) * 2)) > 0
    rim_candidate = exterior0 | (shade & rim_zone)
    rim_count, rim_labels = cv2.connectedComponents(rim_candidate.astype(np.uint8), 8)
    rim_keep = np.unique(rim_labels[exterior0])
    shaded_rim = np.isin(rim_labels, rim_keep[rim_keep != 0]) & ~exterior0
    if not shadow_rim:
        shaded_rim = np.zeros(delta.shape, bool)
    seeded = np.zeros(delta.shape, bool)
    if background_seeds:
        candidate = (((delta <= 72) | shade) & (delta <= 110)).astype(np.uint8)
        if image.shape[2] == 4:
            candidate &= (image[..., 3] > 16).astype(np.uint8)
        _, seed_labels = cv2.connectedComponents(candidate, 8)
        chosen = set()
        for x, y, radius in background_seeds:
            disc = protect_disc_mask(delta.shape, [(x, y, radius)])
            chosen.update(int(v) for v in np.unique(seed_labels[disc]) if v)
        if chosen:
            seeded = np.isin(seed_labels, list(chosen))
    seeded &= ~(connected_bg | pocket | shaded_rim)   # report only what the marks added
    pocket = pocket | seeded
    connected_bg |= pocket | shaded_rim
    protected = protect_disc_mask(delta.shape, protect)
    if image.shape[2] == 4:
        protected &= image[..., 3] > 16
    connected_bg &= ~protected
    raw_foreground = (~connected_bg).astype(np.uint8)
    # Closing may seal pinholes, but must not join two substantial stickers.
    closed_foreground = cv2.morphologyEx(raw_foreground, cv2.MORPH_CLOSE,
                                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    min_area = max(400, int(h * w * .002))
    def substantial_count(binary):
        _, _, component_stats, _ = cv2.connectedComponentsWithStats(binary, 8)
        return sum(int(row[cv2.CC_STAT_AREA]) >= min_area and
                   int(row[cv2.CC_STAT_WIDTH]) >= 24 and
                   int(row[cv2.CC_STAT_HEIGHT]) >= 24 for row in component_stats[1:])
    preserve_separation = substantial_count(raw_foreground) > substantial_count(closed_foreground)
    if preserve_separation:
        _, owner = cv2.connectedComponents(raw_foreground, 8)
        pending = np.argwhere((closed_foreground > 0) & (raw_foreground == 0))
        if len(pending) > 50000:
            foreground = raw_foreground
            cleanup = 'raw_to_avoid_merge'
        else:
            for _ in range(5):
                remaining = []
                changed = False
                for py, px in pending:
                    nearby = np.unique(owner[max(0, py - 1):py + 2, max(0, px - 1):px + 2])
                    nearby = nearby[nearby != 0]
                    if len(nearby) == 1:
                        owner[py, px] = nearby[0]
                        changed = True
                    elif not len(nearby):
                        remaining.append((py, px))
                if not changed or not remaining:
                    break
                pending = remaining
            foreground = (owner > 0).astype(np.uint8)
            if substantial_count(foreground) != substantial_count(raw_foreground):
                foreground = raw_foreground
                cleanup = 'raw_to_avoid_merge'
            else:
                cleanup = 'closed_without_merge'
    else:
        foreground = closed_foreground
        cleanup = 'closed'
    # Closing must not refill sheet background: exterior near-background,
    # enclosed flat pockets, and exact sheet-colour pixels joined to either
    # (e.g. 1 px strands beside a white outline that the seal step protected).
    # Isolated exact-colour pinholes inside artwork keep the closing refill.
    exterior = exterior0 | shaded_rim
    known_bg = exterior | pocket
    reach_count, reach = cv2.connectedComponents(((delta <= 16) | known_bg).astype(np.uint8), 8)
    reach_labels = np.unique(reach[known_bg])
    no_refill = np.isin(reach, reach_labels[reach_labels != 0])
    pocket_pixels_restored = int(np.count_nonzero(foreground[pocket]))
    background_refill_prevented = int(np.count_nonzero(foreground[no_refill]))
    foreground = (((foreground > 0) & ~no_refill) | protected).astype(np.uint8)
    joined_shadow = np.zeros(delta.shape, bool)
    if pocket_cleanup and shadow_rim and colourful:
        joined_shadow = _joined_shadow(foreground, shadow & ~caption) & ~protected
        cleared = foreground.copy(); cleared[joined_shadow] = 0
        if substantial_count(cleared) == substantial_count(foreground):
            foreground = cleared
        else:
            joined_shadow[:] = False
    count, labels, stats, _ = cv2.connectedComponentsWithStats(foreground, 8)
    regions = []
    for label in range(1, count):
        x, y, rw, rh, area = map(int, stats[label])
        if area < min_area or rw < 24 or rh < 24:
            continue
        mask = (labels[y:y+rh, x:x+rw] == label).astype(np.uint8) * 255
        regions.append(((x, y, rw, rh), mask, area))
    regions, recovered_seams = _recover_bridged_regions(_reading_order(regions))
    rects = [r for r, _, _ in regions]
    masks = [m for _, m, _ in regions]
    ambiguous_pixels = int(np.count_nonzero((delta > 16) & (delta <= 72) & (~connected_bg)))
    overlaps = _bounds_overlap_significantly(rects)
    sheet_like = ((delta <= 16) | shadow) & ~protected & ~caption
    leftover = [_leftover_background(mask, sheet_like[y:y+rh, x:x+rw]) if colourful else 0
                for (x, y, rw, rh), mask in zip(rects, masks)]
    report={'mode':'unframed','uniformity': uniformity,'background_rgb': bg.astype(int).tolist(),
            'region_count': len(rects), 'expected_count': int(expected_count),
            'overlap': overlaps, 'areas': [a for _, _, a in regions],
            'ambiguous_background_pixels': ambiguous_pixels,
            'segmentation_cleanup': cleanup,
            'enclosed_background_pixels': int(np.count_nonzero(pocket)),
            'shaded_rim_pixels': int(np.count_nonzero(shaded_rim)),
            'joined_shadow_pixels': int(np.count_nonzero(joined_shadow)),
            'leftover_background': leftover,
            'protected_pixels': int(np.count_nonzero(protected)),
            'background_seed_pixels': int(np.count_nonzero(seeded & ~protected)),
            'pocket_cleanup': bool(pocket_cleanup), 'shadow_rim': bool(shadow_rim),
            'enclosed_background_refill_prevented': pocket_pixels_restored,
            'background_refill_prevented': background_refill_prevented,
            'recovered_bridge_seams': recovered_seams}
    report['status']=analysis_status(report,expected_count)
    report['reason']=analysis_reason(report,expected_count)
    return rects, masks, report
