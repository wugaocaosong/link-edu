export const PRE = 'pre_service_microteaching'
export const POST = 'in_service_lesson'
export const trackNames = { [PRE]: '职前教师试讲', [POST]: '职后教师优质课' }
export const judges = [
  { id: 'A', name: '数学内容与表达', focus: '表达清晰度、提问质量', hint: '概念和术语是否准确？问题能引出数学解释吗？' },
  { id: 'B', name: '互动与反馈', focus: '互动设计、提问质量', hint: '能否听懂学习者的思路，围绕回答继续追问？' },
  { id: 'C', name: '呈现与组织', focus: '教学节奏、课堂结构、教态与站位', hint: '讲解和练习能否衔接？板书和站位是否方便观察？' },
]
export const pupils = [
  {name:'小明',focus:'举手提问',hint:'课堂中点击学生，可以邀请他提问或说出不同看法。'},
  {name:'小雨',focus:'记录思路',hint:'可以请她解释解题过程，或试试另一种方法。'},
  {name:'小林',focus:'思考中',hint:'可以通过追问，帮助他检验每一步的依据。'}
]
export function lessonSeconds(room, mode, track) {
  if (room) {
    if (Number.isInteger(room.duration_seconds) && room.duration_seconds > 0) return room.duration_seconds
    track = room.assessment_track
    mode = room.mode
  }
  return track === POST ? 2400 : mode === 'fragment' ? 480 : 600
}
export function trackPayload(plan) {
  if (!plan) return {}
  if (![PRE, POST].includes(plan.assessment_track)) throw new Error('请选择测评板块')
  return {
    assessment_track:plan.assessment_track, grade:plan.grade,
    lesson_goal:plan.lesson_goal.trim(), lesson_plan:plan.lesson_plan.trim(),
  }
}
export function startDraft(track, mode) {
  return {
    assessment_track:track, grade:'七年级', topic:'一元一次方程',
    lesson_goal:'能用等式的性质解释解方程的每一步，并代入检验。', lesson_plan:'',
    mode:track===PRE && mode==='fragment'?'fragment':'full',
  }
}
export function trackLabel(room) {
  return room?.assessment_track === POST ? '职后 · 模拟整课' : room?.assessment_track === PRE ? '职前 · 试讲' : ''
}

// This is a playback aid only. Server-side evidence checks still own every score.
export function trackTranscript(room) {
  if (![PRE,POST].includes(room.assessment_track)) return []
  const events=(room.events || []).filter(e=>e.data && Number.isInteger(e.at_ms) && e.at_ms>=0 &&
    (!Number.isFinite(room.wall_elapsed) || e.at_ms<=room.wall_elapsed*1000))
  const completed=new Map(), invalid=new Set()
  for(const {type,data,at_ms} of events) {
    const id=data.reply_id
    if(typeof id!=='string'||!id)continue
    if(type==='playback' && data.status==='playback_completed')completed.set(id,at_ms)
    if(type==='interrupt'||(type==='playback'&&['playback_failed','playback_cancelled','cancelled','interrupted'].includes(data.status)))invalid.add(id)
  }
  return events.filter(({type,data,at_ms})=>{
    if(typeof data.text!=='string'||!data.text.trim())return false
    if(type==='transcript')return true
    return room.assessment_track===POST && type==='student' && !invalid.has(data.reply_id) && completed.get(data.reply_id)>=at_ms
  }).sort((a,b)=>a.at_ms-b.at_ms)
}
