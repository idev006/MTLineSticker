"""Remove a known flat sheet background from Unframed silhouette edges.

Unframed segmentation produces a hard 0/255 mask. Anti-aliased pixels on the
outer edge of the artwork (typically the white die-cut outline) were already
blended with the sheet background in the source, so a hard mask keeps them as
opaque tinted pixels, e.g. a pink rim from a magenta sheet. Resizing then
spreads that rim into a visible halo.

Each edge-band pixel C is modelled as ``a*F + (1-a)*B``: B is the measured sheet
background and F the nearby interior colour propagated outward. Only pixels
lying on that mixing line are changed, alpha is never increased, and pixels
whose local artwork colour is close to the background are left alone.
"""
from __future__ import annotations

import cv2
import numpy as np

EDGE_BAND = 3
MIN_FOREGROUND_SEPARATION = 120.0
MAX_MIX_RESIDUAL = 30.0
MIN_BACKGROUND_SHARE = 0.02
# Edge pixels this close to the sheet colour (max channel difference, the same
# threshold Unframed segmentation uses) are sheet halo when the artwork right
# behind them is clearly not sheet-coloured.
NEAR_BACKGROUND_DELTA = 72.0
HALO_FOREGROUND_DELTA = 160.0


def unmix_edge_rgba(rgba: np.ndarray, background_rgb, band: int = EDGE_BAND) -> tuple[np.ndarray, int]:
    """Return (RGBA with decontaminated edge, number of pixels changed)."""
    if rgba.ndim != 3 or rgba.shape[2] != 4:
        raise ValueError('expected RGBA artwork')
    alpha = rgba[..., 3].astype(np.float32)
    if not np.any(alpha == 0) or not np.any(alpha > 0):
        return rgba.copy(), 0
    rgb = rgba[..., :3].astype(np.float32)
    background = np.asarray(background_rgb, np.float32).reshape(3)
    kernel = np.ones((2 * band + 1, 2 * band + 1), np.uint8)
    # Outside the crop counts as transparent: Unframed crops end exactly at the
    # silhouette's top/bottom, and those outermost rows are edge pixels too.
    edge = (alpha > 0) & (cv2.dilate((alpha == 0).astype(np.uint8), kernel,
                                     borderType=cv2.BORDER_CONSTANT, borderValue=1) > 0)
    interior = (alpha == 255) & ~edge
    if not interior.any():
        return rgba.copy(), 0
    # Local artwork colour = colour of the nearest interior pixel. A blurred
    # average would mix a white outline into nearby pink artwork, and pink lies
    # on the white-to-magenta line, so pink art would be whitened.
    _, labels = cv2.distanceTransformWithLabels((~interior).astype(np.uint8), cv2.DIST_L2, 5,
                                                labelType=cv2.DIST_LABEL_PIXEL)
    seeds = np.flatnonzero(interior.ravel())  # labels follow row-major order of zero pixels
    foreground = rgb.reshape(-1, 3)[seeds[labels.ravel() - 1]].reshape(rgb.shape)
    distance = cv2.distanceTransform((~interior).astype(np.uint8), cv2.DIST_L2, 5)
    supported = distance <= band + 3
    direction = background - foreground
    length_sq = (direction * direction).sum(axis=2)
    share = np.clip(((rgb - foreground) * direction).sum(axis=2) / np.maximum(length_sq, 1.0), 0.0, 1.0)
    residual = np.linalg.norm(rgb - (foreground + share[..., None] * direction), axis=2)
    selected = (edge & supported & (np.sqrt(length_sq) >= MIN_FOREGROUND_SEPARATION)
                & (residual <= MAX_MIX_RESIDUAL) & (share > MIN_BACKGROUND_SHARE))
    # Off-line halo: some generated sheets ring the outline with a darker or
    # greyer sheet colour that is not a clean blend, so the mixing test above
    # rejects it. Pink artwork reaching the edge is protected because the
    # artwork behind it is itself close to the sheet colour.
    pixel_delta = np.abs(rgb - background).max(axis=2)
    artwork_delta = np.abs(foreground - background).max(axis=2)
    halo = (edge & supported & ~selected & (pixel_delta <= NEAR_BACKGROUND_DELTA)
            & (artwork_delta >= HALO_FOREGROUND_DELTA))
    if not selected.any() and not halo.any():
        return rgba.copy(), 0
    coverage = 1.0 - share
    new_alpha = np.minimum(alpha, np.round(coverage * 255.0))
    clean = np.clip((rgb - share[..., None] * background) / np.maximum(coverage, 1e-3)[..., None], 0, 255)
    out = rgba.copy()
    out[selected, 3] = new_alpha[selected].astype(np.uint8)
    out[selected, :3] = np.round(clean[selected]).astype(np.uint8)
    hidden = (selected & (out[..., 3] <= 2)) | halo
    out[hidden] = 0
    return out, int(selected.sum() + halo.sum())


def apply_unframed_mask(crop: np.ndarray, mask: np.ndarray, background_rgb=None,
                        unmix: bool = True) -> tuple[np.ndarray, int]:
    """Apply an Unframed silhouette mask to a BGR/BGRA crop.

    Shared by full-sheet Run and single-sticker Preview so both stay identical.
    Edge unmix runs only when enabled and a flat background colour is known.
    """
    out = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA) if crop.shape[2] == 3 else crop.copy()
    out[..., 3] = cv2.bitwise_and(out[..., 3], mask)
    # Hidden source RGB can contain bright sheet debris. Clear it wherever the
    # silhouette mask makes a pixel transparent.
    out[out[..., 3] == 0, :3] = 0
    if not unmix or background_rgb is None:
        return out, 0
    rgba = cv2.cvtColor(out, cv2.COLOR_BGRA2RGBA)
    rgba, changed = unmix_edge_rgba(rgba, background_rgb)
    return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA), changed
