"""Optional, headless canvas preparation of already processed PNGs."""
from dataclasses import asdict,dataclass
from pathlib import Path
import json,re
import numpy as np
from PIL import Image
from .engine import resize_rgba_premultiplied,sha256_file
from .paths import PathManager
from .validator import StaticStickerValidator


@dataclass
class CanvasConfig:
    width:int=370
    height:int=320
    margin:int=10
    background:str='transparent'
    upscale:bool=True

    def validate(self):
        if any(type(v) is not int for v in (self.width,self.height,self.margin)) or type(self.upscale) is not bool:
            raise ValueError('Canvas dimensions/margin must be integers')
        if not 1<=self.width<=4096 or not 1<=self.height<=4096:
            raise ValueError('Canvas dimensions must be 1–4096 px')
        if self.margin<0 or self.margin*2>=min(self.width,self.height):
            raise ValueError('Margin must leave space inside the canvas')
        if not isinstance(self.background,str) or (self.background!='transparent' and not re.fullmatch(r'#[0-9a-fA-F]{6}',self.background)):
            raise ValueError('Background must be transparent or #RRGGBB')

    def save(self,path):
        self.validate()
        path=PathManager.resolve(path); path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({'schema_version':1,'canvas':asdict(self)},indent=2),encoding='utf-8')

    @classmethod
    def load(cls,path):
        data=json.loads(PathManager.resolve(path).read_text(encoding='utf-8'))
        if not isinstance(data,dict) or set(data)!={'schema_version','canvas'} or type(data['schema_version']) is not int or data['schema_version']!=1:
            raise ValueError('Invalid canvas preset')
        if not isinstance(data['canvas'],dict) or set(data['canvas'])!=set(asdict(cls())): raise ValueError('Invalid canvas settings')
        config=cls(**data['canvas']); config.validate(); return config


# LINE Creators Market static sticker images (creator.line.me/en/guideline/sticker/).
LINE_SET_SIZES=(8,16,24,32,40)
LINE_MAIN=(240,240)
LINE_TAB=(96,74)


def line_validator(config):
    """Validator for the LINE image kind this canvas size makes.

    Sticker images keep the 10 px content margin. The main image is 240 x 240.
    The chat tab icon (96 x 74) is too small for a 10 px margin, so it is
    checked for size, PNG, alpha, even sides, 1 MB and dpi only.
    """
    size=(config.width,config.height)
    if size==LINE_MAIN: return 'main',StaticStickerValidator(*LINE_MAIN)
    if size==LINE_TAB: return 'tab',StaticStickerValidator(*LINE_TAB,min_content_margin=0)
    return 'sticker',StaticStickerValidator()


def canvas_layout(rgba,config):
    """Return trimmed source and exact contain/center geometry."""
    config.validate()
    source=Image.fromarray(np.asarray(rgba,dtype=np.uint8)).convert('RGBA')
    bbox=source.getchannel('A').getbbox()
    if bbox is None: raise ValueError('Sticker is fully transparent')
    source=source.crop(bbox)
    scale=min((config.width-2*config.margin)/source.width,(config.height-2*config.margin)/source.height)
    if not config.upscale: scale=min(1.,scale)
    size=(max(1,int(round(source.width*scale))),max(1,int(round(source.height*scale))))
    if size!=source.size: source=Image.fromarray(resize_rgba_premultiplied(np.array(source),size))
    x=(config.width-source.width)//2; y=(config.height-source.height)//2
    padding={'left':x,'top':y,'right':config.width-x-source.width,'bottom':config.height-y-source.height}
    if min(padding.values())<config.margin:
        raise ValueError('Internal error: artwork crossed the requested padding')
    return source,{'artwork_width':source.width,'artwork_height':source.height,'x':x,'y':y,'padding':padding}


def prepare_canvas_with_layout(rgba,config):
    source,layout=canvas_layout(rgba,config)
    bg=(0,0,0,0) if config.background=='transparent' else (*tuple(int(config.background[i:i+2],16) for i in (1,3,5)),255)
    canvas=Image.new('RGBA',(config.width,config.height),bg)
    canvas.alpha_composite(source,(layout['x'],layout['y']))
    return np.array(canvas),layout


def prepare_canvas(rgba,config):
    return prepare_canvas_with_layout(rgba,config)[0]


def preview_canvas(path,config):
    with Image.open(PathManager.resolve(path)) as im: return prepare_canvas(np.array(im.convert('RGBA')),config)


def preview_canvas_with_layout(path,config):
    with Image.open(PathManager.resolve(path)) as im: return prepare_canvas_with_layout(np.array(im.convert('RGBA')),config)


def export_canvases(sources,destination,config):
    config.validate()
    paths=[PathManager.resolve(p) for p in sources]
    if not paths: raise ValueError('No processed stickers selected')
    root=PathManager.dated_folder(PathManager.resolve(destination),'canvas')
    root.mkdir(parents=True,exist_ok=False)
    records=[]
    kind,validator=line_validator(config)
    try:
        for index,path in enumerate(paths,1):
            before=sha256_file(path)
            rgba,layout=preview_canvas_with_layout(path,config)
            if sha256_file(path)!=before: raise ValueError('Source changed during canvas export')
            output=root/f'{index:02d}.png'
            from .png_io import save_png
            save_png(rgba,output)
            validation=validator.validate(output)
            records.append({'source':str(path),'source_sha256':before,'output':output.name,
                            'layout':layout,'line_kind':kind,
                            'line_technical_pass':validation.passed,'line_issues':validation.issues})
        manifest={'status':'COMPLETED','canvas':asdict(config),'stickers':records}
        (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    except Exception as exc:
        (root/'FAILED.txt').write_text(str(exc),encoding='utf-8')
        raise
    return root
