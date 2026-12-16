"""Optional advisory image review via OpenRouter; never edits pixels."""
from __future__ import annotations
import base64
import http.client
import json
import os
import re
import socket
import tomllib
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPSHandler, Request, build_opener

API = 'https://openrouter.ai/api/v1/'
# Offered before the live list is loaded. Availability was checked on 2026-12-16.
SUGGESTED_MODELS = ('google/gemini-3.5-flash-lite', 'google/gemini-3.8-flash')


CONNECT_SECONDS = 5


def _connect(address, timeout=None, source_address=None):
    """Try IPv4 first and give each address a few seconds.

    On networks with broken IPv6, Windows waits 21 seconds for every IPv6
    address before Python tries the next one (measured: 42 s per request).
    """
    found = sorted(socket.getaddrinfo(*address, type=socket.SOCK_STREAM), key=lambda row: row[0] != socket.AF_INET)
    failure = OSError('No address found')
    for family, kind, protocol, _, target in found:
        connection = socket.socket(family, kind, protocol)
        try:
            connection.settimeout(CONNECT_SECONDS)
            connection.connect(target)
            connection.settimeout(timeout)
            return connection
        except OSError as exc:
            connection.close()
            failure = exc
    raise failure


class _Connection(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _connect


class _Handler(HTTPSHandler):
    def https_open(self, request):
        return self.do_open(_Connection, request, context=self._context)


def urlopen(request, timeout):
    return build_opener(_Handler).open(request, timeout=timeout)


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


def settings_path() -> Path:
    """The user's own settings, kept outside the program folder so that a copy
    or ZIP of the program never carries the key."""
    from .paths import PathManager
    return PathManager.config_dir() / 'openrouter.toml'


def legacy_settings_path() -> Path:
    """Where the key was kept before the settings window existed; still read."""
    from .paths import PathManager
    return PathManager.resource('openrouter.toml')


def active_settings_path() -> Path:
    path = settings_path()
    return path if path.is_file() or not legacy_settings_path().is_file() else legacy_settings_path()


def clean_values(api_key, model) -> dict:
    key = api_key.strip() if isinstance(api_key, str) else ''
    model = model.strip() if isinstance(model, str) else ''
    if not key:
        raise ValueError('Enter an OpenRouter API key')
    if not key.isascii() or any(c.isspace() or not c.isprintable() for c in key):
        raise ValueError('The API key contains spaces or unsupported characters')
    if not re.fullmatch(r'[^\s/]+/[^\s/]+', model):
        raise ValueError('Enter a model as provider/model')
    return {'api_key': key, 'model': model}


def load_local_settings(path: str | Path | None = None) -> dict:
    path = Path(path) if path is not None else active_settings_path()
    if not path.is_file():
        raise ValueError('OpenRouter is not set up')
    with path.open('rb') as stream:
        values = tomllib.load(stream)
    return clean_values(values.get('api_key') or os.environ.get('OPENROUTER_API_KEY'), values.get('model'))


def saved_values() -> dict:
    """Stored key and model for the settings window; empty when missing or broken."""
    try:
        with active_settings_path().open('rb') as stream:
            values = tomllib.load(stream)
    except (OSError, ValueError):
        values = {}
    return {name: values[name].strip() if isinstance(values.get(name), str) else '' for name in ('api_key', 'model')}


def save_settings(api_key, model) -> Path:
    values = clean_values(api_key, model)
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    try:
        # A JSON string without control characters is also a valid TOML string.
        temporary.write_text('# OpenRouter settings of this Windows user. Do not share this file.\n' + ''.join(
            f'{name} = {json.dumps(value, ensure_ascii=False)}\n' for name, value in values.items()), encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def _open_json(request, timeout) -> dict:
    """Send a request; every service or network failure becomes a plain ValueError."""
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        known = {401: 'OpenRouter rejected the API key', 402: 'The OpenRouter account has no credit left',
                 404: 'The OpenRouter model is not available', 429: 'OpenRouter is busy or the request limit was reached'}
        raise ValueError(known.get(exc.code, f'OpenRouter error {exc.code}')) from exc
    except (URLError, TimeoutError, ConnectionError) as exc:
        raise ValueError('Could not reach OpenRouter; check the internet connection') from exc
    except ValueError as exc:
        raise ValueError('OpenRouter sent an unreadable answer') from exc
    if not isinstance(payload, dict):
        raise ValueError('OpenRouter sent an unreadable answer')
    if payload.get('error'):
        error = payload['error']
        raise ValueError('OpenRouter error ' + str(error.get('message') if isinstance(error, dict) else error)[:300])
    return payload


def list_models() -> list[dict]:
    """Public model list; needs no key."""
    models = _open_json(Request(API + 'models'), 30).get('data')
    if not isinstance(models, list):
        raise ValueError('OpenRouter sent an unreadable answer')
    return [model for model in models if isinstance(model, dict) and isinstance(model.get('id'), str)]


def reads_images(model: dict) -> bool:
    return 'image' in ((model.get('architecture') or {}).get('input_modalities') or [])


def usable_for_review(model: dict) -> bool:
    """Image in, text out, and not a batch-only or special-routing variant."""
    name = model['id']
    return (reads_images(model) and (model['architecture'].get('output_modalities') or []) == ['text']
            and not name.startswith('~') and (':' not in name or name.endswith(':free')))


def check_connection(api_key: str) -> dict:
    """Check the key without sending an image or using credit."""
    data = _open_json(Request(API + 'key', headers={'Authorization': 'Bearer ' + api_key}), 20).get('data')
    data = data if isinstance(data, dict) else {}
    left = data.get('limit_remaining')
    return {'limit_remaining': left if isinstance(left, (int, float)) else None,
            'is_free_tier': data.get('is_free_tier') is True, 'models': list_models()}


def review_sheet(path: str | Path, mode: str, settings_file: str | Path | None = None) -> dict:
    """Ask a vision model to flag likely count/boundary issues for human review.

    The response is untrusted advisory text. It is never used as a cut mask.
    """
    if mode not in ('on', 'auto'):
        raise ValueError('OpenRouter review is only allowed in on/auto modes')
    settings = load_local_settings(settings_file)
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
    request = Request(API + 'chat/completions',
                      data=json.dumps(body).encode('utf-8'), method='POST', headers={
                          'Authorization': 'Bearer ' + settings['api_key'],
                          'Content-Type': 'application/json',
                          'HTTP-Referer': 'https://mtlinesticker.local',
                          'X-Title': 'MT LINE Sticker Studio',
                      })
    started = time.perf_counter()
    payload = _open_json(request, 45)
    latency_seconds = round(time.perf_counter() - started, 3)
    try:
        text = payload['choices'][0]['message']['content']
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('OpenRouter sent an empty answer') from exc
    if isinstance(text, list):
        text = ' '.join(str(part.get('text', '')) for part in text if isinstance(part, dict))
    if not text or not str(text).strip():
        raise ValueError('OpenRouter sent an empty answer')
    usage = payload.get('usage')
    return {'status': 'advisory', 'model': settings['model'], 'mode': mode,
            'response': str(text)[:4000], 'pixels_changed': 0,
            'latency_seconds': latency_seconds,
            'usage': usage if isinstance(usage, dict) else None}
