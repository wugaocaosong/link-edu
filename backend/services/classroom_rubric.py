"""LINK's provisional 12-indicator classroom rubric and evidence validation."""

RUBRIC_DOMAINS = [
    {'key': 'goals_content', 'label': '目标与学科内容', 'weight': 25,
     'items': [
         {'key': '1.1', 'label': '目标与课程要求对齐', 'weight': 8,
          'anchors': {
              1: '有课程目标可核对，但目标与要求明显不符，或课堂主要活动持续偏离目标。',
              3: '目标基本符合要求，课堂大体围绕目标；目标表述、活动对应或达成检查存在明显缺口。',
              5: '适用课程要求明确；目标具体，主要活动与目标一致，并通过任务或总结回扣目标。'}},
         {'key': '1.2', 'label': '学科内容准确与解释', 'weight': 9,
          'anchors': {
              1: '关键概念、事实或步骤有可核验错误且未纠正，或解释造成明显混淆。',
              3: '核心内容总体准确，但关键术语、步骤、理由或知识关系解释不完整。',
              5: '内容准确；用合适例子、表征或步骤解释理由与联系，并处理出现的关键误解。'}},
         {'key': '1.3', 'label': '任务与目标匹配', 'weight': 8,
          'anchors': {
              1: '任务与目标关系弱，或产出无法反映目标能力。',
              3: '任务与目标相关，但要求、产出或判断标准不清，覆盖目标有限。',
              5: '任务直接要求运用目标能力；要求和产出清楚，可用于判断学习情况。'}},
     ]},
    {'key': 'implementation_practice', 'label': '教学实施与学科实践', 'weight': 25,
     'items': [
         {'key': '2.1', 'label': '教学结构与节奏', 'weight': 8,
          'anchors': {
              1: '主要环节缺少必要衔接，或时间安排使核心讲解、练习或收束无法完成。',
              3: '主要环节可辨认、整体可跟随，但过渡、候答、练习或收束时间明显不均衡。',
              5: '环节围绕目标有序衔接；讲解、练习、反馈和收束获得合适时间。'}},
         {'key': '2.2', 'label': '讲解与示范可理解性', 'weight': 8,
          'anchors': {
              1: '关键讲解缺少必要步骤或依据；示范与讲解不对应，或关键错误未纠正。',
              3: '主体讲解基本可理解，但部分步骤、原因、结果或语言与演示的对应关系不清。',
              5: '讲解分步清晰；示范对应当前内容，说明关键步骤及原因，过程或结果可辨。'}},
         {'key': '2.3', 'label': '实践与问题解决机会', 'weight': 9,
          'anchors': {
              1: '课程需要学习者实践但未提供相关操作或应用机会，主要停留在教师讲解/演示。',
              3: '提供相关练习或操作，但机会较少、要求单一，或缺少推理、试错及说明结果的空间。',
              5: '学习者实际运用目标能力，完成操作、应用、比较、推理或解决问题，并呈现过程或结果。'}},
     ]},
    {'key': 'interaction_feedback', 'label': '互动与形成性反馈', 'weight': 30,
     'items': [
         {'key': '3.1', 'label': '问题设计与思维要求', 'weight': 10,
          'anchors': {
              1: '问题主要要求重复、辨认或给单一结论，含混/脱离目标，未见进一步思考要求。',
              3: '问题清楚且相关，也出现解释/判断问题，但追问、等待或递进有限。',
              5: '问题推动解释、预测、比较、推理或迁移；有适当等待并用后续问题推进思考。'}},
         {'key': '3.2', 'label': '回应利用与教学调整', 'weight': 10,
          'anchors': {
              1: '有可核验回应，但教师忽略/误读其具体内容，直接转题或重复讲解且未澄清。',
              3: '教师注意并回应答案，但主要确认、复述或一般追问，未明显据此调整/推进。',
              5: '教师准确承接具体想法，据此追问、澄清、调整解释/任务，并检查理解或推进讨论。'}},
         {'key': '3.3', 'label': '反馈具体性与纠错', 'weight': 10,
          'anchors': {
              1: '对可核验产出只给笼统评价，或关键错误未纠正/反馈与产出不对应。',
              3: '反馈与产出相关并指出对错或部分问题，但缺少具体依据、改进方向或后续检查。',
              5: '反馈指向具体内容，说明有效处/问题原因，给出修正或深化方向，并适时检查。'}},
     ]},
    {'key': 'technology_evidence', 'label': '技术融合与学习证据', 'weight': 20,
     'items': [
         {'key': '4.1', 'label': '教学技术与目标的功能匹配', 'weight': 7,
          'anchors': {
              1: '课程需要技术支持，但技术未发挥作用、与目标无关，或明显妨碍任务。',
              3: '技术与目标相关并承担一定功能，但与任务连接或对学习过程的支持不充分。',
              5: '技术承担清楚的教学功能，并与目标、学习任务直接衔接。'}},
         {'key': '4.2', 'label': '学习过程与成果证据', 'weight': 7,
          'anchors': {
              1: '有可检查学习任务，但没有留下可辨认的相关回答、操作过程、作品或结果。',
              3: '出现相关学习证据，但覆盖有限、标准不清或教师未充分利用。',
              5: '获得清楚、与目标相关的回答/操作/作品/结果，能看出过程或达成情况。'}},
         {'key': '4.3', 'label': '评价闭环与课堂收束', 'weight': 6,
          'anchors': {
              1: '完整录像中没有目标检查/结果回看或课堂收束，或已发现关键问题却未回应。',
              3: '出现检查或总结的部分环节，但与目标、后续反馈或结尾回扣连接较弱。',
              5: '检查对应目标；教师利用结果反馈/补充，并归纳重点、回扣目标或说明后续。'}},
     ]},
]

RUBRIC_ITEMS = [item for domain in RUBRIC_DOMAINS for item in domain['items']]
for _domain in RUBRIC_DOMAINS:
    for _item in _domain['items']:
        _item['domain_key'] = _domain['key']
RUBRIC_ITEM_MAP = {item['key']: item for item in RUBRIC_ITEMS}
RUBRIC_PROMPT = '\n'.join(
    f"{domain['label']}：" + '；'.join(
        f"{item['key']} {item['label']}（权重{item['weight']}%）："
        f"1分={item['anchors'][1]} 3分={item['anchors'][3]} 5分={item['anchors'][5]}"
        for item in domain['items'])
    for domain in RUBRIC_DOMAINS)


def _rounded(value):
    return round(value + 1e-9, 2)


def validate_rubric_results(raw_items, events, sources, theory_by_dimension=None):
    """Keep only evidence-backed scores and compute weighted summaries server-side."""
    by_id = {event['id']: event for event in events if type(event.get('id')) is int}
    valid_source_ids = {source.get('id') for source in sources if isinstance(source, dict)}
    completed = {event.get('data', {}).get('reply_id') for event in events
                 if event.get('type') == 'playback' and event.get('data', {}).get('status') == 'playback_completed'}
    invalid_replies = {event.get('data', {}).get('reply_id') for event in events
                       if event.get('type') == 'interrupt' or (event.get('type') == 'playback' and
                       event.get('data', {}).get('status') in ('playback_failed', 'playback_cancelled', 'cancelled'))}
    completed -= invalid_replies | {None, ''}
    submitted = {item.get('key'): item for item in raw_items if isinstance(item, dict)} if isinstance(raw_items, list) else {}
    validated = []
    for spec in RUBRIC_ITEMS:
        item = submitted.get(spec['key'], {})
        refs = item.get('evidence_ids') if isinstance(item.get('evidence_ids'), list) else []
        cited = [event_id for event_id in refs if type(event_id) is int and event_id in by_id and
                 by_id[event_id].get('type') in ('transcript', 'student', 'pose', 'vision', 'playback', 'interrupt', 'mm_tba_action')]
        unconfirmed = any(by_id[event_id].get('type') == 'student' and
                          by_id[event_id].get('data', {}).get('reply_id') not in completed for event_id in cited)
        cited = [event_id for event_id in cited if by_id[event_id].get('type') != 'student' or
                 by_id[event_id].get('data', {}).get('reply_id') in completed]
        # Simulated student turns describe the simulation interaction, never real learner outcomes.
        if spec['key'] == '4.2':
            cited = [event_id for event_id in cited if by_id[event_id].get('type') != 'student']
        substantive = [event_id for event_id in cited if by_id[event_id].get('type') in ('transcript', 'student', 'vision')]
        source_ids = item.get('source_ids') if isinstance(item.get('source_ids'), list) else []
        allowed_source_ids = {source.get('id') for source in (theory_by_dimension or {}).get(spec['key'], [])
                              if isinstance(source, dict) and source.get('id')}
        if not allowed_source_ids:
            allowed_source_ids = valid_source_ids
        source_ids = list(dict.fromkeys(source_id for source_id in source_ids
                                        if source_id in valid_source_ids and source_id in allowed_source_ids))
        status = item.get('status')
        if status not in ('scored', 'not_observed', 'insufficient', 'not_applicable'):
            status = 'insufficient'
        score = item.get('score')
        if status == 'scored' and (type(score) not in (int, float) or score not in (1, 2, 3, 4, 5) or not substantive):
            status, score = 'insufficient', None
        if status != 'scored':
            score = None
        if unconfirmed and status == 'scored':
            status, score = 'insufficient', None
        # Curriculum alignment and subject-matter accuracy need an identifiable instructional source.
        if spec['key'] in ('1.1', '1.2') and status == 'scored' and not source_ids:
            status, score = 'insufficient', None
        if spec['key'] in ('3.2', '3.3') and status == 'scored':
            has_teacher_turn = any(by_id[event_id].get('type') == 'transcript' for event_id in cited)
            has_completed_reply = any(by_id[event_id].get('type') == 'student' and
                                      by_id[event_id].get('data', {}).get('reply_id') in completed
                                      for event_id in cited)
            if not (has_teacher_turn and has_completed_reply):
                status, score = 'insufficient', None
        rationale = str(item.get('rationale') or '')[:1200]
        next_step = str(item.get('next_step') or '')[:800]
        if status == 'insufficient' and not rationale:
            rationale = '现有材料不足以稳定判断这一项；请结合录像和对应课程材料补充核对。'
        if status == 'not_observed' and not rationale:
            rationale = '本次完整记录中未观察到足以评分的相关机会。'
        if status == 'not_applicable' and not rationale:
            rationale = '本项与本节课程目标/任务不适用，原因已在本项说明。'
        validated.append({
            'key': spec['key'], 'domain_key': spec['domain_key'], 'label': spec['label'], 'weight': spec['weight'],
            'score': score, 'status': status, 'rationale': rationale,
            'next_step': next_step, 'evidence_ids': list(dict.fromkeys(cited)),
            'source_ids': source_ids,
            'evidence_notice': '未完成播放的模拟学生回复不作为本项证据。' if unconfirmed else
                ('此项不把虚拟学生发言作为真实学习成果。' if spec['key'] == '4.2' else
                 ('该项引用的是 LINK 模拟互动，不代表真人学生表现。' if any(
                     by_id[event_id].get('type') == 'student' for event_id in cited) else '')),
        })

    domain_summaries = []
    for domain in RUBRIC_DOMAINS:
        children = [item for item in validated if item['key'] in {child['key'] for child in domain['items']}]
        scored = [item for item in children if item['status'] == 'scored']
        scored_weight = sum(item['weight'] for item in scored)
        domain_score = (_rounded(sum(item['score'] * item['weight'] for item in scored) / scored_weight)
                        if scored_weight else None)
        domain_summaries.append({
            'key': domain['key'], 'label': domain['label'], 'weight': domain['weight'],
            'score': domain_score, 'scored_weight': scored_weight,
            'coverage_pct': _rounded(scored_weight / domain['weight'] * 100),
            'scored_count': len(scored), 'item_count': len(children),
        })
    scored = [item for item in validated if item['status'] == 'scored']
    total_weight = sum(item['weight'] for item in scored)
    overall = (_rounded(sum(item['score'] * item['weight'] for item in scored) / total_weight * 20)
               if total_weight else None)
    return {
        'version': 'link-rubric-v0.2', 'scale': '1-5', 'items': validated,
        'domains': domain_summaries, 'overall_score': overall,
        'scored_weight': total_weight, 'coverage_pct': total_weight,
        'scored_count': len(scored), 'item_count': len(validated),
        'notice': 'LINK 操作性试评结果；综合分按已评分项目权重折算，并须结合覆盖率阅读。',
    }
