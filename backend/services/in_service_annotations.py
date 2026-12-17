"""Manual review of a locally held recording. Never infer video content or add to rankings."""
from datetime import datetime, timezone

from services.track_report import IN_SERVICE, IN_VERSION, in_service_report


def _text(obj, key, maximum, required=False):
    value = obj.get(key, '')
    if not isinstance(value, str) or len(value) > maximum or (required and not value.strip()):
        raise ValueError('课题、目标或批注格式不正确，请检查内容和长度。')
    return value.strip()


def review_annotations(data):
    if not isinstance(data, dict) or data.get('complete_recording') is not True or data.get('simulated', False) is not False:
        raise ValueError('仅限已确认的真实整课录像。')
    if data.get('assessment_track', IN_SERVICE) != IN_SERVICE or data.get('rubric_version', IN_VERSION) != IN_VERSION:
        raise ValueError('板块与职后量规版本不匹配。')
    duration = data.get('duration_ms')
    if type(duration) is not int or not 0 < duration <= 14_400_000:
        raise ValueError('请核实录像时长，单节上限为四小时。')
    if data.get('grade') not in ('七年级', '八年级', '九年级') or data.get('subject', '初中数学') not in ('初中数学', '数学'):
        raise ValueError('本轮测评仅支持初中数学。')
    topic = _text(data, 'topic', 128, True)
    goal = _text(data, 'lesson_goal', 500, True)
    items = data.get('items')
    if not isinstance(items, list) or len(items) > 8:
        raise ValueError('请提供有效的八项量规标注。')
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('请核对指标格式。')
        _text(item, 'rationale', 500, True)
        _text(item, 'next_step', 500)
        evidence = item.get('evidence', [])
        if not isinstance(evidence, list) or len(evidence) > 5:
            raise ValueError('每项限五条录像证据。')
        for row in evidence:
            if not isinstance(row, dict) or 'event_id' in row or row.get('simulated', False) is not False:
                raise ValueError('仅可引用当前真实录像片段。')
            _text(row, 'fact', 500, True)
            start = row.get('start_ms')
            end = row.get('end_ms', start)
            if type(start) is not int or type(end) is not int or not (0 <= start < duration and start <= end <= duration):
                raise ValueError('证据时间超出录像范围。')
    result = in_service_report(items)
    result.update(topic=topic, grade=data['grade'], lesson_goal=goal, subject='初中数学',
                  duration_ms=duration, generated_at=datetime.now(timezone.utc).isoformat(),
                  review_type='manual', notice='依据人工标注试评，录像由评阅者在本机核对。仅用于本课复盘。')
    return result
