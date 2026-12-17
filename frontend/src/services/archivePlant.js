import { PRE, POST } from './assessmentTracks.js'

const validId = id => Number.isSafeInteger(Number(id)) && Number(id) > 0
const reportStates = {
  completed: '查看报告', running: '评课进度', failed: '检查报告',
  insufficient: '查看证据', deleted: '查看课堂', idle: '查看课堂',
}

export function growthLessons(history) {
  const unique = new Map()
  for (const lesson of history) {
    if (lesson.state !== 'ended' || !validId(lesson.session_id)) continue
    unique.set(String(lesson.session_id), lesson)
  }
  return Array.from(unique.values()).sort((a, b) =>
    Date.parse(b.created_at) - Date.parse(a.created_at) || b.session_id - a.session_id)
}

// Each lesson counts once, including when both actions have been used.
export function recordPlantCare(previous, kind) {
  return !previous || previous === kind ? kind : 'both'
}

// Only keep the classroom id and action. Nothing here changes a report or score.
export function readPlantCare(storage, key, lessons) {
  try {
    const local = JSON.parse(storage.getItem(key) || 'null')
    if (local && typeof local === 'object' && !Array.isArray(local)) {
      return Object.fromEntries(Object.entries(local).filter(([id, kind]) =>
        validId(id) && ['water', 'fertilizer', 'both'].includes(kind)))
    }
    const old = JSON.parse(storage.getItem('link.archive.plant-care.v1') || 'null')?.used
    if (old) {
      // The former ledger was shared. Import only this account’s own sessions.
      const care = {}
      for (const { session_id } of lessons) {
        const kind = old[session_id]?.kind
        if (kind === 'water' || kind === 'fertilizer') care[session_id] = kind
      }
      return care
    }
  } catch { /* Local storage is optional. */ }
  return {}
}

export function plantLessonAction(lesson, plans = []) {
  const standard = { label: '开始训练', to: '/classroom' }
  if (!lesson) return { next: standard }
  const id = String(lesson.session_id)
  const report = {
    label: reportStates[lesson.report_state] || '查看课堂',
    to: { path: '/ai-review', query: { classroom: id } },
  }
  // Experiment participants receive only the feedback allowed by the experiment page.
  if (lesson.study_attempt || lesson.study_stage) return { report }
  const completed = lesson.report_state === 'completed'
  const track = lesson.assessment_track
  if (track === PRE || track === POST) {
    const items = completed && lesson.report?.assessment_track === track && lesson.report.items
    const suggestion = Array.isArray(items) && items.find(item => typeof item?.next_step === 'string' && item.next_step.trim())
    return {
      report, suggestion: suggestion?.next_step,
      next: { label: '同课题再练', to: { path: '/classroom', query: { assessment: track, repeat: id } } },
    }
  }
  const task = completed && plans.find(plan =>
    plan.status === 'suggested' && validId(plan.id) && String(plan.source_session_id) === id &&
    plan.source_report_version === lesson.report_version && !plan.retest_session_id)
  if (task) {
    return {
      report, suggestion: task.task_text,
      next: { label: '开始复练', to: { path: '/classroom', query: { practice: String(task.id) } } },
    }
  }
  return { report, next: standard }
}

// Source pixels are shared by both archive backgrounds (3344 × 1882).
export function plantPlacement(width, height) {
  const scale = Math.max(width / 1672, height / 941)
  const left = (width - 1672 * scale) / 2
  const top = (height - 941 * scale) / 2
  const bottom = top + 394 * scale
  const compact = left + 172 * scale < 10 || top + 60 * scale < 0 ||
    bottom + 218 > height || scale < .64
  return { scale, left, top, compact }
}
