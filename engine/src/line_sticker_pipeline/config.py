"""Versioned portable presets. No GUI dependency or machine-specific paths."""
from dataclasses import asdict, dataclass, field
from pathlib import Path
import json
import os
import tempfile

from .engine import EngineConfig
from .options import PipelineOptions
from .paths import PathManager
from .background import validate_guidance


def validate_settings(engine: EngineConfig, pipeline: PipelineOptions) -> None:
    if engine.analysis_mode not in ('grid', 'unframed'):
        raise ValueError('invalid analysis_mode')
    if engine.ai_mode not in ('off', 'on', 'auto'):
        raise ValueError('invalid ai_mode')
    from .frame_geometry import validate_crop_options
    validate_crop_options(engine)
    from .alpha_haze import validate_haze_options
    validate_haze_options(engine)
    if engine.frame_cut_method not in ('inner_edge','inner_connected','fixed_inset','legacy_color'): raise ValueError('Invalid frame cut method')
    if type(engine.frame_clearance) is not int or not 1 <= engine.frame_clearance <= 3: raise ValueError('Frame clearance must be 1-3 px')
    if engine.background_mode not in ('auto','remove','keep'): raise ValueError('Invalid background mode')
    validate_guidance(engine.background_guidance)
    from .scoped_cleanup import validate_rules
    validate_rules(engine.scoped_cleanup)
    if not 0 <= engine.clean_edge_strength <= 100 or not 1 <= engine.clean_edge_radius <= 5:
        raise ValueError('Clean edge strength must be 0–100 and radius 1–5')
    for instance, defaults in ((engine, EngineConfig()), (pipeline, PipelineOptions())):
        for key, default in asdict(defaults).items():
            value = getattr(instance, key)
            if type(value) is not type(default):
                raise ValueError(f'{key}: expected {type(default).__name__}')
    if engine.output_mode not in ('line_sticker', 'frame_crop'):
        raise ValueError('invalid output_mode')
    for key, value in asdict(engine).items():
        if type(value) is int and value < 0:
            raise ValueError(f'{key}: must be nonnegative')
    if not 1 <= pipeline.workers <= 32:
        raise ValueError('workers must be between 1 and 32')
    if min(engine.output_width, engine.output_height) <= 2 * engine.fit_margin:
        raise ValueError('canvas must be larger than twice fit_margin')
    if engine.output_mode == 'line_sticker':
        if engine.output_width > 370 or engine.output_height > 320:
            raise ValueError('canvas exceeds LINE dimensions')
        if engine.output_width % 2 or engine.output_height % 2:
            raise ValueError('canvas dimensions must be even')


@dataclass
class StudioConfig:
    engine: EngineConfig = field(default_factory=EngineConfig)
    pipeline: PipelineOptions = field(default_factory=PipelineOptions)

    def validate(self) -> None:
        validate_settings(self.engine, self.pipeline)

    def save(self, path: str | Path) -> None:
        self.validate()
        path = PathManager.resolve(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {'schema_version': 2, 'engine': asdict(self.engine), 'pipeline': asdict(self.pipeline)}
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                             suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(payload, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    @classmethod
    def load(cls, path: str | Path) -> 'StudioConfig':
        try:
            payload = json.loads(PathManager.resolve(path).read_text(encoding='utf-8'))
        except json.JSONDecodeError as exc:
            raise ValueError(f'invalid preset JSON: {exc.msg}') from exc
        if not isinstance(payload, dict) or set(payload) != {'schema_version', 'engine', 'pipeline'}:
            raise ValueError('preset requires schema_version, engine and pipeline only')
        if type(payload['schema_version']) is not int or payload['schema_version'] not in (1, 2):
            raise ValueError('unsupported preset schema_version')
        if payload['schema_version'] == 1:
            if not isinstance(payload['engine'], dict) or 'background_guidance' in payload['engine']:
                raise ValueError('invalid v1 engine schema')
            payload['engine']['background_guidance'] = []
        instances = []
        if isinstance(payload['engine'], dict):
            payload['engine'].setdefault('analysis_mode', 'grid')
            payload['engine'].setdefault('ai_mode', 'off')
            payload['engine'].setdefault('scoped_cleanup', [])
            for key in ('alpha_haze_cleanup','alpha_haze_threshold','alpha_haze_guard'):
                payload['engine'].setdefault(key,getattr(EngineConfig(),key))
            for key in ('crop_separate_sides','crop_top','crop_right','crop_bottom','crop_left','frame_hue_tolerance','frame_cleanup_band'):
                payload['engine'].setdefault(key,getattr(EngineConfig(),key))
            payload['engine'].setdefault('frame_cut_method', 'legacy_color')
            payload['engine'].setdefault('frame_clearance', 1)
            payload['engine'].setdefault('background_mode', 'remove')
            payload['engine'].setdefault('remove_printed_frame', True)
            payload['engine'].setdefault('clean_edge_strength', 0)
            payload['engine'].setdefault('clean_edge_radius', 2)
            payload['engine'].setdefault('unframed_edge_unmix', True)
            payload['engine'].setdefault('unframed_pocket_cleanup', True)
            payload['engine'].setdefault('unframed_shadow_rim', True)
        for name, model in (('engine', EngineConfig), ('pipeline', PipelineOptions)):
            values = payload[name]
            if not isinstance(values, dict) or set(values) != set(asdict(model())):
                raise ValueError(f'{name}: missing or unknown fields')
            instances.append(model(**values))
        result = cls(*instances)
        result.validate()
        return result
