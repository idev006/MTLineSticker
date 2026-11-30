"""Portable, hash-bound editor state stored beside an immutable revision."""
import hashlib
import json
import numpy as np
from PIL import Image


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_nodes(nodes):
    if not isinstance(nodes, list) or len(nodes)>1024:
        raise ValueError('Invalid saved Pen path')
    if not nodes: return []
    data=np.asarray(nodes,dtype=float)
    if data.shape!=(len(nodes),3,2) or not np.isfinite(data).all() or np.abs(data).max()>100000:
        raise ValueError('Invalid saved Pen geometry')
    return data.tolist()


def save_state(directory, output, selection, active, feather, nodes):
    Image.fromarray(selection.astype(np.uint8)*255).save(directory/'selection.png')
    state={'schema':1,'output_sha256':digest(output),'size':list(selection.shape[::-1]),
           'selection_sha256':digest(directory/'selection.png'),
           'original_sha256':digest(directory/'original.png'),
           'alpha_sha256':digest(directory/'mask.png'),
           'selection_active':bool(active),'feather':feather,'pen_nodes':validate_nodes(nodes)}
    (directory/'editor-state.json').write_text(json.dumps(state,indent=2),encoding='utf-8')


def load_state(output, shape, expected_hash=None):
    directory=output.parent
    if expected_hash is not None and digest(directory/'editor-state.json')!=expected_hash:
        raise ValueError('Editor state hash mismatch: editor-state.json')
    state=json.loads((directory/'editor-state.json').read_text(encoding='utf-8'))
    if not isinstance(state,dict): raise ValueError('Invalid editor state document')
    if state.get('schema')!=1 or state.get('size')!=list(shape[::-1]):
        raise ValueError('Editor state version or dimensions do not match')
    for name,key in ((output.name,'output_sha256'),('selection.png','selection_sha256'),
                     ('original.png','original_sha256'),('mask.png','alpha_sha256')):
        if digest(directory/name)!=state.get(key):
            raise ValueError('Editor state hash mismatch: '+name)
    feather=state.get('feather');active=state.get('selection_active')
    if type(feather) is not int or not 0<=feather<=30 or type(active) is not bool:
        raise ValueError('Invalid saved selection settings')
    with Image.open(directory/'selection.png') as im:
        if im.mode!='L' or im.size!=tuple(shape[::-1]): raise ValueError('Invalid selection mask')
        mask=np.array(im)
    if not np.isin(mask,[0,255]).all() or (not active and mask.any()):
        raise ValueError('Invalid selection mask values')
    return mask>0,active,feather,validate_nodes(state.get('pen_nodes'))
