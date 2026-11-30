"""Headless sheet guidance inventory for batch adapters."""
from pathlib import Path
from .guidance_service import GuidanceSession


def describe_sheets(scanned, config, root):
    records=[]
    known={item['sha256'] for item in scanned}
    points=config.background_guidance
    unmatched={p['source_sha256'] for p in points if p['source_sha256'] not in known}
    batch=[p for p in points if p['kind']=='background' and p['scope']=='batch']
    for item in scanned:
        path=Path(item['path'])
        local=[p for p in points if p['source_sha256']==item['sha256']]
        background=[p for p in local if p['kind']=='background']
        protection=[p for p in local if p['kind']=='protect']
        warnings=[]
        if batch: warnings.append('Batch color hints affect this sheet; verify matching background')
        if local:
            try:
                session=GuidanceSession(path,config)
                for p in local:
                    order=p['frame_order']
                    if order > len(session.crops) or p['crop_rect'] != list(session.crops[order-1]):
                        warnings.append('Crop changed: clear and resample affected frames')
                        break
            except (ValueError,OSError) as exc:
                warnings.append(str(exc))
        state='REVIEW' if warnings else ('SAMPLED' if background else 'AUTO')
        try: display=str(path.relative_to(Path(root)))
        except ValueError: display=str(path)
        colors=[]
        for p in background+batch:
            if p['rgb'] not in colors: colors.append(p['rgb'])
        records.append(dict(path=str(path),display=display,sha256=item['sha256'],
                            duplicate=item['duplicate'],state=state,samples=len(background),
                            protected=len(protection),colors=colors,warnings=warnings))
    return {'sheets':records,'unmatched_sources':len(unmatched),'batch_samples':len(batch)}
