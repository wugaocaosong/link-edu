import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  draftVersion, emptyNote, inServiceCriteria, noteProblem, readReviewDraft, reviewItems,
} from '../src/services/inServiceReview.js'

const empty = () => Object.fromEntries(inServiceCriteria.map(c => [c.key, emptyNote()]))
const context = {
  format: draftVersion, recording_signature: 'sig', assessment_track: 'in_service_lesson', simulated: false,
  duration_ms: 12000, grade: '七年级', topic: '一元一次方程', lesson_goal: '解释等式性质',
}

test('八项观察指标使用各自四级锚点，分区权重与职后试行量规对应', () => {
  assert.deepEqual(inServiceCriteria.map(c=>c.weight), [10,10,10,10,20,15,15,10])
  assert.ok(inServiceCriteria.every(c=>c.anchors.length===4))
  assert.deepEqual(reviewItems(empty()), [])
})
test('标记时间与原因均可核对，未评分项不会提交数字等级', () => {
  const notes = empty()
  const a = notes.alignment
  a.level=4
  a.status='scored'
  a.rationale='课堂任务与目标一致'
  assert.match(noteProblem(a,12000),/录像/)
  a.evidence=[{start_ms:12000, fact:'学生展示天平',filename:'private.mp4'}]
  assert.match(noteProblem(a,12000),/范围/)
  a.evidence[0].start_ms=0
  assert.equal(noteProblem(a,12000),'')
  assert.deepEqual(reviewItems(notes)[0].evidence,[{start_ms:0,fact:'学生展示天平'}])
  for (const status of ['NE','not_applicable','no_opportunity']) {
    a.status=status
    a.rationale=''
    assert.match(noteProblem(a,12000),/原因/)
    a.rationale='画面未覆盖'
    assert.equal(reviewItems(notes)[0].level,null)
  }
})
test('未完成标注可恢复，忽略导入文件的历史总分并拒绝串课或错录', () => {
  const notes=empty()
  notes.feedback.evidence.push({start_ms:10,fact:''})
  const file={...context,items:reviewItems(notes),report:{overall_score:100}}
  const restored=readReviewDraft(file,12000,'sig')
  assert.deepEqual(restored.notes,notes)
  assert.equal(restored.report,undefined)
  assert.throws(()=>readReviewDraft(file,12001,'sig'))
  assert.throws(()=>readReviewDraft(file,12000,'other'))
  for (const edit of [
    {simulated:true}, {assessment_track:'pre_service_microteaching'}, {items:[...file.items,...file.items]},
    {items:[{...file.items[0],key:'other'}]}, {items:[{...file.items[0],level:5}]},
    {items:[{...file.items[0],evidence:[{start_ms:-1,fact:''}]}]},
  ]) assert.throws(()=>readReviewDraft({...file,...edit},12000,'sig'))
})
