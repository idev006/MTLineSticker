from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple, Dict, Any
import json, hashlib

import cv2
import numpy as np
from PIL import Image
from .background import validate_guidance, resolve_guidance, guided_background


from .crop_risk import crop_risk
from .png_io import save_png


class EngineProcessingError(ValueError):
    """Processing error with sanitized analysis/AI evidence for UI reporting."""
    def __init__(self,message,analysis_report=None):
        super().__init__(message); self.analysis_report=analysis_report or {}

    def __reduce__(self):
        return (type(self),(str(self),self.analysis_report))


@dataclass
class EngineConfig:
    analysis_mode: str = 'grid'
    ai_mode: str = 'off'
    frame_cut_method: str = 'legacy_color'
    frame_clearance: int = 1
    crop_separate_sides: bool = False
    crop_top: int = 0
    crop_right: int = 0
    crop_bottom: int = 0
    crop_left: int = 0
    frame_hue_tolerance: int = 12
    frame_cleanup_band: int = 48
    remove_printed_frame: bool = True
    background_mode: str = 'remove'
    alpha_haze_cleanup: bool = False
    alpha_haze_threshold: int = 48
    alpha_haze_guard: int = 2
    output_mode: str = 'line_sticker'
    remove_frame_numbers: bool = False
    output_width: int = 370
    output_height: int = 320
    inner_border_crop: int = 8
    bg_tolerance: int = 42
    bg_softness: int = 18
    fit_margin: int = 10
    edge_spill_tolerance: int = 150
    edge_spill_radius: int = 0
    final_edge_cleanup_radius: int = 0
    clean_edge_strength: int = 0
    clean_edge_radius: int = 2
    background_guidance: list = field(default_factory=list)
    scoped_cleanup: list = field(default_factory=list)
    # Unframed flat-background sheets: decontaminate the background colour from
    # the hard mask edge (e.g. a pink rim from a magenta sheet). Default on.
    unframed_edge_unmix: bool = True
    # Unframed segmentation switches (whole sheet). Turn off when the rule
    # removes artwork that happens to be sheet-coloured.
    unframed_pocket_cleanup: bool = True
    unframed_shadow_rim: bool = True


def unframed_options(config, source_sha256, sticker_configs=()):
    """Keyword arguments for detect_unframed_regions from a sheet's settings.

    Protect marks made in the background picker are sheet coordinates, so they
    apply to segmentation whatever sticker they were drawn on. They may be
    stored on the sheet or on a sticker override, so both are collected.
    """
    marks = {'protect': [], 'background': []}
    sources = (config, *sticker_configs)
    if callable(source_sha256):   # hash the sheet file only when marks exist
        has_marks = any(c.background_guidance for c in sources)
        source_sha256 = source_sha256() if has_marks else None
    for source in sources:
        for p in source.background_guidance:
            mark = (p['x'], p['y'], p['radius'])
            kind = marks.get(p.get('kind', 'background'))
            if kind is not None and p.get('source_sha256') == source_sha256 and mark not in kind:
                kind.append(mark)
    return {'protect': marks['protect'], 'background_seeds': marks['background'],
            'pocket_cleanup': config.unframed_pocket_cleanup, 'shadow_rim': config.unframed_shadow_rim}


class StickerEngine:
    """Deterministic static-sticker image engine for bordered contact sheets.

    Background removal is deliberately conservative: only background-colored
    pixels connected to a frame edge may become transparent. This prevents the
    destructive mottling seen when a global color threshold is applied to
    foreground textures that happen to resemble the background color.
    """

    def __init__(self, config: EngineConfig | None = None):
        self.config = config or EngineConfig()
        if self.config.analysis_mode not in ('grid', 'unframed'):
            raise ValueError('Invalid sheet analysis mode')
        if self.config.ai_mode not in ('off', 'on', 'auto'):
            raise ValueError('Invalid AI assist mode')
        if self.config.frame_cut_method not in ('inner_edge','inner_connected','fixed_inset','legacy_color'):
            raise ValueError('Invalid frame cut method')
        if type(self.config.frame_clearance) is not int or not 1 <= self.config.frame_clearance <= 3:
            raise ValueError('Frame clearance must be 1-3 px')
        from .frame_geometry import validate_crop_options
        validate_crop_options(self.config)
        from .alpha_haze import validate_haze_options
        validate_haze_options(self.config)
        validate_guidance(self.config.background_guidance)
        from .scoped_cleanup import validate_rules
        validate_rules(self.config.scoped_cleanup)
        from .background_mode import MODES
        if self.config.background_mode not in MODES: raise ValueError('Invalid background mode')
        for name in ('unframed_edge_unmix', 'unframed_pocket_cleanup', 'unframed_shadow_rim'):
            if type(getattr(self.config, name)) is not bool:
                raise ValueError(f'{name} must be on or off')
        if self.config.output_mode not in ('frame_crop', 'line_sticker'):
            raise ValueError('invalid output mode')
        if self.config.inner_border_crop < 0 or self.config.bg_tolerance < 0 or self.config.bg_softness < 0:
            raise ValueError('border inset and background thresholds must be nonnegative')

    def process_folder(self, input_dir: str | Path, output_dir: str | Path,
                       patterns: Tuple[str, ...] = ('.png', '.jpg', '.jpeg')) -> Dict[str, Any]:
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        sheets = sorted([p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in patterns])
        report = {
            'input_dir': str(input_dir), 'output_dir': str(output_dir), 'sheets': [],
            'totals': {'sheets': 0, 'frames_detected': 0, 'stickers_exported': 0}
        }
        global_idx = 1
        for sheet in sheets:
            if sheet.name.startswith('._'):
                continue
            sheet_out = output_dir / sheet.stem
            sheet_out.mkdir(exist_ok=True)
            sheet_report = self.process_sheet(sheet, sheet_out, start_index=global_idx)
            report['sheets'].append(sheet_report)
            report['totals']['sheets'] += 1
            report['totals']['frames_detected'] += sheet_report['frames_detected']
            report['totals']['stickers_exported'] += sheet_report['stickers_exported']
            global_idx += sheet_report['stickers_exported']
        (output_dir / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        return report

    def process_sheet(self, sheet_path: str | Path, output_dir: str | Path, start_index: int = 1,
                      frame_configs=None, expected_count: int = 0,
                      expected_mask_sha256: str = '') -> Dict[str, Any]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        image = read_color_image(sheet_path)
        if image is None:
            raise ValueError(f'cannot read image: {sheet_path}')
        if self.config.analysis_mode == 'unframed':
            from .unframed_detection import detect_unframed_regions, masks_sha256
            rects, unframed_masks, analysis_report = detect_unframed_regions(
                image, expected_count, **unframed_options(self.config, lambda: sha256_file(Path(sheet_path)),
                                                          (frame_configs or {}).values()))
            analysis_report['mask_sha256']=masks_sha256(unframed_masks)
            inferred_rects = []
            if expected_mask_sha256 and analysis_report['mask_sha256'] != expected_mask_sha256:
                raise EngineProcessingError('Unframed masks changed since Inspect; inspect the sheet again',analysis_report)
        else:
            rects, inferred_rects = self.detect_frame_diagnostics(image)
            unframed_masks = None
            analysis_report = {'status': 'ok', 'mode': 'grid'}
        inferred_set = set(inferred_rects)
        ai_review = None
        from .openrouter_client import should_invoke
        should_review_ai = should_invoke(self.config.ai_mode,
            local_status=analysis_report.get('status', 'ok'),
            uniformity=analysis_report.get('uniformity', 1.0),
            overlap=analysis_report.get('overlap', False), inferred=bool(inferred_rects),
            ambiguous_pixels=analysis_report.get('ambiguous_background_pixels', 0))
        ai_triggers=[]
        if self.config.ai_mode=='on': ai_triggers=['mode_on']
        elif self.config.ai_mode=='auto':
            if analysis_report.get('status','ok')!='ok': ai_triggers.append('local_status_not_ok')
            if analysis_report.get('uniformity',1.0)<.90: ai_triggers.append('border_uniformity_below_0.90')
            if analysis_report.get('overlap',False): ai_triggers.append('candidate_overlap')
            if inferred_rects: ai_triggers.append('inferred_grid_frame')
            if analysis_report.get('ambiguous_background_pixels',0)>=500: ai_triggers.append('ambiguous_pixels_at_least_500')
        if should_review_ai:
            from .openrouter_client import review_sheet
            try:
                ai_review = review_sheet(sheet_path, self.config.ai_mode)
            except Exception as exc:
                if self.config.ai_mode == 'on':
                    ai_review = {'status':'failed','mode':self.config.ai_mode,'warning':str(exc),
                                 'trigger_reasons':ai_triggers}
                    analysis_report['ai_review']=ai_review
                    raise EngineProcessingError(f'OpenRouter review failed: {exc}',analysis_report) from exc
                ai_review = {'status': 'unavailable', 'mode':self.config.ai_mode,
                             'warning': str(exc),'trigger_reasons':ai_triggers}
            ai_review.setdefault('mode',self.config.ai_mode)
            ai_review['trigger_reasons']=ai_triggers
            # AI feedback is advisory; it never mutates the local mask or cuts.
            analysis_report['ai_review'] = ai_review
        else:
            analysis_report['ai_review']={'status':'not_requested','mode':self.config.ai_mode,
                'reason':'AI mode is Off' if self.config.ai_mode=='off' else 'Auto triggers were not met',
                'trigger_reasons':[]}
        # Unframed segmentation must pass the local confidence gate on every
        # entry path. An advisory AI response cannot authorize unsafe regions.
        if self.config.analysis_mode == 'unframed' and analysis_report.get('status') != 'ok':
            detail = analysis_report.get('reason') or analysis_report.get('message') or 'segmentation requires review'
            advisory = f'; OpenRouter advisory: {ai_review.get("response", ai_review.get("warning", ""))}' if ai_review else ''
            raise EngineProcessingError(f'unframed analysis blocked ({detail}): {sheet_path}{advisory}',analysis_report)
        if not rects:
            detail = f'; OpenRouter advisory: {ai_review.get("response", ai_review.get("warning", ""))}' if ai_review else ''
            raise EngineProcessingError(f'no sticker frames detected: {sheet_path}{detail}',analysis_report)
        if frame_configs and any(order < 1 or order > len(rects) for order in frame_configs):
            raise ValueError('Frame override refers to a sticker not present in this sheet')

        items = []
        source_sha256 = sha256_file(Path(sheet_path))
        idx = start_index
        for order, (x, y, w, h) in enumerate(rects, start=1):
            renderer = StickerEngine(frame_configs[order]) if frame_configs and order in frame_configs else self
            config = renderer.config
            crop_x,crop_y,crop_w,crop_h = renderer.crop_rect(image,(x,y,w,h))
            crop = image[crop_y:crop_y+crop_h, crop_x:crop_x+crop_w].copy()
            raw_crop = crop.copy()
            edge_unmix_pixels = 0
            if unframed_masks is not None:
                from .edge_unmix import apply_unframed_mask
                crop, edge_unmix_pixels = apply_unframed_mask(
                    crop, unframed_masks[order-1], analysis_report.get('background_rgb'),
                    config.unframed_edge_unmix)
            out_name = f'{idx:02d}.png'
            out_path = output_dir / out_name
            if config.output_mode == 'frame_crop':
                output = cv2.cvtColor(crop, cv2.COLOR_BGRA2RGBA if crop.shape[2]==4 else cv2.COLOR_BGR2RGB)
                out_bytes, out_sha256 = save_png(output, out_path)
                output_size = [int(crop_w), int(crop_h)]
                cut_record = {}
            elif config.output_mode == 'line_sticker':
                artwork, source_bg = renderer._render_frame_artwork(
                    crop, source_sha256, order, [crop_x,crop_y,crop_w,crop_h], image[y:y+h,x:x+w])
                cut_dir = output_dir / 'cut'
                cut_dir.mkdir(exist_ok=True)
                cut_path = cut_dir / out_name
                cut_bytes, cut_sha256 = save_png(artwork, cut_path, 'RGBA')
                output = renderer.fit_to_canvas(
                    artwork, config.output_width, config.output_height, config.fit_margin, source_bg=source_bg)
                out_bytes, out_sha256 = save_png(output, out_path, 'RGBA')
                underlay = renderer.render_underlay(raw_crop, config.output_width, config.output_height, config.fit_margin)
                if underlay is not None:
                    (output_dir / 'underlay').mkdir(exist_ok=True)
                    save_png(underlay, output_dir / 'underlay' / out_name, 'RGBA')
                output_size = [config.output_width, config.output_height]
                cut_record = {
                    'cut_output_file': f'cut/{out_name}',
                    'cut_output_size': [int(artwork.shape[1]), int(artwork.shape[0])],
                    'cut_file_size_bytes': cut_bytes,
                    'cut_sha256': cut_sha256,
                }
            else:
                raise ValueError(f'unknown output mode: {self.config.output_mode}')
            items.append({
                'frame_cut_method': config.frame_cut_method,
                'frame_clearance': config.frame_clearance,
                'frame_pixels_removed': getattr(renderer,'frame_pixels_removed',0),
                'scoped_pixels_removed': getattr(renderer,'scoped_pixels_removed',0),
                'corner_components_removed': getattr(renderer,'corner_components_removed',0),
                'corner_pixels_removed': getattr(renderer,'corner_pixels_removed',0),
                'detached_frame_components_removed': getattr(renderer,'detached_frame_components_removed',0),
                'detached_frame_pixels_removed': getattr(renderer,'detached_frame_pixels_removed',0),
                'background_decision': getattr(renderer,'background_decision',('preserve','Frame crop')),
                'haze_report': getattr(renderer,'haze_report',None),
                'edge_unmix_pixels': edge_unmix_pixels,
                'index': idx, 'frame_order': order,
                'frame_rect': [int(x), int(y), int(w), int(h)],
                'frame_inferred': (x,y,w,h) in inferred_set,
                'crop_risk': crop_risk(image,(crop_x,crop_y,crop_w,crop_h)),
                'crop_rect': [int(crop_x), int(crop_y), int(crop_w), int(crop_h)],
                'output_file': out_name,
                'output_size': output_size,
                'file_size_bytes': out_bytes,
                'sha256': out_sha256,
            } | cut_record)
            idx += 1

        sheet_report = {
            'sheet': Path(sheet_path).name,
            'sheet_size': list(Image.open(sheet_path).size),
            'output_mode': self.config.output_mode,
            'frames_detected': len(rects), 'stickers_exported': len(items), 'stickers': items,
            'inferred_frame_rects': [list(map(int,rect)) for rect in inferred_rects],
            'analysis_mode': self.config.analysis_mode,
            'analysis': analysis_report,
        }
        (output_dir / 'sheet_report.json').write_text(json.dumps(sheet_report, ensure_ascii=False, indent=2), encoding='utf-8')
        return sheet_report

    def crop_rect(self, image, rect):
        x,y,w,h=rect
        if self.config.analysis_mode == 'unframed':
            return x,y,w,h
        if self.config.frame_cut_method in ('inner_edge','inner_connected'):
            from .frame_geometry import inner_bounds
            left,top,right,bottom=inner_bounds(image[y:y+h,x:x+w],self.config.frame_clearance)
        else:
            inset=0 if self.config.crop_separate_sides else self.config.inner_border_crop
            left,top,right,bottom=inset,inset,w-inset,h-inset
        if self.config.crop_separate_sides:
            left+=self.config.crop_left; top+=self.config.crop_top
            right-=self.config.crop_right; bottom-=self.config.crop_bottom
        if left>=right or top>=bottom:
            raise ValueError('Crop settings leave no artwork area; reduce the side insets')
        return x+left,y+top,right-left,bottom-top

    def detect_frames(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        return self.detect_frame_diagnostics(image)[0]

    def detect_frame_diagnostics(self, image: np.ndarray):
        if self.config.analysis_mode == 'unframed':
            from .unframed_detection import detect_unframed_regions
            # Callers that know the sheet set self.source_sha256 so protect
            # marks are applied; without it only the switches apply.
            options = unframed_options(self.config, getattr(self, 'source_sha256', None))
            rects, _, report = detect_unframed_regions(image, **options)
            if report['status'] != 'ok':
                raise ValueError('Unframed analysis requires review: ' + str(report))
            return rects, []
        from .frame_detection import detect_ink_frames_with_diagnostics
        return detect_ink_frames_with_diagnostics(image)

    def render_frame(self, crop, source_sha256, frame_order, crop_rect, frame_reference=None):
        artwork, source_bg = self._render_frame_artwork(
            crop, source_sha256, frame_order, crop_rect, frame_reference)
        return self.fit_to_canvas(
            artwork, self.config.output_width, self.config.output_height,
            self.config.fit_margin, source_bg=source_bg)

    def render_frame_artwork(self, crop, source_sha256, frame_order, crop_rect, frame_reference=None):
        """Return processed RGBA artwork before placement on a fixed canvas."""
        artwork, _ = self._render_frame_artwork(
            crop, source_sha256, frame_order, crop_rect, frame_reference)
        return artwork

    def _render_frame_artwork(self, crop, source_sha256, frame_order, crop_rect, frame_reference=None):
        from .background_mode import decide_background,preserved_rgba
        self.background_decision=decide_background(crop,self.config.background_mode)
        guidance = resolve_guidance(self.config.background_guidance, source_sha256, frame_order, crop_rect,
                                    by_position=self.config.analysis_mode == 'unframed')
        from .alpha_haze import clean_alpha_haze
        crop,self.haze_report=clean_alpha_haze(crop,self.config.alpha_haze_threshold,
            self.config.alpha_haze_guard,guidance[2],
            enabled=self.config.alpha_haze_cleanup and self.config.background_mode=='auto')
        if self.config.alpha_haze_cleanup and self.config.background_mode!='auto':
            self.haze_report['status']='bypassed_'+self.config.background_mode
        self.scoped_pixels_removed=0
        if self.config.scoped_cleanup:
            from .scoped_cleanup import apply_cleanup
            crop,self.scoped_pixels_removed=apply_cleanup(crop,self.config.scoped_cleanup,
                source_sha256,frame_order,crop_rect,guidance[2])
        self.frame_pixels_removed=0
        self.corner_components_removed=0; self.corner_pixels_removed=0
        self.detached_frame_components_removed=0; self.detached_frame_pixels_removed=0
        if self.config.frame_cut_method=='inner_connected':
            from .frame_geometry import clean_connected_rule
            crop,self.frame_pixels_removed=clean_connected_rule(
                crop,frame_reference,self.config.frame_clearance,guidance[2],
                extra=(self.config.crop_left,self.config.crop_top,self.config.crop_right,self.config.crop_bottom)
                    if self.config.crop_separate_sides else (0,0,0,0),
                hue_tolerance=self.config.frame_hue_tolerance,band_limit=self.config.frame_cleanup_band)
        # Both legacy cleanup passes measure the same untouched frame reference;
        # measure it once. Without a reference each pass keeps its own source.
        frame_colors=None
        if (self.config.remove_printed_frame and self.config.frame_cut_method=='legacy_color'
                and frame_reference is not None):
            from .frame_cleanup import measured_frame_colors
            frame_colors=measured_frame_colors(frame_reference)
        if self.config.remove_printed_frame and self.config.frame_cut_method=='legacy_color':
            from .frame_cleanup import clean_printed_frame
            crop,self.frame_pixels_removed=clean_printed_frame(crop,frame_reference,guidance[2],frame_colors)
        if self.background_decision[0]!='remove':
            rgba=preserved_rgba(crop)
            if self.config.remove_frame_numbers and self.config.background_mode!='keep':
                from .corner_cleanup import remove_corner_badges
                rgba,self.corner_components_removed,self.corner_pixels_removed=remove_corner_badges(rgba)
            if self.config.remove_printed_frame and self.config.frame_cut_method=='legacy_color' and not guidance[2]:
                from .frame_cleanup import clean_detached_frame_fragments
                rgba,self.detached_frame_components_removed,self.detached_frame_pixels_removed=clean_detached_frame_fragments(
                    rgba,frame_reference if frame_reference is not None else crop,frame_colors)
            origin=(0,0)
            if crop.shape[2]==4:
                ys,xs=np.where(crop[...,3]>0)
                if len(xs): origin=(int(xs.min()),int(ys.min()))
            self._capture_comparison(rgba,crop.shape,origin)
            x0,y0,x1,y1=trim_box(rgba); self.artwork_box=(x0,y0,x1,y1)
            return rgba[y0:y1,x0:x1].copy(), None
        rgba = self.extract_sticker_rgba(crop, False, guidance)
        if self.config.remove_frame_numbers:
            from .corner_cleanup import remove_corner_badges
            rgba,self.corner_components_removed,self.corner_pixels_removed=remove_corner_badges(rgba)
        if self.config.remove_printed_frame and self.config.frame_cut_method=='legacy_color' and not guidance[2]:
            from .frame_cleanup import clean_detached_frame_fragments
            rgba,self.detached_frame_components_removed,self.detached_frame_pixels_removed=clean_detached_frame_fragments(
                rgba,frame_reference if frame_reference is not None else crop,frame_colors)
        self._capture_comparison(rgba,crop.shape,self.extraction_origin)
        source_bg=None if guidance[2] else estimate_bg_color(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        x0,y0,x1,y1=trim_box(rgba); ox,oy=self.extraction_origin
        self.artwork_box=(ox+x0,oy+y0,ox+x1,oy+y1)
        return rgba[y0:y1,x0:x1].copy(), source_bg

    def _capture_comparison(self,rgba,shape,origin):
        """Reconstruct crop coordinates for read-only inspection, before canvas resize."""
        if not getattr(self,'capture_comparison',False): return
        x,y=origin; h,w=rgba.shape[:2]
        self.source_aligned_rgba=np.zeros((*shape[:2],4),np.uint8)
        self.source_aligned_rgba[y:y+h,x:x+w]=rgba

    def extract_sticker_rgba(self, frame_bgr: np.ndarray, remove_frame_number: bool = False, guidance=None) -> np.ndarray:
        frame = frame_bgr.copy()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        if remove_frame_number:
            rgb = self._remove_frame_number(rgb)

        bg = estimate_bg_color(rgb)
        dist = color_distance(rgb, bg)
        high = float(self.config.bg_tolerance + self.config.bg_softness)
        colors, seeds, protected = guidance or ([], [], [])
        dist, outside, protection = guided_background(rgb, dist, high, colors, seeds, protected)

        alpha = np.full(dist.shape, 255, dtype=np.uint8)
        low = max(1.0, float(self.config.bg_tolerance - self.config.bg_softness))
        soft = np.clip((dist - low) / max(1.0, high - low), 0.0, 1.0)
        alpha[outside > 0] = np.round(soft[outside > 0] * 255.0).astype(np.uint8)
        alpha = suppress_edge_spill(alpha, dist, self.config.edge_spill_tolerance, self.config.edge_spill_radius, rgb, bg)

        rgb_clean = rgb.copy()
        from .edge_clean import clean_white_edge
        rgb_clean, alpha = clean_white_edge(rgb_clean, alpha, [bg, *colors], protection,
                                            self.config.clean_edge_strength, self.config.clean_edge_radius)
        alpha[protection] = 255
        rgb_clean[protection] = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)[protection]
        if frame_bgr.shape[2]==4: alpha=np.minimum(alpha,frame_bgr[...,3])
        rgb_clean[alpha <= 2] = 0

        ys, xs = np.where(alpha > 2)
        self.extraction_origin=(0,0)
        if not len(xs):
            return np.dstack([rgb_clean, alpha])
        pad = 2
        x0, x1 = max(0, xs.min()-pad), min(rgb.shape[1], xs.max()+1+pad)
        y0, y1 = max(0, ys.min()-pad), min(rgb.shape[0], ys.max()+1+pad)
        self.extraction_origin=(int(x0),int(y0))
        return np.dstack([rgb_clean[y0:y1, x0:x1], alpha[y0:y1, x0:x1]])

    def _sheet_has_frame_numbers(self, image: np.ndarray, rects: list[tuple[int, int, int, int]]) -> bool:
        scores=[]; c=self.config.inner_border_crop
        for x,y,w,h in rects:
            frame=image[y+c:y+h-c, x+c:x+w-c]
            if frame.size == 0: continue
            gray=cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            band=gray[:min(22,gray.shape[0]), min(60,gray.shape[1]):]
            scores.append(int((band < 100).sum()))
        return bool(scores) and float(np.median(scores)) < 60.0

    def _remove_frame_number(self, rgb: np.ndarray) -> np.ndarray:
        bg = estimate_bg_color(rgb)
        h, w, _ = rgb.shape
        rgb[:min(42,h), :min(55,w)] = bg
        return rgb

    def fit_to_canvas(self, rgba: np.ndarray, out_w: int, out_h: int, margin: int, source_bg: np.ndarray | None = None) -> np.ndarray:
        h, w = rgba.shape[:2]
        if h <= 0 or w <= 0:
            raise ValueError('empty RGBA sticker')
        if margin < 0 or out_w <= margin * 2 or out_h <= margin * 2:
            raise ValueError('invalid output canvas margin')
        new_w, new_h, x, y = canvas_geometry(w, h, out_w, out_h, margin)
        resized = resize_rgba_premultiplied(rgba, (new_w, new_h))
        if source_bg is not None:
            resized = final_edge_cleanup(resized, source_bg, self.config.final_edge_cleanup_radius)
        canvas = np.zeros((out_h, out_w, 4), dtype=np.uint8)
        canvas[y:y+new_h, x:x+new_w] = resized
        return canvas

    def render_underlay(self, raw_crop: np.ndarray, out_w: int, out_h: int, margin: int):
        """Unmasked source pixels aligned with the prepared canvas output.

        The image editor's restore-from-source brush paints these back where
        segmentation or cleanup removed artwork. Uses the artwork box recorded
        by the last _render_frame_artwork call, so it matches that output.
        """
        box = getattr(self, 'artwork_box', None)
        if box is None:
            return None
        x0, y0, x1, y1 = box
        region = raw_crop[y0:y1, x0:x1]
        if region.size == 0:
            return None
        rgba = cv2.cvtColor(region, cv2.COLOR_BGRA2RGBA if region.shape[2] == 4 else cv2.COLOR_BGR2RGBA)
        new_w, new_h, x, y = canvas_geometry(rgba.shape[1], rgba.shape[0], out_w, out_h, margin)
        canvas = np.zeros((out_h, out_w, 4), dtype=np.uint8)
        canvas[y:y+new_h, x:x+new_w] = resize_rgba_premultiplied(rgba, (new_w, new_h))
        return canvas


def border_connected_mask(candidate: np.ndarray) -> np.ndarray:
    mask = (candidate > 0).astype(np.uint8)
    if mask.size == 0:
        return mask
    n, labels = cv2.connectedComponents(mask, connectivity=8)
    border_labels = set(np.unique(np.concatenate((labels[0], labels[-1], labels[:,0], labels[:,-1]))).tolist())
    border_labels.discard(0)
    out = np.zeros_like(mask)
    for label in border_labels:
        out[labels == label] = 1
    return out


def resize_rgba_premultiplied(rgba: np.ndarray, size: tuple[int,int]) -> np.ndarray:
    arr = rgba.astype(np.float32) / 255.0
    a = arr[...,3:4]
    premul = arr[...,:3] * a
    target = tuple(map(int,size))
    premul_r = cv2.resize(premul, target, interpolation=cv2.INTER_LANCZOS4)
    alpha_r = cv2.resize(a[...,0], target, interpolation=cv2.INTER_LANCZOS4)[...,None]
    alpha_r = np.clip(alpha_r, 0.0, 1.0)
    rgb = np.zeros_like(premul_r)
    np.divide(premul_r, np.maximum(alpha_r, 1e-6), out=rgb, where=alpha_r > 1e-6)
    out = np.concatenate([np.clip(rgb,0,1), alpha_r], axis=2)
    out_u8 = np.round(out*255.0).astype(np.uint8)
    out_u8[out_u8[...,3] == 0, :3] = 0
    return out_u8


def trim_box(rgba: np.ndarray, alpha_threshold: int = 2) -> tuple[int, int, int, int]:
    """(x0, y0, x1, y1) that trim_transparent_rgba keeps."""
    if rgba.ndim != 3 or rgba.shape[2] != 4:
        raise ValueError('expected RGBA artwork')
    ys, xs = np.where(rgba[..., 3] > alpha_threshold)
    if not len(xs):
        return 0, 0, rgba.shape[1], rgba.shape[0]
    pad = 2
    x0, x1 = max(0, int(xs.min())-pad), min(rgba.shape[1], int(xs.max())+1+pad)
    y0, y1 = max(0, int(ys.min())-pad), min(rgba.shape[0], int(ys.max())+1+pad)
    return x0, y0, x1, y1


def trim_transparent_rgba(rgba: np.ndarray, alpha_threshold: int = 2) -> np.ndarray:
    """Crop transparent outer space while retaining an antialiasing guard."""
    x0, y0, x1, y1 = trim_box(rgba, alpha_threshold)
    return rgba[y0:y1, x0:x1].copy()


def canvas_geometry(w: int, h: int, out_w: int, out_h: int, margin: int):
    """(new_w, new_h, x, y) where fit_to_canvas places a w×h artwork."""
    scale = min((out_w - 2*margin)/w, (out_h - 2*margin)/h)
    new_w = max(2, int(round(w*scale))); new_h = max(2, int(round(h*scale)))
    return new_w, new_h, (out_w-new_w)//2, (out_h-new_h)//2


def dedupe_rects(rects: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
    kept=[]
    for r in sorted(rects,key=lambda r:r[2]*r[3],reverse=True):
        x,y,w,h=r
        if any(abs(x-x2)<10 and abs(y-y2)<10 and abs(w-w2)<15 and abs(h-h2)<15 for x2,y2,w2,h2 in kept):
            continue
        kept.append(r)
    return kept


def inset_rect(x: int, y: int, w: int, h: int, inset: int, max_w: int, max_h: int) -> tuple[int,int,int,int]:
    inset=max(0,int(inset))
    x0=min(max_w,max(0,int(x)+inset))
    y0=min(max_h,max(0,int(y)+inset))
    x1=max(0,min(max_w,int(x)+int(w)-inset))
    y1=max(0,min(max_h,int(y)+int(h)-inset))
    if x1 <= x0 or y1 <= y0:
        raise ValueError('frame too small after border crop')
    return x0,y0,x1-x0,y1-y0


def estimate_bg_color(rgb: np.ndarray) -> np.ndarray:
    h,w,_=rgb.shape; size=max(8,min(h,w)//12); border=max(6,min(h,w)//40)
    samples=[rgb[:size,:size],rgb[:size,-size:],rgb[-size:,:size],rgb[-size:,-size:],
             rgb[:border,:],rgb[-border:,:],rgb[:,:border],rgb[:,-border:]]
    pixels=np.vstack([s.reshape(-1,3) for s in samples]).astype(np.float32)
    return np.median(pixels,axis=0).astype(np.uint8)


def color_distance(rgb: np.ndarray, bg: np.ndarray) -> np.ndarray:
    diff=rgb.astype(np.int32)-bg.reshape(1,1,3).astype(np.int32)
    return np.sqrt((diff*diff).sum(axis=2))


def suppress_edge_spill(alpha: np.ndarray, dist: np.ndarray, tolerance: int, radius: int, rgb: np.ndarray | None = None, bg: np.ndarray | None = None) -> np.ndarray:
    if radius <= 0 or tolerance <= 0:
        return alpha
    transparent = (alpha <= 8).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (radius * 2 + 1, radius * 2 + 1))
    edge_band = cv2.dilate(transparent, kernel, iterations=1).astype(bool) & (alpha > 8)
    spill = edge_band & (dist <= float(tolerance))
    chroma_spill = np.zeros_like(edge_band, dtype=bool)
    if rgb is not None and bg is not None:
        rgb_i=rgb.astype(np.int16)
        bg_i=bg.astype(np.int16)
        green_blue_bias=((rgb_i[...,1]-rgb_i[...,0]) > max(18, int((bg_i[1]-bg_i[0]) * 0.20))) & ((rgb_i[...,2]-rgb_i[...,0]) > max(8, int((bg_i[2]-bg_i[0]) * 0.15)))
        chroma_spill = edge_band & green_blue_bias & (dist <= float(tolerance + 36))
        spill = spill | chroma_spill
    if not np.any(spill):
        return alpha
    cleaned = alpha.copy()
    spill_alpha = np.square(np.clip(dist[spill] / max(1.0, float(tolerance)), 0.0, 1.0)) * 255.0
    cleaned[spill] = np.minimum(cleaned[spill], np.round(spill_alpha).astype(np.uint8))
    cleaned[(edge_band & (dist <= float(tolerance) * 0.50))] = 0
    cleaned[chroma_spill] = 0
    return cleaned


def final_edge_cleanup(rgba: np.ndarray, bg: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0 or rgba.size == 0:
        return rgba
    out=rgba.copy()
    alpha=out[...,3]
    transparent=(alpha <= 8).astype(np.uint8)
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(radius*2+1,radius*2+1))
    edge_band=cv2.dilate(transparent,kernel,iterations=1).astype(bool) & (alpha > 8)
    rgb=out[...,:3].astype(np.int16)
    bg_i=bg.astype(np.int16)
    dist=color_distance(out[...,:3],bg)
    green_blue_bias=((rgb[...,1]-rgb[...,0]) > max(16, int((bg_i[1]-bg_i[0]) * 0.16))) & ((rgb[...,2]-rgb[...,0]) > max(6, int((bg_i[2]-bg_i[0]) * 0.12)))
    spill=edge_band & green_blue_bias & (dist <= 220.0)
    near_bg=edge_band & (dist <= 70.0)
    out[spill | near_bg,3]=0
    out[out[...,3] <= 2,:3]=0
    return out


def read_color_image(path: str | Path) -> np.ndarray | None:
    path=Path(path)
    if not path.is_file():
        return None
    data=np.fromfile(path,dtype=np.uint8)
    if data.size == 0:
        return None
    image=cv2.imdecode(data,cv2.IMREAD_UNCHANGED)
    if image is None: return None
    if image.dtype==np.uint16: image=np.rint(image/257).astype(np.uint8)
    if image.ndim==2: image=cv2.cvtColor(image,cv2.COLOR_GRAY2BGR)
    return image


def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(65536),b''): h.update(chunk)
    return h.hexdigest()
