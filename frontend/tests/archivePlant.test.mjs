import { test } from 'node:test'
import assert from 'node:assert/strict'
import { growthLessons, plantLessonAction, plantPlacement, readPlantCare, recordPlantCare } from '../src/services/archivePlant.js'
import { PRE, POST } from '../src/services/assessmentTracks.js'

const recent = { session_id: 14, state: 'ended', report_state: 'completed', report_version: 2, created_at: '2026-12-12' }
const older = { ...recent, session_id: 18, created_at: '2026-12-05' }
const plan = { id: 44, source_session_id: 14, source_report_version: 2, status: 'suggested', task_text:'先给学生思考时间。' }

test('only ended lessons with real ids are shown, latest first with duplicates removed', () => {
  assert.deepEqual(growthLessons([older, recent, older, { ...older, state:'paused' }, { state:'ended' }]), [recent, older])
  assert.equal(plantLessonAction(null).next.to, '/classroom')
})

test('legacy care ledger carries over only this account’s sessions with actual care', () => {
  const storage = { getItem: key => key.endsWith('.v1') && JSON.stringify({
    used: { 14:{kind:'water'}, 18:{kind:'seen'}, 82:{kind:'fertilizer'} },
  }) }
  assert.deepEqual(readPlantCare(storage, 'new', [recent,older]), { 14:'water' })
  assert.deepEqual(readPlantCare(storage, 'new', []), {})
  assert.deepEqual(readPlantCare({ getItem:()=>'{invalid' }, 'new', [recent]), {})
})

test('repeat care is idempotent regardless of the order of watering and fertilizing', () => {
  assert.equal(recordPlantCare(null, 'water'), 'water')
  assert.equal(recordPlantCare('water', 'water'), 'water')
  assert.equal(recordPlantCare('fertilizer', 'water'), 'both')
  assert.equal(recordPlantCare('water', 'fertilizer'), 'both')
  assert.equal(recordPlantCare('both', 'water'), 'both')
})

test('a practice task must correspond to the selected session and current report version', () => {
  const action = plantLessonAction(recent, [plan])
  assert.equal(action.suggestion,plan.task_text)
  assert.equal(action.next.to.query.practice, '44')
  assert.equal(action.report.to.query.classroom, '14')
  for (const change of [{ status:'superseded' },{ source_session_id:15 },{ source_report_version:1 },{ retest_session_id:52 }]) {
    assert.equal(plantLessonAction(recent,[{...plan,...change}]).suggestion, undefined)
  }
  for (const change of [{ report_state:'deleted' },{ study_attempt:9 },{ study_stage:'pre' }]) {
    assert.equal(plantLessonAction({...recent,...change}, [plan]).suggestion, undefined)
  }
})

test('repeat retains the same assessment track and does not surface stale or restricted feedback', () => {
  for (const track of [PRE,POST]) {
    const lesson = { ...recent, assessment_track:track, report:{assessment_track:track, items:[{next_step:'请学生举例'}]} }
    const action = plantLessonAction(lesson,[plan])
    assert.equal(action.suggestion,'请学生举例')
    assert.deepEqual(action.next.to.query, {assessment:track, repeat:'14'})
    assert.equal(plantLessonAction({...lesson,report_state:'deleted'}).suggestion, undefined)
    assert.equal(plantLessonAction({...lesson,study_attempt:3}).next, undefined)
  }
})

test('desktop stays aligned with the plant and cropped mobile views use a reachable trigger', () => {
  for (const [width,height] of [[1170,768],[1084,720],[1440,900]]) {
    const view = plantPlacement(width,height)
    assert.equal(view.compact,false)
    assert.ok(view.left+view.scale*210 > 0)
  }
  for (const [width,height] of [[390,844],[690,390],[310,700]]) {
    assert.equal(plantPlacement(width,height).compact,true)
  }
})
