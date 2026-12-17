import test from 'node:test'
import assert from 'node:assert/strict'
import { PRE, POST, judges, pupils, startDraft, trackPayload, lessonSeconds, trackLabel, trackTranscript } from '../src/services/assessmentTracks.js'
import { classroomStartBlockers } from '../src/services/classroomStatus.js'

test('以测评板块确定课堂时限，旧课堂和复练仍取原时限', () => {
  assert.equal(lessonSeconds({ mode: 'full' }, 'full', POST),600)
  assert.equal(lessonSeconds({ mode: 'fragment' }),480)
  assert.equal(lessonSeconds(null,'fragment',PRE),480)
  assert.equal(lessonSeconds(null,'full',PRE),600)
  assert.equal(lessonSeconds(null,'full',POST),2400)
  assert.equal(lessonSeconds({assessment_track:POST,mode:'full'}),2400)
  assert.equal(lessonSeconds({duration_seconds:480},'full',POST),480)
  assert.equal(startDraft(POST,'fragment').mode,'full')
})

test('旧入口、职前试讲与职后模拟的选择和标记不混淆', () => {
  assert.deepEqual(trackPayload(null),{})
  assert.throws(()=>trackPayload({assessment_track:'full'}))
  const lesson={...startDraft(PRE,'fragment'),lesson_plan:'  尝试移项  ',lesson_goal:' 等式的性质 '}
  assert.deepEqual(trackPayload(lesson),{assessment_track:PRE,lesson_plan:'尝试移项',lesson_goal:'等式的性质',grade:'七年级'})
  assert.equal(trackLabel({mode:'full'}),'')
  assert.match(trackLabel(lesson),/职前/)
  assert.match(trackLabel(startDraft(POST)),/模拟/)
  assert.equal(judges.length,3)
  assert.equal(pupils.length,3)
  assert.ok(judges.every(j=>!pupils.some(p=>j.name===p.name)))
})

test('评委旁听无需学生语音，但仍须语音识别、设备授权和评课服务', () => {
  const service={configured:true,pricing_confirmed:true,status:'available'}
  const options={consent:true,cameraConsent:true,capabilities:{services:{asr:service,dialogue:service},capacity:{available:5}}}
  const codes=o=>classroomStartBlockers({...options,...o}).map(b=>b.code)
  assert.ok(codes({}).includes('tts_missing'))
  assert.ok(!codes({judgesOnly:true}).includes('tts_missing'))
  assert.ok(codes({judgesOnly:true,consent:false}).includes('audio_consent'))
  assert.ok(codes({judgesOnly:true,cameraConsent:false}).includes('camera_consent'))
  assert.ok(codes({judgesOnly:true,capabilities:{services:{}}}).includes('asr_missing'))
  assert.ok(codes({judgesOnly:true,capabilities:{services:{}}}).includes('dialogue_missing'))
})

test('逐字稿按课堂时钟排序，只展示本板块实际完成的互动', () => {
  const events=[
    {type:'student',at_ms:2300,data:{reply_id:'ok',text:'我知道'}},
    {type:'transcript',at_ms:1300,data:{text:'请问'}},
    {type:'assessment_context',at_ms:0,data:{text:'教案不可伪装成转写'}},
    {type:'student',at_ms:2500,data:{reply_id:'unfinished',text:'未播完'}},
    {type:'student',at_ms:2600,data:{reply_id:'stop',text:'中断'}},
    {type:'playback',at_ms:2700,data:{reply_id:'ok',status:'playback_completed'}},
    {type:'playback',at_ms:2800,data:{reply_id:'stop',status:'playback_completed'}},
    {type:'interrupt',at_ms:2900,data:{reply_id:'stop'}},
    {type:'transcript',at_ms:3500,data:{text:'超时'}}]
  const result=assessment_track=>trackTranscript({events,assessment_track,wall_elapsed:3}).map(e=>e.data.text)
  assert.deepEqual(result(PRE),['请问'])
  assert.deepEqual(result(POST),['请问','我知道'])
  assert.deepEqual(result(undefined),[])
})
