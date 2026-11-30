"""Create and verify paired natural-size and prepared-canvas sticker revisions."""
from pathlib import Path
import json
from PIL import Image
import numpy as np

from .engine import sha256_file, trim_transparent_rgba


def cut_from_canvas(canvas_path, destination=None):
    """Create a natural-size cut revision from an edited prepared canvas."""
    canvas_path=Path(canvas_path).resolve()
    with Image.open(canvas_path) as image:
        rgba=np.array(image.convert('RGBA'))
    cut=trim_transparent_rgba(rgba)
    destination=Path(destination) if destination else canvas_path.parent/'cut'/canvas_path.name
    destination.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(cut,mode='RGBA').save(destination,dpi=(72,72),optimize=True)
    record={
        'schema_version':1,
        'relationship':'cut-derived-from-edited-canvas',
        'canvas':str(canvas_path),
        'canvas_sha256':sha256_file(canvas_path),
        'cut':str(destination.resolve()),
        'cut_sha256':sha256_file(destination),
        'cut_size':[int(cut.shape[1]),int(cut.shape[0])],
    }
    (destination.parent/'pair.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    return str(destination.resolve())


def pair_state(canvas_paths,cut_paths):
    if len(canvas_paths)!=len(cut_paths): return 'UNSYNCED'
    if not canvas_paths: return 'EMPTY'
    if any(not Path(path).is_file() for path in [*canvas_paths,*cut_paths]): return 'MISSING'
    return 'SYNCED'
