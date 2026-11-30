"""Optional advisory image review via OpenRouter; never edits pixels."""
from __future__ import annotations
import base64
import json
import os
import tomllib
import time
from pathlib import Path
from urllib.request import Request, urlopen


def should_invoke(mode: str, *, local_status: str = 'ok', uniformity: float = 1.0,
                  overlap: bool = False, inferred: bool = False,
                  ambiguous_pixels: int = 0) -> bool:
    if mode == 'off':
        return False
    if mode == 'on':
        return True
    if mode != 'auto':
        raise ValueError('Invalid AI assist mode')
    return (local_status != 'ok' or uniformity < .90 or overlap or inferred
            or ambiguous_pixels >= 500)


def load_local_settings(path: str | Path = 'openrouter.toml') -> dict:
    path = Path(path)
    if not path.is_file():
        raise ValueError(f'OpenRouter settings file not found: {path}')
    with path.open('rb') as stream:
        values = tomllib.load(stream)
    key = values.get('api_key') or os.environ.get('OPENROUTER_API_KEY')
    model = values.get('model')
    if not isinstance(key, str) or not key.strip():
        raise ValueError('Set api_key in openrouter.toml or OPENROUTER_API_KEY')
    if not isinstance(model, str) or not model.strip():
        raise ValueError('Set model in openrouter.toml')
    return {'api_key': key.strip(), 'model': model.strip()}


def review_sheet(path: str | Path, mode: str, settings_path: str | Path = 'openrouter.toml') -> dict:
    """Ask a vision model to flag likely count/boundary issues for human review.

    The response is untrusted advisory text. It is never used as a cut mask.
    """
    if mode not in ('on', 'auto'):
        raise ValueError('OpenRouter review is only allowed in on/auto modes')
    settings = load_local_settings(settings_path)
    import cv2
    from .engine import read_color_image
    image = read_color_image(path)
    if image is None:
        raise ValueError('Could not read image for OpenRouter review')
    h, w = image.shape[:2]
    scale = min(1.0, 1600 / max(h, w))
    if scale < 1:
        image = cv2.resize(image, (round(w*scale), round(h*scale)), interpolation=cv2.INTER_AREA)
    bgr = image[..., :3]
    ok, encoded = cv2.imencode('.jpg', bgr, [cv2.IMWRITE_JPEG_QUALITY, 82])
    if not ok:
        raise ValueError('Could not encode image for review')
    data_url = 'data:image/jpeg;base64,' + base64.b64encode(encoded.tobytes()).decode('ascii')
    body = {
        'model': settings['model'], 'temperature': 0, 'max_tokens': 250,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': ('Advisory QA only. Estimate the sticker count and report any visibly '
             'clipped sticker edges or likely background left inside sticker silhouettes. Do not invent '
             'pixel masks. Reply with concise JSON: count, concerns, confidence (low/medium/high).')},
            {'type': 'image_url', 'image_url': {'url': data_url}},
        ]}],
    }
    request = Request('https://openrouter.ai/api/v1/chat/completions',
                      data=json.dumps(body).encode('utf-8'), method='POST', headers={
                          'Authorization': 'Bearer ' + settings['api_key'],
                          'Content-Type': 'application/json',
                          'HTTP-Referer': 'https://mtlinesticker.local',
                          'X-Title': 'MT LINE Sticker Studio',
                      })
    started = time.perf_counter()
    with urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode('utf-8'))
    latency_seconds = round(time.perf_counter() - started, 3)
    text = payload['choices'][0]['message']['content']
    if isinstance(text, list):
        text = ' '.join(str(part.get('text', '')) for part in text if isinstance(part, dict))
    usage = payload.get('usage')
    return {'status': 'advisory', 'model': settings['model'], 'mode': mode,
            'response': str(text)[:4000], 'pixels_changed': 0,
            'latency_seconds': latency_seconds,
            'usage': usage if isinstance(usage, dict) else None}
