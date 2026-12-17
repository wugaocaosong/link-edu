<script setup>
import { computed, ref } from 'vue'
import ClassroomReplay from './ClassroomReplay.vue'
import TrackFeedback from './TrackFeedback.vue'
import { PRE, trackTranscript } from '../services/assessmentTracks.js'
import { evidenceTime } from '../services/inServiceReview.js'

const props=defineProps({room:{type:Object,required:true},status:String,busy:Boolean})
const emit=defineEmits(['regenerate','refresh'])
const objection=ref(''), replay=ref(null), replayEvent=ref(null)
const running=computed(()=>props.room.report_state==='running')
const transcript=computed(()=>trackTranscript(props.room))
const valid=computed(()=>props.room.report?.assessment_track===props.room.assessment_track &&
  Array.isArray(props.room.report?.items) && (props.room.assessment_track===PRE || props.room.report.simulated===true))
function seek(ms) {
  replayEvent.value={at_ms:ms}
  replay.value?.scrollIntoView({block:'nearest'})
}
function regenerate() {
  if(!props.busy && !running.value && window.confirm('将根据本节已保存的证据重新生成本板块的反馈，可能消耗授课额度。确认继续？'))
    emit('regenerate',objection.value.trim())
}
</script>

<template>
  <section class="track-report">
    <nav class="no-print">
      <router-link class="review-button" :to="{path:'/classroom',query:{assessment:room.assessment_track,repeat:room.session_id}}">同课题再练</router-link>
      <router-link class="review-button" to="/ai-review">回档案袋</router-link>
      <button type="button" class="review-button" :disabled="busy" @click="$emit('refresh')">刷新状态</button>
    </nav>
    <section v-if="room.report_state!=='completed' || !valid" class="review-panel" role="status">
      <h2>{{room.report_state==='completed'?'本报告与课堂板块不匹配':status}}</h2>
      <p v-if="room.report_error">{{room.report_error}}</p>
      <ul v-if="room.report_state==='insufficient'"><li v-for="reason in room.report_readiness?.reasons" :key="reason">{{reason}}</li></ul>
    </section>
    <div ref="replay" class="no-print"><ClassroomReplay :room="room" :event="replayEvent"/></div>
    <details v-if="transcript.length" class="review-panel no-print">
      <summary>{{room.assessment_track===PRE?'教师试讲转写':'课堂转写 · 含已完整播放的模拟回答'}}（{{transcript.length}} 条）</summary>
      <div class="track-transcript">
        <button v-for="entry in transcript" :key="entry.id" type="button" @click="seek(entry.at_ms)">
          <time>{{evidenceTime(entry.at_ms)}}</time>
          <span><b>{{entry.type==='student'?'模拟学生 · '+(entry.data.name||'学生'):'教师'}}</b>{{entry.data.text}}</span>
        </button>
      </div>
    </details>
    <TrackFeedback v-if="valid && room.report_state!=='deleted'" :report="room.report" seekable @seek="seek"/>
    <details v-if="!running && room.report_state!=='deleted' && (room.report_state!=='insufficient'||room.report_readiness?.eligible)" class="review-panel no-print">
      <summary>{{valid?'反馈复核':'重新生成反馈'}}</summary>
      <label>补充说明（可选）<textarea v-model="objection" maxlength="2000" rows="3" placeholder="请说明需要核对的教学环节或证据。"/></label>
      <button type="button" class="review-button" :disabled="busy" @click="regenerate">重新生成本节反馈</button>
    </details>
  </section>
</template>

<style scoped>
.track-report{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
.track-report nav{display:flex;flex-wrap:wrap;gap:8px}
.track-report nav :nth-child(2){margin-right:auto}
.track-report summary{cursor:pointer}
.track-transcript{display:grid;overflow:auto;max-height:38vh;margin-top:8px}
.track-transcript button{display:flex;align-items:baseline;gap:12px;text-align:left;line-height:1.7;background:transparent;color:inherit;border:0;border-top:1px solid #a8876955;padding:10px;cursor:pointer;overflow-wrap:anywhere}
.track-transcript button:hover{background:#b5875422}
.track-transcript time{flex:none;font-variant-numeric:tabular-nums}
.track-transcript b{margin-right:10px}
.track-report textarea{display:block;width:100%;margin:8px 0 16px;resize:vertical;border:1px solid #a88769;border-radius:10px;padding:12px;background:#fff8ea;color:#402f31;font:inherit}
.track-report label{display:block;margin-top:14px}
@media print{.track-report{display:block}.no-print{display:none!important}}
</style>
