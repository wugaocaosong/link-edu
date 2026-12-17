"""Versioned rehearsal scenarios; these are simulated roles, not learner measurements."""

import re


FRACTIONS = {
    'id': 'primary-math-fractions',
    'version': 2,
    'topic': '分数的初步认识',
    'grade': '小学三年级',
    'objective': '解释平均分、几分之一和同一整体，并回应学生的典型误解。',
    'concepts': {
        'equal_parts': {'label': '平均分', 'misconception': '不等分也可以表示二分之一'},
        'unit_fraction': {'label': '几分之一', 'misconception': '分母越大，每份一定越大'},
        'same_whole': {'label': '同一整体', 'misconception': '不同整体的分数份量可以直接比较'},
    },
    'students': {
        'ming': {'focus': '建构求证：理解较稳，老师引导比较后才迁移追问，并试着把大家的想法连起来', 'initial_misconceptions': []},
        'yu': {'focus': '主动质疑：认为不等分也可以表示二分之一，会反问；开放追问、等待或比较后才说出数份的理由', 'initial_misconceptions': ['equal_parts']},
        'lin': {'focus': '结论先行：先说很短的答案，被追问、等待或引导后才补充理由，不主动举手', 'initial_misconceptions': []},
    },
}


def supported_concepts(text):
    """Conservative evidence gate for concept exposure in the fractions scenario."""
    value = re.sub(r'\s+', '', str(text or ''))
    found = set()
    wrong_equal_parts = re.search(r'平均分.{0,8}(不是|不用|不需要).{0,8}(每.{0,3}份|相等)|每.{0,3}份.{0,6}(不一样|不相同|不相等).{0,12}平均分', value)
    if not wrong_equal_parts and (('平均分' in value and re.search(r'每.{0,3}份.{0,8}(一样|同样|相同|相等)', value)) or re.search(
            r'每.{0,3}份.{0,8}(一样|同样|相同|相等).{0,12}平均分', value)):
        found.add('equal_parts')
    if re.search(r'分成.{1,4}份.{0,8}(其中|拿出|取出)一份|分母越大.{0,8}每份越小', value):
        found.add('unit_fraction')
    if not re.search(r'(不需要|无需|不用).{0,8}(同一|同一个|相同).{0,4}整体', value) and re.search(r'(同一|同一个|相同|一样大).{0,4}整体', value) and re.search(
            r'(比较|大小|分数|份)', value):
        found.add('same_whole')
    return found


def scenario_brief(topic=None, subject='小学数学', context=None):
    topic = str(topic or FRACTIONS['topic']).strip()[:128] or FRACTIONS['topic']
    if context:
        from services.assessment_context import IN_SERVICE
        simulation = context['assessment_track'] == IN_SERVICE
        return {
            'id': context['assessment_track'], 'version': 1, 'topic': topic,
            'subject': context['subject'], 'grade': context['grade'], 'objective': context['lesson_goal'],
            'concepts': {},
            'students': {
                'ming': {'focus': '喜欢求证，会比较解法和表示方式，追问推理依据'},
                'yu': {'focus': '愿意尝试，可能忽略条件或把例子当作一般结论，在提示后修正'},
                'lin': {'focus': '先说简短答案，教师追问时再解释步骤和理由，不主动举手'},
            } if simulation else {},
        }
    if subject == '小学数学' and topic == FRACTIONS['topic']:
        return {key: FRACTIONS[key] for key in ('id', 'version', 'topic', 'grade', 'objective', 'concepts', 'students')}
    return {
        'id': 'generic-classroom-v1', 'version': 1, 'topic': topic,
        'subject': str(subject or '其他')[:64], 'grade': '按授课者填写',
        'objective': f'围绕《{topic}》的课程目标组织课堂；系统不预设学科知识点或标准答案。',
        'concepts': {},
        'students': {
            'ming': {'focus': '好奇，喜欢追问理由；只依据老师已经讲过的内容回应'},
            'yu': {'focus': '可能对新概念理解不完整；需要老师提供线索后再修正'},
            'lin': {'focus': '较少主动发言，点名后用简短语言表达当前理解'},
        },
    }
