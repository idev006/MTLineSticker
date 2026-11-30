"""Application service for eyedropper clients; usable without Qt."""
from copy import deepcopy
from pathlib import Path
import cv2
from .engine import StickerEngine, read_color_image, inset_rect, sha256_file
from .background import sample_rgb, validate_guidance


class GuidanceSession:
    def __init__(self, source, config):
        self.source = Path(source)
        self.config = deepcopy(config)
        self.sha256 = sha256_file(self.source)
        self.image = read_color_image(self.source)
        if self.image is None:
            raise ValueError('Cannot decode sheet')
        engine = StickerEngine(self.config)
        engine.source_sha256 = self.sha256   # Unframed: apply existing protect marks
        rects = engine.detect_frames(self.image)
        self.rects=rects
        if not rects:
            raise ValueError('No framed stickers detected')
        h, w = self.image.shape[:2]
        self.crops = [engine.crop_rect(self.image,r) for r in rects]

    def original(self, frame):
        x,y,w,h = self.crops[frame-1]
        crop=self.image[y:y+h,x:x+w]
        return cv2.cvtColor(crop, cv2.COLOR_BGRA2RGBA if crop.shape[2]==4 else cv2.COLOR_BGR2RGB)

    def add(self, frame, x, y, scope='frame', kind='background', radius=2):
        crop = self.crops[frame-1]
        original=self.original(frame)
        color = sample_rgb(original[...,:3], x, y, radius if kind == 'background' else 0)
        point = dict(source_sha256=self.sha256, frame_order=frame, crop_rect=list(crop),
                     x=crop[0]+x, y=crop[1]+y, rgb=color, scope='frame' if kind=='protect' else scope,
                     kind=kind, radius=radius)
        validate_guidance(self.config.background_guidance+[point])
        self.config.background_guidance.append(point)
        return deepcopy(point)

    def clear(self, frame):
        self.config.background_guidance = [p for p in self.config.background_guidance
            if not (p['source_sha256']==self.sha256 and p['frame_order']==frame)]

    def undo(self):
        for index in range(len(self.config.background_guidance)-1,-1,-1):
            if self.config.background_guidance[index]['source_sha256']==self.sha256:
                self.config.background_guidance.pop(index)
                break

    def preview(self, frame):
        x,y,w,h = self.crops[frame-1]
        fx,fy,fw,fh=self.rects[frame-1]
        return StickerEngine(self.config).render_frame(self.image[y:y+h,x:x+w], self.sha256, frame, [x,y,w,h],self.image[fy:fy+fh,fx:fx+fw])
