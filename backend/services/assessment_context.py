"""Server-owned context for the two junior mathematics rehearsal tracks."""
from classroom_models import ClassroomEvent
from services.track_report import PRE_SERVICE, IN_SERVICE


SUBJECT = '初中数学'
GRADES = ('七年级', '八年级', '九年级')
JUDGES = (
    {'id': 'A', 'name': '数学内容与表达'},
    {'id': 'B', 'name': '互动与反馈'},
    {'id': 'C', 'name': '呈现与组织'},
)


def parse_context(data, mode):
    """Older sessions and experiments remain on their original protocol."""
    if 'assessment_track' not in data:
        return {}
    track = data['assessment_track']
    if track not in (PRE_SERVICE, IN_SERVICE):
        raise ValueError('请选择职前教师试讲或职后教师优质课')
    if data.get('study_attempt') is not None or data.get('practice_plan_id') is not None:
        raise ValueError('实验场次和已有复练任务请从原入口进入')
    if data.get('subject') != SUBJECT or data.get('grade') not in GRADES:
        raise ValueError('请选择初中数学及七至九年级')
    if track == IN_SERVICE and mode != 'full':
        raise ValueError('职后模拟演练仅支持完整课堂')
    if not isinstance(data.get('topic'), str) or not data['topic'].strip():
        raise ValueError('请填写初中数学课题')
    goal = data.get('lesson_goal')
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 500:
        raise ValueError('请填写不超过 500 字的课堂目标')
    plan = data.get('lesson_plan', '')
    if not isinstance(plan, str) or len(plan) > 4000:
        raise ValueError('教案须为不超过 4000 字的文本')
    seconds = 2400 if track == IN_SERVICE else (480 if mode == 'fragment' else 600)
    return {
        'assessment_track': track, 'subject': SUBJECT, 'grade': data['grade'],
        'lesson_goal': goal.strip(), 'lesson_plan': plan.strip(),
        'duration_seconds': seconds,
    }


def get_context(room):
    row = ClassroomEvent.query.filter_by(session_id=room.session_id, kind='assessment_context').first()
    return dict(row.payload) if row else {}
