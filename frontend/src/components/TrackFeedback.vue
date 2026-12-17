<script setup>
import { computed, ref, watch } from 'vue'
import { PlayerPlay, Clock } from '@vicons/tabler'
import { evidenceTime, trackStatuses } from '../services/inServiceReview.js'

const props = defineProps({ report: {type:Object, required:true}, seekable:Boolean })
defineEmits(['seek'])
const selectedVersion = ref(null)
watch(() => props.report, () => {selectedVersion.value=null})
const revisions = computed(() => [...(props.report.revisions || [])].reverse().filter(r =>
  r.assessment_track === props.report.assessment_track && r.simulated === props.report.simulated &&
  Number.isInteger(r.version) && r.version !== props.report.version && Array.isArray(r.items)))
const report = computed(() => revisions.value.find(r => r.version === selectedVersion.value) || props.report)
const pre = computed(() => report.value.assessment_track === 'pre_service_microteaching')
const simulated = computed(() => report.value.simulated === true)
const allowTotal = computed(() => !pre.value && report.value.simulated === false &&
  Number.isFinite(report.value.coverage_pct) && report.value.coverage_pct >= 70 &&
  Number.isFinite(report.value.overall_score))
function generatedAt(iso) {
  if (!iso) return ''
  const date = new Date(/Z$|[+-]\d{2}:\d{2}$/i.test(iso) ? iso : iso+'Z')
  return Number.isNaN(date.valueOf()) ? '' : date.toLocaleString('zh-CN',{hour12:false})
}
const judges = {A: '数学内容与表达', B: '互动与反馈', C: '呈现与组织'}
const hasTime = e => Number.isFinite(e?.start_ms) && e.start_ms >= 0
const scored = item => item.status === 'scored' &&
  (pre.value ? Number.isFinite(item.score) : !simulated.value && [1,2,3,4].includes(item.level))
function itemMark(item) {
  if (scored(item)) return pre.value ? item.score + ' 分' : item.level + ' 级'
  if (item.status === 'scored') return '暂不评分'
  return trackStatuses[item.status] || '暂不评分'
}
</script>

<template>
  <section class="track-feedback" aria-label="测评反馈">
    <label class="tf-history" v-if="revisions.length">报告版本
      <select v-model="selectedVersion" aria-label="报告版本">
        <option :value="null">最新 · 第 {{ props.report.version }} 版</option>
        <option v-for="r in revisions" :key="r.version" :value="r.version">历史 · 第 {{ r.version }} 版</option>
      </select>
      <small v-if="selectedVersion">当前展示历史报告</small>
    </label>
    <div class="tf-summary">
      <div>
        <span>{{ pre ? '职前教师试讲' : '职后教师优质课' }} · {{ report.grade }} 数学</span>
        <h2>{{ pre ? '六维试讲反馈' : simulated ? '模拟授课练习反馈' : '真实整课人工试评' }}</h2>
        <p v-if="report.topic">{{ report.topic }}</p>
      </div>
      <div class="tf-total" v-if="pre && report.coverage"><strong>{{ report.coverage }}</strong>已评分维度</div>
      <div class="tf-total" v-if="allowTotal"><strong>{{ report.overall_score }}</strong>试行总分</div>
      <div class="tf-total" v-if="!pre && !simulated && Number.isFinite(report.coverage_pct)">
        <strong>{{ report.coverage_pct }}%</strong>证据覆盖率
      </div>
    </div>
    <p class="tf-version">{{ pre ? 'LINK 六维试讲量规' : '八项量规 · 试行' }} · {{ report.rubric_version }}
      <span v-if="report.version"> · 第 {{ report.version }} 版</span>
      <span v-if="report.revision_of">（复核自第 {{ report.revision_of }} 版）</span>
      <span v-if="report.generated_at"> · {{ generatedAt(report.generated_at) }}</span>
    </p>
    <p class="tf-goal" v-if="report.lesson_goal">教学目标 · {{ report.lesson_goal }}</p>
    <p v-if="report.notice" class="tf-note">{{ report.notice }}</p>
    <template v-if="!pre">
      <p v-if="simulated" class="tf-note">虚拟学生的互动仅用于练习，不代表真人学习表现，不生成优质课总分。</p>
      <p v-else-if="report.coverage_pct < 70" class="tf-note">可评分项目权重不足 70%，暂不提供试行总分。未评分项不计零分。</p>
      <div class="tf-domains" v-if="report.domain_scores?.length">
        <div v-for="domain in report.domain_scores" :key="domain.key">
          <span>{{ domain.label }} · {{ domain.weight }}%</span>
          <template v-if="!simulated">
            <strong>{{ Number.isFinite(domain.score) ? domain.score+' 分' : '暂不评分' }}</strong>
            <template v-if="Number.isFinite(domain.coverage_pct)">
              <progress :aria-label="domain.label+'证据覆盖率'" max="100" :value="domain.coverage_pct"></progress>
              <small>覆盖率 {{ domain.coverage_pct }}%</small>
            </template>
          </template>
        </div>
      </div>
    </template>
    <article v-for="(item,i) in report.items" :key="report.version+'-'+item.key" class="tf-item" :style="{'--item-index':i}">
      <div class="tf-row">
        <h3>{{ i+1 }}　{{ item.label }} <small v-if="!pre">{{ item.weight }}%</small></h3>
        <span class="tf-result" :class="{ 'tf-scored':scored(item) }">{{ itemMark(item) }}</span>
      </div>
      <small v-if="pre && item.judges?.length">{{ item.judges.map(j => '评委 '+j+' · '+judges[j]).join('　') }}</small>
      <p>{{ item.rationale || '缺少可核验的课堂证据。' }}</p>
      <p class="tf-tip" v-if="item.plan_excerpt"><b>教案原文</b>{{ item.plan_excerpt }}</p>
      <p class="tf-tip" v-if="item.plan_alignment"><b>教案对照</b>{{ item.plan_alignment }}</p>
      <div v-for="(e,n) in item.evidence" :key="e.event_id ?? n" class="tf-fact">
        <button v-if="seekable && hasTime(e)" type="button" @click="$emit('seek',e.start_ms)"
          :aria-label="'回看'+evidenceTime(e.start_ms)+'的证据'"><PlayerPlay/>{{ evidenceTime(e.start_ms) }}</button>
        <span v-else-if="hasTime(e)"><Clock/>{{ evidenceTime(e.start_ms) }}</span>
        <span v-else>材料</span>
        <p>{{ simulated || /simulat|virtual|student_reply/.test(e.source_type) ? '模拟 · ' : '' }}{{ e.fact }}</p>
      </div>
      <p class="tf-tip" v-if="item.next_step"><b>改进建议</b>{{ item.next_step }}</p>
    </article>
  </section>
</template>

<style scoped>
.track-feedback {
  container-type:inline-size;
  background:linear-gradient(150deg,#46334ef5,#251f30 50%,#33283b);
  border-radius:20px;
  border:1px solid #fbddfc30;
  color:#fff4ea;
  padding:clamp(14px,2vw,26px);
  font:15px/1.65 "Microsoft YaHei UI","PingFang SC",sans-serif;
  overflow-wrap:anywhere;
  min-width:0;
}
.track-feedback :is(h2,h3,p) {color:inherit;margin:0;font:inherit}
.track-feedback h2 {font-size:1.45em;font-weight:700}
.track-feedback h3 {font-size:1.05em;font-weight:650}
.track-feedback small,.track-feedback .tf-version {font-size:.85em;color:#d7c8de}
.tf-summary,.tf-row {display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.tf-history {display:flex;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:16px;font-size:.92em}
.tf-history select {font:inherit;color:inherit;background:#2e2539;border:1px solid #f2d8ff44;border-radius:10px;padding:7px 12px;cursor:pointer}
.tf-history small {color:#ffd69a}
.tf-summary>div:first-child {margin-right:auto;flex:1 1 240px}
.tf-summary span,.tf-total strong {color:#ffd195}
.tf-total {display:grid;font-size:13px;text-align:center;color:#e6d8ec}
.tf-total strong {font-size:1.7em;line-height:1.25}
.track-feedback :is(.tf-goal,.tf-version,.tf-note) {margin-top:8px}
.track-feedback .tf-note {color:#ffdfb4;font-size:.94em}
.tf-domains {display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}
.tf-domains>div {flex:1 1 215px;display:flex;align-items:center;flex-wrap:wrap;gap:7px 16px;background:#f8d9ff0c;border-radius:14px;padding:12px}
.tf-domains span {flex:auto}
.tf-domains strong {color:#ffc37f}
.tf-domains progress {width:100%;height:7px;accent-color:#e3bcf3}
.tf-item {border-top:1px solid #ffe6f624;margin-top:16px;padding-top:16px}
.tf-row {justify-content:space-between;gap:8px;margin-bottom:6px}
.tf-result {background:#211926aa;border-radius:30px;padding:3px 12px;color:#e1d2eb;font-size:13px}
.tf-scored {color:#39243d;background:#edcef8;font-weight:bold}
.tf-item>p {margin-top:6px;white-space:pre-wrap}
.tf-fact {display:flex;align-items:baseline;gap:12px;border-left:3px solid #debced;background:#fbdaff0c;border-radius:0 10px 10px 0;margin:10px 0;padding:10px 12px;color:#f4e9f8}
.tf-fact :is(button,span) {display:inline-flex;align-items:center;flex:none;gap:5px;color:#ffd296;font:inherit;font-variant-numeric:tabular-nums}
.tf-fact button {cursor:pointer;border:1px solid #ffd9a968;border-radius:12px;padding:3px 8px;background:transparent}
.tf-fact button:hover {background:#ffd6ab18}
.tf-fact svg {width:16px;height:16px}
.tf-tip b {color:#ffc482;margin-right:10px}
@media screen {
  html[data-link-motion="full"] .tf-total strong{font-variant-numeric:tabular-nums}
  html[data-link-motion="full"] .tf-fact:focus-within{background:#ffce8e13;border-color:#ffcf96}
  html[data-link-motion="full"] .tf-fact button:is(:hover,:focus-visible){background:#ffcf96;color:#36253d}
  html[data-link-motion="full"][data-ui-theme="academy"] .track-feedback{background:linear-gradient(146deg,#354b79,#1e2d46 56%,#2b385a)}
  html[data-link-motion="full"][data-ui-theme="academy"] .tf-scored{background:#cfdeff;color:#183265}
}
@media screen and (prefers-reduced-motion:no-preference){
  html[data-link-motion="full"] .track-feedback .tf-item{animation:fact-reveal .36s ease-out backwards;animation-delay:calc(min(var(--item-index),5) * 38ms)}
  html[data-link-motion="full"] .tf-domains progress{transform-origin:left;animation:coverage-fill .58s ease-out}
  html[data-link-motion="full"] .tf-fact,html[data-link-motion="full"] .tf-fact button{transition:background-color .2s,color .2s,border-color .2s}
  html[data-link-motion="full"] .tf-fact svg{transition:translate .2s}
  html[data-link-motion="full"] .tf-fact button:is(:hover,:focus-visible) svg{translate:2px 0}
}
@keyframes fact-reveal{from{opacity:.2;translate:0 6px}}
@keyframes coverage-fill{from{scale:0 1}}
@container (max-width:430px) {
  .tf-summary,.tf-fact {gap:8px;flex-wrap:wrap}
  .tf-summary>div:first-child {flex-basis:100%}
  .tf-total {display:flex;gap:6px;align-items:center}
  .tf-total strong {font-size:1.2em}
  .tf-fact p {flex-basis:100%}
}
@media print {
  .track-feedback,.track-feedback * {background:white!important;color:#222!important;border-color:#ccc!important}
  .tf-item {break-inside:avoid}
}
</style>
