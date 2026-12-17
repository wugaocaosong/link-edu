// The server owns scoring, coverage and the threshold. These descriptions guide human annotation.
export const inServiceCriteria = [
  ['alignment', '目标、内容与活动一致性', 10, '目标一致', [
    '核心目标缺失、严重偏离或有实质性数学错误。', '目标较宽泛，内容与任务衔接不稳。',
    '目标较清楚，主要任务与目标相符。', '目标具体，主要任务与评价始终围绕目标展开。']],
  ['organization', '教学组织与实施', 10, '组织实施', [
    '指令无法执行或课堂组织严重阻碍教学。', '多处指令和节奏问题削弱了练习机会。',
    '主线清楚，指令可理解，时间基本合理。', '讲解示范、练习、过渡与总结衔接恰当。']],
  ['participation', '学生思维与参与', 10, '思维参与', [
    '有充分观察机会，多数学生仍未参与相关任务。', '参与集中于少数学生或多为跟读、报答案。',
    '学生参与主要任务，有回答、演算或解释机会。', '学生广泛参与数学思考，教师利用其思路推进教学。']],
  ['feedback', '理解检查、反馈与教学调整', 10, '反馈调整', [
    '缺乏必要检查，明显误解未得到回应。', '检查较少或反馈多为简单判对错。',
    '能检查理解，针对明显困难提供澄清。', '在关键处检查并据回应调整，用后续任务检验效果。']],
  ['math_content', '数学内容意义与丰富性', 20, '数学意义', [
    '核心概念、方法或关系存在实质错误。', '主要停留在计算步骤，意义和联系解释不足。',
    '内容准确，能解释主要概念或步骤的意义。', '有目的地联系概念、程序、表示或方法，揭示核心意义。']],
  ['math_reasoning_expression', '学生数学推理与表达', 15, '推理表达', [
    '关键思考由教师替代，学生几乎没有推理机会。', '学生主要给结论或按步骤操作，解释机会少。',
    '学生有机会解释理由，完成与目标相称的推理。', '学生承担有意义的论证、概括或策略比较，思路得到利用。']],
  ['math_response', '教师回应学生数学思维', 15, '回应思维', [
    '忽略或误读关键想法，未纠正重要错误。', '多为重复答案或判对错，较少处理思路差异。',
    '理解主要回答并恰当回应，纠正明显错误。', '识别策略和误解，借助追问、比较或延展推进全班理解。']],
  ['math_accuracy', '数学准确性与表达清晰度', 10, '数学准确', [
    '存在未纠正的关键数学错误或误导性推理。', '多处符号或表述含混、逻辑跳跃影响理解。',
    '核心内容和符号准确，轻微疏漏不影响理解。', '概念、推理、符号和示范清晰一致，及时解释并纠正口误。']],
].map(([key, label, weight, short, anchors]) => ({ key, label, weight, short, anchors }))

export const trackStatuses = {
  scored: '已评分',
  NE: '证据不足',
  no_opportunity: '未观察到机会',
  not_applicable: '不适用',
}
export const levels = ['有待改进', '部分达到', '达到要求', '优质体现']
export const grades = ['七年级', '八年级', '九年级']
export const emptyNote = () => ({ status: '', level: null, evidence: [], rationale: '', next_step: '' })
export const hasNote = note => !!(note.status || note.evidence.length || note.rationale.trim() || note.next_step.trim())
export const validTime = (start, duration) => Number.isSafeInteger(start) && start >= 0 && start < duration

export function evidenceTime(ms) {
  const sec = Math.floor(ms / 1000)
  return [Math.floor(sec / 60), sec % 60].map(n => String(n).padStart(2, '0')).join(':')
}

export function noteProblem(note, duration) {
  if (!note.status) return '请选择评价状态。'
  if (note.status === 'scored') {
    if (![1,2,3,4].includes(note.level)) return '请选择 1 至 4 级。'
    if (!note.evidence.length) return '请先在录像中标记证据时间。'
  }
  if (note.evidence.some(e => !validTime(e.start_ms, duration))) return '证据时间超过录像范围。'
  if (note.evidence.some(e => !e.fact.trim())) return '请补全该时刻的课堂事实，或移除此标记。'
  if (!note.rationale.trim()) return note.status === 'scored' ? '请填写判分理由。' : '请说明本项暂不评分的原因。'
  return ''
}

// Deliberately whitelist the fields sent over the wire. No filenames, blobs or local media identifiers.
export function reviewItems(notes) {
  return inServiceCriteria.filter(({key}) => hasNote(notes[key])).map(({key}) => {
    const n = notes[key]
    return {
      key, status: n.status, level: n.status === 'scored' ? n.level : null,
      rationale: n.rationale.trim(), next_step: n.next_step.trim(),
      evidence: n.evidence.map(e => ({start_ms:e.start_ms, fact:e.fact.trim()})),
    }
  })
}

export const draftVersion = 'link-in-service-annotations-v1'
export function readReviewDraft(data, duration, signature) {
  if (data?.format !== draftVersion || data.assessment_track !== 'in_service_lesson' || data.simulated !== false) {
    throw new Error('请选择本页下载的职后整课标注文件。')
  }
  if (data.duration_ms !== duration || (data.recording_signature && data.recording_signature !== signature)) {
    throw new Error('录像与标注不匹配，请先选择原录像。')
  }
  const invalid = () => { throw new Error('标注内容不完整或格式错误，现有记录已保留。') }
  const str = (s, max = 500) => typeof s === 'string' && s.length <= max ? s : invalid()
  if (!grades.includes(data.grade) || !Array.isArray(data.items) || data.items.length > inServiceCriteria.length) invalid()
  const notes = Object.fromEntries(inServiceCriteria.map(({key}) => [key, emptyNote()]))
  const used = new Set()
  for (const n of data.items) {
    if (!Object.hasOwn(notes,n?.key) || used.has(n.key) || typeof n.key !== 'string' ||
        !['', ...Object.keys(trackStatuses)].includes(n.status) ||
        ![null,1,2,3,4].includes(n.level) || !Array.isArray(n.evidence) || n.evidence.length > 5) invalid()
    used.add(n.key)
    notes[n.key] = {
      status:n.status, level:n.status === 'scored' ? n.level : null,
      rationale:str(n.rationale), next_step:str(n.next_step),
      evidence:n.evidence.map(e => validTime(e?.start_ms, duration) ? {start_ms:e.start_ms, fact:str(e.fact)} : invalid()),
    }
  }
  return { topic:str(data.topic,128), lesson_goal:str(data.lesson_goal), grade:data.grade, notes }
}

// A small local signature detects an accidental swap without reading the entire recording into memory.
export async function recordingSignature(file) {
  if (!globalThis.crypto?.subtle) return ''
  const excerpt = new Blob([String(file.size), file.slice(0,65536), file.slice(-65536)])
  const digest = await crypto.subtle.digest('SHA-256', await excerpt.arrayBuffer())
  return Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('')
}
