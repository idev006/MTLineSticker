"""Execute a saved independent-item project without a desktop runtime."""
import argparse
from .batch_project import BatchProject, run_project


def main(argv=None):
    parser=argparse.ArgumentParser(prog='mt-line-sticker-batch')
    parser.add_argument('project')
    parser.add_argument('output')
    parser.add_argument('--workers',type=int)
    parser.add_argument('--save-project',help='Write updated project state to this path')
    parser.add_argument('--resume',action='store_true',help='Run enabled READY, STALE, CANCELLED or INTERRUPTED sheets; skip FAILED and COMPLETED')
    args=parser.parse_args(argv)
    try:
        project=BatchProject.load(args.project)
        if args.workers is not None: project.workers=args.workers
        ids=project.resume_ids() if args.resume else None
        if args.resume and not ids:
            print('No pending sheets.'); return 0
        outcomes=run_project(project,args.output,ids=ids,progress=lambda job,status,message: print(f'{job} {status}: {message}',flush=True))
        project.apply_outcomes(outcomes)
        if args.save_project: project.save(args.save_project)
        return 1 if any(r['status']!='COMPLETED' for r in outcomes.values()) else 0
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=='__main__': raise SystemExit(main())
