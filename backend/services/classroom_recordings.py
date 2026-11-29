"""Private, persistent recordings. Publication of metadata is an atomic commit."""
import json
import math
import os
import threading
import uuid
from pathlib import Path
from flask import current_app

MAX_BYTES = 260 * 1024 * 1024
lock = threading.RLock()

def folder(sid):
    return Path(current_app.instance_path) / 'classroom_recordings' / str(sid)

def read(sid):
    try:
        value = json.loads((folder(sid) / 'metadata.json').read_text(encoding='utf-8'))
        name = value['storedName']
        if Path(name).name != name or not (folder(sid) / name).is_file():
            return None
        return value
    except (FileNotFoundError, KeyError, ValueError):
        return None

def save(sid, upload, metadata):
    duration = metadata.get('durationMs')
    segments = metadata.get('segments')
    if type(duration) not in (int, float) or not math.isfinite(duration) or not 0 < duration <= 7200000:
        raise ValueError('录像时长无效')
    if not isinstance(segments, list) or not 1 <= len(segments) <= 100:
        raise ValueError('缺少录像时间映射')
    previous_end = previous_video_end = 0
    for segment in segments:
        if not isinstance(segment, dict) or any(type(segment.get(key)) not in (int,float)
            or not math.isfinite(segment[key]) or segment[key] < 0 for key in ('wallStart','wallEnd','videoStart')):
            raise ValueError('录像时间映射无效')
        end = segment['videoStart'] + segment['wallEnd'] - segment['wallStart']
        if segment['wallEnd'] <= segment['wallStart'] or segment['wallStart'] < previous_end or segment['videoStart'] < previous_video_end or end > duration + 2000:
            raise ValueError('录像时间映射重叠或超出时长')
        previous_end, previous_video_end = segment['wallEnd'], end
    destination = folder(sid)
    destination.mkdir(parents=True, exist_ok=True)
    temporary = destination / (uuid.uuid4().hex + '.part')
    stored = None
    try:
        size = 0
        with temporary.open('xb') as stream:
            while chunk := upload.stream.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError('录像超过 260 MiB')
                stream.write(chunk)
        with temporary.open('rb') as stream:
            header = stream.read(16)
        if header.startswith(b'\x1aE\xdf\xa3'):
            extension, mime = '.webm', 'video/webm'
        elif len(header) >= 12 and header[4:8] == b'ftyp':
            extension, mime = '.mp4', 'video/mp4'
        else:
            raise ValueError('请上传有效的 WebM 或 MP4 录像')
        name = uuid.uuid4().hex + extension
        value = dict(storedName=name, filename=f'LINK-课堂-{sid}{extension}', byteLength=size,
                     durationMs=duration, mimeType=mime, segments=[{key:s[key] for key in ('wallStart','wallEnd','videoStart')} for s in segments])
        with lock:
            old = read(sid)
            stored = destination / name
            os.replace(temporary, stored)
            meta_tmp = destination / (uuid.uuid4().hex + '.json.part')
            try:
                meta_tmp.write_text(json.dumps(value), encoding='utf-8')
                os.replace(meta_tmp, destination / 'metadata.json')
            finally:
                meta_tmp.unlink(missing_ok=True)
            if old:
                (destination / old['storedName']).unlink(missing_ok=True)
        return value
    except Exception:
        if stored and (read(sid) or {}).get('storedName') != stored.name:
            stored.unlink(missing_ok=True)
        raise
    finally:
        temporary.unlink(missing_ok=True)
