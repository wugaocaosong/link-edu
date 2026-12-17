"""Server-owned rubric and arithmetic for the LINK in-service mathematics pilot."""

PRE_SERVICE = 'pre_service_microteaching'
IN_SERVICE = 'in_service_lesson'
PRE_VERSION = 'link-six-dimensions-v1'
IN_VERSION = 'in-service-math-v0.2'
MIN_COVERAGE = 70

DOMAINS = {'general_classroom': '通用课堂质量', 'math_specific': '数学学科质量'}
IN_SERVICE_ITEMS = {
    'alignment': ('目标、内容与活动一致性', 10, 'general_classroom'),
    'organization': ('教学组织与实施', 10, 'general_classroom'),
    'participation': ('学生思维与参与', 10, 'general_classroom'),
    'feedback': ('理解检查、反馈与教学调整', 10, 'general_classroom'),
    'math_content': ('数学内容意义与丰富性', 20, 'math_specific'),
    'math_reasoning_expression': ('学生数学推理与表达', 15, 'math_specific'),
    'math_response': ('教师回应学生数学思维', 15, 'math_specific'),
    'math_accuracy': ('数学准确性与表达清晰度', 10, 'math_specific'),
}
UNSCORED = ('NE', 'no_opportunity', 'not_applicable')


def _text(value, limit=1600):
    if value is None:
        return ''
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError('评课文字格式或长度不符')
    return value.strip()


def _citation(value, simulated):
    if not isinstance(value, dict):
        raise ValueError('证据格式无效')
    start, fact = value.get('start_ms'), _text(value.get('fact'))
    if type(start) is not int or start < 0 or not fact:
        raise ValueError('证据需包含有效录像时间与可观察事实')
    result = dict(start_ms=start, fact=fact)
    if 'event_id' in value:
        if type(value['event_id']) is not int or value['event_id'] <= 0:
            raise ValueError('证据编号无效')
        result['event_id'] = value['event_id']
    if value.get('end_ms') is not None:
        if type(value['end_ms']) is not int or value['end_ms'] < start:
            raise ValueError('证据结束时间无效')
        result['end_ms'] = value['end_ms']
    if simulated:
        result['source_type'] = _text(value.get('source_type'), 64) or 'simulation'
    else:
        if value.get('source_type', 'video') not in ('video', 'recording', 'transcript+video'):
            raise ValueError('职后人工复核只接受真实课堂录像证据')
        result['source_type'] = 'video'
    return result


def _totals(items):
    # Use quarter-points until the last division to avoid rounding each item.
    scored = [item for item in items if item['status'] == 'scored']
    weight = sum(item['weight'] for item in scored)
    units = sum(item['weight'] * item['level'] for item in scored)
    return weight, round(units * 25 / weight, 2) if weight else None


def in_service_report(items, *, simulated=False):
    """Grade validated video annotations. The media owner also verifies video bounds.

    Simulation evidence is for rehearsal only. It has neither grades nor totals.
    Omitted items remain visible as unscored, including in the coverage denominator.
    """
    if not isinstance(items, list) or len(items) > len(IN_SERVICE_ITEMS):
        raise ValueError('职后测评最多八项')
    submitted = {}
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('key'), str):
            raise ValueError('指标格式无效')
        key = item['key']
        if key not in IN_SERVICE_ITEMS or key in submitted:
            raise ValueError('职后指标不存在或重复')
        submitted[key] = item

    results = []
    for key, (label, weight, domain) in IN_SERVICE_ITEMS.items():
        item = submitted.get(key, {})
        status, level = item.get('status', 'NE'), item.get('level')
        if status not in ('scored', *UNSCORED):
            raise ValueError('职后指标状态无效')
        if status == 'scored':
            if simulated or type(level) is not int or level not in (1, 2, 3, 4):
                raise ValueError('仅真实课堂可按 1 至 4 级评分')
        elif level is not None:
            raise ValueError('未评分指标须保留空等级')
        if not isinstance(item.get('evidence', []), list):
            raise ValueError('证据应为列表')
        evidence = [_citation(row, simulated) for row in item.get('evidence', [])]
        reason = _text(item.get('rationale'))
        if status == 'scored' and (not evidence or not reason):
            raise ValueError('评分必须引用录像片段并说明判定依据')
        if status in ('no_opportunity', 'not_applicable') and not reason:
            raise ValueError('请说明未观察到机会或不适用的原因')
        entry = dict(key=key, label=label, domain=domain, weight=weight, level=level, status=status,
                     rationale=reason or '尚无可判断本项的完整课堂证据。', evidence=evidence,
                     next_step=_text(item.get('next_step')))
        results.append(entry)

    domains = []
    for code, name in DOMAINS.items():
        rows = [row for row in results if row['domain'] == code]
        total = sum(row['weight'] for row in rows)
        covered, score = _totals(rows)
        domains.append(dict(key=code, label=name, weight=total, score=score,
                            coverage_pct=round(covered * 100 / total, 2)))
    coverage, overall = _totals(results)
    return dict(assessment_track=IN_SERVICE, rubric_version=IN_VERSION, simulated=simulated,
                coverage_pct=coverage, min_coverage_pct=MIN_COVERAGE,
                overall_score=overall if coverage >= MIN_COVERAGE and not simulated else None,
                domain_scores=domains, items=results,
                notice=('虚拟学生仅用于模拟练习，不代表真实学生的学习表现。请使用完整课堂录像进行职后测评。'
                        if simulated else '试行量规仅供课堂复盘。证据覆盖率达到 70% 才提供试行总分，不与职前成绩合并或排名。'))
