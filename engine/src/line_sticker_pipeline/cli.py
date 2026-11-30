"""Headless adapter for the production service."""
from __future__ import annotations
import argparse
import json
from .config import StudioConfig
from .pipeline import ProductionPipeline


def build_parser():
    parser = argparse.ArgumentParser(prog='mt-line-sticker')
    parser.add_argument('input_folder')
    parser.add_argument('output_folder')
    parser.add_argument('--frame-cut-method', choices=('inner_edge','inner_connected','fixed_inset','legacy_color'))
    parser.add_argument('--frame-clearance',type=int,choices=(1,2,3))
    parser.add_argument('--config', help='Load a versioned JSON preset')
    parser.add_argument('--save-config', help='Save effective settings')
    parser.add_argument('--mode', choices=('frame-crop', 'line-sticker'))
    parser.add_argument('--analysis-mode', choices=('grid', 'unframed'))
    parser.add_argument('--ai-mode', choices=('off', 'on', 'auto'))
    for flag in ('workers', 'border-inset', 'fit-margin', 'bg-tolerance', 'bg-softness',
                 'edge-spill-tolerance', 'edge-spill-radius', 'final-edge-cleanup-radius'):
        parser.add_argument('--' + flag, type=int)
    parser.add_argument('--recursive', action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument('--remove-frame-numbers', action=argparse.BooleanOptionalAction, default=None,
                        help='Remove detached corner badges/numbers; preview to protect nearby artwork')
    parser.add_argument('--no-package', action='store_true', default=None)
    parser.add_argument('--package', action='store_false', dest='no_package', default=None)
    parser.add_argument('--allow-package-without-visual-qa-pass', action=argparse.BooleanOptionalAction,
                        default=None)
    return parser


def settings_from_args(args):
    settings = StudioConfig.load(args.config) if args.config else StudioConfig()
    mappings = {'frame_cut_method':'frame_cut_method','frame_clearance':'frame_clearance','border_inset': 'inner_border_crop', 'fit_margin': 'fit_margin',
                'bg_tolerance': 'bg_tolerance', 'bg_softness': 'bg_softness',
                'edge_spill_tolerance': 'edge_spill_tolerance', 'edge_spill_radius': 'edge_spill_radius',
                'final_edge_cleanup_radius': 'final_edge_cleanup_radius',
                'remove_frame_numbers': 'remove_frame_numbers'}
    for argument, field in mappings.items():
        value = getattr(args, argument)
        if value is not None:
            setattr(settings.engine, field, value)
    if args.mode is not None:
        settings.engine.output_mode = args.mode.replace('-', '_')
    if args.analysis_mode is not None:
        settings.engine.analysis_mode = args.analysis_mode
    if args.ai_mode is not None:
        settings.engine.ai_mode = args.ai_mode
    for field in ('workers', 'recursive'):
        if getattr(args, field) is not None:
            setattr(settings.pipeline, field, getattr(args, field))
    if args.no_package is not None:
        settings.pipeline.package_when_valid_count = not args.no_package
    if args.allow_package_without_visual_qa_pass is not None:
        settings.pipeline.require_visual_qa_pass_for_package = not args.allow_package_without_visual_qa_pass
    settings.validate()
    return settings


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        settings = settings_from_args(args)
        if args.save_config:
            settings.save(args.save_config)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

    def progress(stage, pct, message):
        print(f'[{stage:10}] {pct:6.1f}% {message}', flush=True)

    report = ProductionPipeline(settings.engine, settings.pipeline).run_folder(
        args.input_folder, args.output_folder, progress)
    print(json.dumps({key: value for key, value in report.items() if key != 'jobs'},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
