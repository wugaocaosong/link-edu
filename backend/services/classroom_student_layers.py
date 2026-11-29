"""Three simulated students: hidden ideas, triggered disclosure, and round variants.

These are rehearsal roles. A state change is not a measurement of a real child.
"""
import base64
import re

PLAYBACK_RATE = 1.2
THINKING_MS = 260
REASON_PAUSE_MS = 480
GATED_STEPS = {'conclusion', 'reason', 'basis', 'challenge', 'shallow', 'confusion', 'stable', 'transfer', 'connect'}
REVEALING = {'open_probe', 'wait', 'scaffold'}
JUDGING = {'verdict', 'tell'}

ROLES = {
    'yu': {
        'code': 'A',
        'style': '主动质疑型',
        'hidden': '分成两份就有一半，还没比较两份是不是一样大。',
    },
    'lin': {
        'code': 'B',
        'style': '结论先行型',
        'hidden': '先说这一份是一半，理由只是数到了两份。',
    },
    'ming': {
        'code': 'C',
        'style': '建构求证型',
        'hidden': '两份一样大时，其中一份才是二分之一。',
    },
}

VARIANTS = {
    'round1': {'material': '折纸', 'conclusion': 'lin', 'reason': 'yu', 'verifier': 'ming', 'opener': 'lin'},
    'round2': {'material': '纸带', 'conclusion': 'lin', 'reason': 'yu', 'verifier': 'ming', 'opener': 'yu'},
    'live': {'material': '分数的初步认识', 'conclusion': 'lin', 'reason': 'yu', 'verifier': 'ming', 'opener': 'lin'},
}

def classify_move(text):
    """Tell a casual question apart from a move that earns more of the hidden idea."""
    value = str(text or '')
    if re.search(r'为什么|怎么想|依据|理由|你怎么知道|再说说|怎么看出来|你是怎样', value):
        return 'open_probe'
    if re.search(r'慢慢说|我等你|等一等|你再想想|继续说|接着说', value):
        return 'wait'
    if re.search(r'比一比|比较|重合|对折|重叠|验证|你看这两', value):
        return 'scaffold'
    if re.search(r'不对|错了|不正确|不是这样|答错|正确|对了|真棒|很好', value):
        return 'verdict'
    if re.search(r'平均分|每份都一样|每份同样|一样大才', value) and not re.search(r'[?？]|谁', value):
        return 'tell'
    if re.search(r'[?？]|谁知道|说说|是不是|表示什么|你说|请说', value):
        return 'casual'
    return 'lecture'


def _variant(stage):
    return VARIANTS.get(stage, VARIANTS['live'])


def _transfer_line(stage):
    if stage == 'round2':
        return '如果换成一张纸，也得先看两份是不是一样大吗？'
    return '如果换成一条纸带，也得先看两份是不是一样长吗？'


def choose_cue(stage, sid, teacher_text, heard, prior_moves=()):
    """One step deeper only after an open probe, a wait, or a comparison."""
    script = _variant(stage)
    move = classify_move(teacher_text)
    heard = list(heard or [])
    revealing = move in REVEALING
    judging = move in JUDGING
    scaffolded = move == 'scaffold' or 'scaffold' in prior_moves
    if sid == script['verifier']:
        if judging:
            step = 'shallow'
        elif 'transfer' in heard and revealing:
            step = 'connect'
        elif revealing and scaffolded:
            step = 'transfer'
        else:
            step = 'stable'
    elif sid == script['reason']:
        if stage == 'round2' and not heard and not judging:
            step = 'reason'
        elif not heard and revealing:
            step = 'reason'
        elif not heard and judging:
            step = 'shallow'
        elif not heard:
            step = 'challenge'
        elif judging:
            step = 'confusion'
        elif revealing and 'reason' not in heard:
            step = 'reason'
        elif revealing:
            step = 'revise'
        else:
            step = 'challenge'
    else:
        if not heard:
            step = 'conclusion'
        elif judging:
            step = 'shallow'
        elif revealing:
            step = 'basis'
        else:
            step = 'conclusion'
    role = 'verifier' if sid == script['verifier'] else 'reason' if sid == script['reason'] else 'conclusion'
    return {
        'student_id': sid,
        'role': role,
        'step': step,
        'move': move,
        'material': script['material'],
        'instruction': _instruction(sid, step, script['material']),
    }


def _instruction(sid, step, material):
    style = ROLES[sid]['style']
    hidden = ROLES[sid]['hidden']
    cues = {
        'reason': f'可以按老师当前的问题说明理由；你目前倾向于“{hidden}”',
        'basis': f'结合老师当前的问题解释判断；你的初始想法是“{hidden}”',
        'revise': '结合老师刚才的解释，说说你是否改变想法以及原因',
        'transfer': f'结合已讲内容，想想换成{material}以外的材料时是否也适用',
        'connect': '联系同学们已经说过的内容，说明它们的联系或疑问',
        'challenge': '可以提出真实困惑或不同看法，并回应老师当前的问题',
        'conclusion': '先说你的判断；老师问原因时可以继续解释',
        'confusion': '说清你仍不明白的地方，尽量对应老师刚才的说明',
        'shallow': '根据老师当前的追问真实回应；不理解时可以明确说出来',
        'stable': f'结合自己的理解回答老师的问题；你目前的理解是“{hidden}”',
    }.get(step, '结合老师当前的问题和已讲内容自然回应')
    return (f'{style}。{cues}。不要照搬固定句式；必须回应老师最新的具体问题，'
            '可以用自己的话解释、举例、追问或修正，不超出已讲内容，也不预知后续教学。')


def _leaks(text):
    return re.search(r'因为|所以|数了|平均|对折|重合', text or '')


def constrain_disclosure(sid, step, text, stage='live'):
    """Use the stage cue as context; never substitute a fixed line for model output."""
    return str(text or '').strip()[:100]


def preferred_raiser(teacher_text, prior_moves=()):
    """Active doubt comes from 小雨; connecting the class comes from 小明 after a comparison."""
    move = classify_move(teacher_text)
    if move == 'scaffold' or 'scaffold' in prior_moves:
        return 'ming'
    return 'yu'


def utterance_plan(step, text):
    """A short thinking pause, and a second pause before a reason clause."""
    value = str(text or '').strip()
    if step not in ('reason', 'basis', 'revise') or not value:
        return [{'kind': 'claim', 'text': value, 'pause_before_ms': THINKING_MS if value else 0}]
    parts = re.split(r'(?<=[，,])', value, maxsplit=1)
    if len(parts) == 2 and parts[1].strip():
        return [
            {'kind': 'claim', 'text': parts[0], 'pause_before_ms': THINKING_MS},
            {'kind': 'reason', 'text': parts[1], 'pause_before_ms': REASON_PAUSE_MS},
        ]
    return [
        {'kind': 'pause', 'text': '', 'pause_before_ms': REASON_PAUSE_MS},
        {'kind': 'reason', 'text': value, 'pause_before_ms': 0},
    ]


def silence_audio(ms, rate=24000):
    count = max(0, int(rate * int(ms) / 1000))
    return base64.b64encode(b'\x00\x00' * count).decode()


def reason_status(clock, onset_monotonic, now, playback_rate=PLAYBACK_RATE):
    """Whether the reason span had started when the teacher spoke."""
    if not clock or clock.get('reason_start_ms') is None:
        return 'no_reason'
    if not onset_monotonic:
        return 'not_started'
    played = max(0.0, (now - onset_monotonic) * 1000 * playback_rate)
    start = clock['reason_start_ms']
    total = clock.get('audio_ms') or 0
    if played + 40 < start:
        return 'not_started'
    if total and played + 40 >= total:
        return 'heard'
    return 'cut_off'
