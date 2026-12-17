<script setup>
import { computed, defineAsyncComponent, nextTick, ref } from 'vue'
import { ArrowLeft, Book, ChevronRight, Clock, FileCheck, FileImport, History, Loader, Notebook, PlayerPlay, Presentation, School, Video, X } from '@vicons/tabler'
import { PRE, POST, judges, pupils, trackNames, lessonSeconds } from '../services/assessmentTracks.js'
import ClassroomCountdown from './ClassroomCountdown.vue'
import ClassroomDialog from './ClassroomDialog.vue'

const InServiceReview = defineAsyncComponent(() => import('./InServiceReview.vue'))
const draft=defineModel({type:Object,required:true})
const emit=defineEmits(['prepare','back','history','ordinary'])
defineProps({warningMessage:String})
const track=computed(()=>draft.value.assessment_track)
const pre=computed(()=>track.value===PRE)
const seconds=computed(()=>lessonSeconds(null,draft.value.mode,track.value))
const people=computed(()=>pre.value?judges:pupils)
const chosen=ref(-1), editing=ref(false), review=ref(false), showRubric=ref(false)
const planText=ref(''), warning=ref(''), reading=ref(false), planFile=ref(null), lobby=ref(null)
let preMode=pre.value?draft.value.mode:'full', readingId=0
function switchTrack(next) {
  if (next===track.value) return
  if(pre.value) preMode=draft.value.mode
  draft.value={...draft.value,assessment_track:next,mode:next===PRE?preMode:'full'}
  chosen.value=-1
}
function editPlan() {
  planText.value=draft.value.lesson_plan
  warning.value=''
  editing.value=true
}
async function read(file) {
  if(!file)return
  const id=++readingId
  reading.value=true
  warning.value=''
  try {
    const {readPlan}=await import('../services/lessonPlan.js')
    const text=await readPlan(file)
    if(id===readingId)planText.value=text
  } catch(e) {
    if(id===readingId) warning.value=/[\u4e00-\u9fa5]/.test(e.message)?e.message:'读取失败，请粘贴教案正文。'
  } finally {
    if(id===readingId)reading.value=false
    if(planFile.value)planFile.value.value=''
  }
}
function stopReading(value){
  if(!value){readingId++;reading.value=false}
}
function applyPlan(){
  draft.value.lesson_plan=planText.value.trim()
  editing.value=false
}
function openReview(value) {
  review.value=value
  nextTick(()=>{lobby.value.scrollTop=0;lobby.value.focus()})
}
const ready=computed(()=>draft.value.topic.trim()&&draft.value.lesson_goal.trim()&&draft.value.lesson_plan.length<=4000)
function prepare(){
  if(!ready.value) return
  emit('prepare')
}
</script>
<template>
  <section ref="lobby" class="math-lobby" :class="{post:!pre,review}" tabindex="-1" aria-label="初中数学双板块测评">
    <InServiceReview v-if="review" :lesson="draft" @back="openReview(false)" />
    <template v-else>
      <header class="lobby-header">
        <button type="button" class="minor" title="返回演绎厅" aria-label="返回演绎厅" @click="emit('back')"><ArrowLeft/><span>返回演绎厅</span></button>
        <nav aria-label="测评板块">
          <button type="button" v-for="t in [PRE,POST]" :key="t" :aria-pressed="t===track" @click="switchTrack(t)">
            <Presentation v-if="t===PRE"/><School v-else/>{{trackNames[t]}}
          </button>
        </nav>
        <div class="lobby-links">
          <button type="button" class="minor" title="常规练习" aria-label="常规练习" @click="emit('ordinary')"><Notebook/><span>常规练习</span></button>
          <button type="button" class="minor" title="历史课堂" aria-label="历史课堂" @click="emit('history')"><History/><span>历史课堂</span></button>
        </div>
      </header>
      <div class="lobby-body">
        <section class="math-scene" :aria-label="pre?'职前试讲评委席':'职后演练虚拟学生席'">
          <div class="class-paint">
            <div class="chalk">
              <img src="/assets/brand-icon.png" alt=""/>
              <h2 :key="track">{{pre?'职前试讲':'整课演练'}}</h2>
              <div class="board-clock">
                <svg v-for="side in ['left','right']" :key="side" :class="['chalk-branch', side]" aria-hidden="true" viewBox="0 0 84 50" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round">
                  <path pathLength="1" d="M81 46Q33 43 15 12M18 16Q17 5 4 3q0 10 14 13ZM28 27q-7-10-2-19 9 9 2 19Zm3 2q-14 2-21-7 10-2 21 7Zm13 8q-8-8-6-17 10 7 6 17Zm3 1q-11 6-22-1 12-5 22 1Zm12 5q-8-7-7-13 9 4 7 13Z"/>
                </svg>
                <Clock/><ClassroomCountdown :seconds="seconds"/>
              </div>
            </div>
          </div>
          <div class="chalk-dust" aria-hidden="true"><i v-for="n in 12" :key="n" :style="{'--n':n}"/></div>
          <div class="seats">
            <button type="button" v-for="(person,i) in people" :key="person.name" :aria-pressed="chosen===i" @click="chosen=chosen===i?-1:i">
              <i aria-hidden="true"></i>
              <span><strong>{{person.name}}</strong><small>{{pre?'评委 '+person.id:person.focus}}</small></span>
            </button>
          </div>
          <div v-if="chosen>=0" :key="chosen" class="role-bubble" role="status">
            <strong>{{people[chosen].focus}}</strong>{{people[chosen].hint}}
            <button aria-label="收起人物说明" @click="chosen=-1"><X/></button>
          </div>
        </section>
        <form class="setup" @submit.prevent="prepare">
          <h2><Book aria-hidden="true"/>课前准备</h2>
          <p v-if="warningMessage" role="alert">{{warningMessage}}</p>
          <div class="pair">
            <label>初中数学<select v-model="draft.grade"><option v-for="g in ['七年级','八年级','九年级']" :key="g">{{g}}</option></select></label>
            <label>训练时长<select v-model="draft.mode" :disabled="!pre">
              <option value="full">{{pre?'10 分钟试讲':'40 分钟整课'}}</option>
              <option v-if="pre" value="fragment">8 分钟片段</option>
            </select></label>
          </div>
          <label>课题<input v-model="draft.topic" required maxlength="128" placeholder="输入本节数学课题"/></label>
          <label>教学目标<textarea rows="2" required v-model="draft.lesson_goal" maxlength="500" placeholder="本节课希望学生能做到什么？"></textarea></label>
          <div class="actions">
            <button type="button" class="strip" :class="{'plan-ready':draft.lesson_plan}" @click="editPlan" @dragover.prevent @drop.prevent="editPlan();read($event.dataTransfer.files[0])">
              <FileCheck v-if="draft.lesson_plan"/><FileImport v-else/>{{draft.lesson_plan?'教案已核对':'导入教案'}}<small>{{draft.lesson_plan?draft.lesson_plan.length+' 字':'选填'}}</small><ChevronRight/>
            </button>
            <button type="button" class="strip" @click="showRubric=true">
              <Book/>{{pre?'职前六维反馈':'职后八项量规'}}<small>{{pre?'三位评委':'v0.2 试行'}}</small><ChevronRight/>
            </button>
          </div>
          <p class="hint">{{pre?'面向师范生和职前教师。请直接试讲，三位评委全程旁听，课后按六维反馈。':'面向在职教师。虚拟学生可点名互动。演练只做训练反馈，优质课试评请使用真实整课录像。'}}</p>
          <div class="launch">
            <button v-if="!pre" type="button" class="start" @click="openReview(true)"><Video/>真实整课录像复盘<ChevronRight/></button>
            <button type="submit" :class="pre?'start':'video-link'" :disabled="!ready"><PlayerPlay/>{{pre?'准备试讲':'准备模拟整课'}}</button>
          </div>
        </form>
      </div>
      <ClassroomDialog v-model="editing" title="核对教学设计" @update:model-value="stopReading">
        <div class="plan-editor" @dragover.prevent @drop.prevent="read($event.dataTransfer.files[0])">
          <input ref="planFile" type="file" hidden accept=".docx,.pdf,.txt,.md" @change="read($event.target.files[0])"/>
          <button class="class-btn secondary plan-picker" :aria-busy="reading" :disabled="reading" @click="planFile.click()">
            <Loader v-if="reading"/><FileImport v-else/>{{reading?'读取中…':'选择或拖入教案'}}
          </button>
          <small>DOCX、文字版 PDF、TXT、MD，最大 12 MB</small>
          <p v-if="warning" role="alert">{{warning}}</p>
          <label>教案正文<textarea v-model="planText" rows="8" :disabled="reading" placeholder="可粘贴教学设计，保留目标、关键活动和评价任务。"></textarea></label>
          <p :class="{over:planText.length>4000}">{{planText.length}} / 4000 字 {{planText.length>4000?'请精简后再确认。':''}}</p>
          <small>开课时只提交核对后的文字。请先删去学生姓名等个人信息。教案用于对照，课堂实施以实际记录为准。</small>
          <div><button class="text-action" @click="planText=''">清空</button><button class="class-btn" :disabled="reading||planText.length>4000" @click="applyPlan">确认使用</button></div>
        </div>
      </ClassroomDialog>
      <ClassroomDialog v-model="showRubric" :title="pre?'职前教师试讲 · 六维反馈':'职后教师优质课 · 八项试行量规 v0.2'">
        <div class="rubric-intro">
          <template v-if="pre">
            <p>面向初中数学片段试讲。评委分工互补，提问质量由两位评委从不同角度观察，汇总为同一项。</p>
            <section v-for="j in judges" :key="j.id"><b>{{j.id}} · {{j.name}}</b><p>{{j.focus}}</p><small>{{j.hint}}</small></section>
            <p>缺少可核实的互动或画面时，相应维度暂不评分。可回看证据后复练。</p>
          </template>
          <template v-else>
            <p>首轮建议七、八年级，约 40 分钟。查看完整课堂录像并标注证据，教案、课件和学生作品作为补充。</p>
            <section><b>通用课堂质量 · 40%</b><p>目标、内容与活动一致性，教学组织与实施，学生思维与参与，理解检查、反馈与教学调整。各占 10%。</p></section>
            <section><b>数学学科质量 · 60%</b><p>数学内容意义与丰富性 20%，学生数学推理与表达 15%，教师回应学生数学思维 15%，数学准确性与表达清晰度 10%。</p></section>
            <p>按 1–4 级人工试评。未评分项不计零分，有效权重达到 70% 才显示试行总分。独立复盘，不参与跨板块排名。</p>
          </template>
        </div>
      </ClassroomDialog>
    </template>
  </section>
</template>
<style scoped>
.math-lobby{--edge:#f6c9ff3d;--accent:#ffcb92;height:100%;width:100%;min-height:0;overflow:auto;outline:none;color:#fff7f0;display:flex;flex-direction:column;gap:14px;padding:14px 16px 18px;background:radial-gradient(ellipse at 94% 100%,#684767,transparent 46%),radial-gradient(at 22% 0,#49324c,transparent 62%),#21182d;scrollbar-width:thin;font-size:clamp(14px,1vw,17px)}
.math-lobby.review{display:block}
.math-lobby *{box-sizing:border-box}
.math-lobby :where(.lobby-header,.lobby-body) button{display:flex;align-items:center;justify-content:center;gap:.55em;cursor:pointer;border:1px solid transparent;color:inherit;font:inherit;transition:background .2s,transform .2s,border-color .2s}
.math-lobby :is(.lobby-header,.lobby-body) button:focus-visible{outline:2px solid #ffd292;outline-offset:2px}
.math-lobby :is(.lobby-header,.lobby-body) svg{width:1.28em;height:1.28em;flex:none}
.lobby-header{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:10px}
.lobby-header .minor{border-color:var(--edge);background:#fff1;border-radius:12px;padding:.62em 1em;justify-self:start}
.lobby-links{display:flex;align-items:center;justify-self:end;gap:6px;white-space:nowrap}
.lobby-links .minor{padding-inline:.72em}
.lobby-header>.minor{white-space:nowrap}
.lobby-header nav{display:flex;gap:3px;padding:4px;border-radius:36px;background:#13091e5e;border:1px solid var(--edge)}
.lobby-header nav button{padding:.62em clamp(18px,2.45vw,46px);background:transparent;border-radius:32px;font-size:1.06em}
.lobby-header nav [aria-pressed=true]{background:linear-gradient(120deg,#efcef9,#c99eea);font-weight:700;color:#33203b;box-shadow:inset 0 1px #fff8,0 2px 12px #bb7fe744}
.lobby-header :is(.minor,nav button[aria-pressed=false]):hover,.setup .strip:hover{background-color:#e9beff2b;border-color:#ffd694aa}
.lobby-body{display:grid;grid-template-columns:minmax(0,1fr) clamp(340px,30vw,495px);gap:16px;flex:1;min-height:min-content}
.math-scene,.setup{border-radius:20px;overflow:hidden;box-shadow:0 4px 20px #1f112926}
.math-scene{position:relative;isolation:isolate;container-type:size;min-height:470px;background:#52334c}
.class-paint{position:absolute;z-index:-1;top:0;left:50%;transform:translateX(-50%);width:max(100cqw,150cqh);height:clamp(100cqh,66.667cqw,117cqh);background:url('/assets/warm-studio/classroom.png') center/100% 100% no-repeat}
.chalk{position:absolute;inset:8.5% 22.8% 61.1% 26.6%;display:flex;flex-flow:column;align-items:center;justify-content:center;gap:1.6cqh;color:#fff3d2;text-shadow:0 2px 4px #29262055}
.chalk img{height:5.1cqh;filter:sepia(80%) saturate(160%)}
.chalk h2{position:relative;font:bold min(6.1cqh,5.3cqw)/1.32 STKaiti,KaiTi,SimSun,serif;letter-spacing:.14em;padding-left:.14em;margin:0;color:inherit}
.chalk h2:after{content:'';position:absolute;top:104%;left:4%;right:4%;height:1.5cqh;border-top:.33cqh solid #f7d796;border-radius:50%;transform:rotate(-1.6deg)}
.board-clock{position:relative;display:flex;align-items:center;gap:1.4cqh;border:1px solid #fbe6b54a;border-radius:2.2cqh;background:#f6d7ad12;padding:.85cqh 2.45cqh;margin-top:.8cqh;font-size:2.8cqh}
.math-scene .board-clock .chalk-branch {position:absolute;bottom:7%;width:8.7cqh;height:auto;color:#ffde99;opacity:.88;stroke-width:1.6;pointer-events:none}
.chalk-branch.left {right:109%}
.chalk-branch.right {left:109%;scale:-1 1}
@container (aspect-ratio < 2 / 3) { .chalk-branch {display:none} }
.board-clock :deep(small){display:none}
.board-clock :deep(.countdown-digits){font:600 4.7cqh/1.1 "Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums;color:#fff2d7;letter-spacing:.02em;min-width:0}
.seats{display:grid;position:absolute;inset:auto 7% 5.2% 10%;grid-template-columns:repeat(3,1fr)}
.seats button{min-width:0;padding:0;background:none;flex-flow:column;position:relative}
.seats i{display:block;width:min(100%,35cqh);aspect-ratio:1;background:url('/assets/characters/pixel/judges.png') 3% 50% /300% 100% no-repeat;filter:drop-shadow(1px 4px 2px #51214065);transition:transform .26s}
.seats button:nth-child(2) i{background-position:50% 50%}
.seats button:nth-child(3) i{background-position:97% 50%}
.post .seats button i{background-size:400% 300%;width:min(100%,37cqh)}
.post .seats button:first-child i{background-image:url('/assets/characters/pixel/ming.png');background-position:33.3333% 50%}
.post .seats button:nth-child(2) i{background-image:url('/assets/characters/pixel/yu.png');background-position:66.6667% 0}
.post .seats button:nth-child(3) i{background-image:url('/assets/characters/pixel/lin.png');background-position:0 50%}
.seats span{display:grid;gap:.13em;padding:.55em .8em;min-width:min(100%,9em);font-size:clamp(11px,1.7cqw,18px);border-radius:15px;background:linear-gradient(120deg,#452339dc,#312239e0);border:1px solid #fde6ba75;backdrop-filter:blur(12px)}
.seats span small{color:#ffe1c1}
.seats button:is(:hover,[aria-pressed=true]) i{transform:translateY(-4px);filter:drop-shadow(0 0 10px #ffd589aa)}
.seats button:is(:hover,[aria-pressed=true]) span{border-color:#ffda93}
.role-bubble{position:absolute;left:50%;top:25%;transform:translate(-50%,-50%);display:grid;gap:.45em;color:#fffcf4;background:#32253bef;padding:1em 3em 1em 1.3em;border-radius:18px;box-shadow:0 5px 20px #281b3744;border:1px solid #f5ce96a3;width:max-content;max-width:90%;line-height:1.6}
.role-bubble strong{color:var(--accent)}
.role-bubble button{position:absolute;right:.6em;top:.6em;background:none}
.setup{display:flex;flex-direction:column;justify-content:space-evenly;gap:clamp(9px,1.4vh,18px);padding:clamp(15px,2.2vh,32px) clamp(17px,1.6vw,30px);background:radial-gradient(ellipse at 0 0,#98699a66,transparent 52%),linear-gradient(145deg,#4e385b99,#33243fe6 55%,#513650ca);border:1px solid var(--edge);box-shadow:inset 1px 1px 2px #ffd4d84d}
.setup h2{font-size:1.48em;text-align:center;margin:0;color:#fff4ec;letter-spacing:.07em}
.setup .pair{display:grid;grid-template-columns:1fr 1.1fr;gap:.85em}
.setup label,.plan-editor label{display:grid;gap:5px;min-width:0;font-size:.95em;color:#fae7fa}
.setup :is(input,textarea,select),.plan-editor textarea{display:block;width:100%;min-width:0;padding:.68em .86em;font:inherit;font-size:1.08em;line-height:1.4;border-radius:11px;border:1px solid var(--edge);background:#f1ccff0f;color:#fff;resize:none}
.setup option{background:#332942;color:white}
.setup label :focus{border-color:var(--accent);outline:none}
.setup select:disabled{opacity:1;appearance:none}
.setup .actions,.launch{display:grid;gap:.55em}
.launch{margin-inline:clamp(14px,2.6vw,44px)}
.setup .strip,.setup .video-link{background:#e3bfff0e;border-color:var(--edge);border-radius:13px;padding:.75em .85em}
.setup .strip svg:first-child,.setup .video-link svg:first-child{color:var(--accent)}
.setup .strip small{margin-left:auto;color:#dec9e5}
.setup .hint{font-size:.92em;line-height:1.55;color:#e7d8e9;margin:0}
.setup .start{font-size:1.14em;font-weight:bold;min-height:clamp(44px,6vh,62px);border-radius:32px;background:linear-gradient(105deg,#ffd39f,#ffad62);color:#382032;box-shadow:inset 0 1px 1px #fff9,0 6px 20px #ffac6126}
.setup .start:disabled{opacity:.55;cursor:default}
.setup .start:not(:disabled):hover,.setup .video-link:hover{transform:translateY(-2px)}
.setup .video-link{background:#d5abf415;border-radius:32px;color:#ffdfbd}
.plan-editor,.rubric-intro{display:grid;gap:12px;color:var(--link-paper)}
.math-lobby .plan-editor button{cursor:pointer;font:inherit;min-height:40px;padding:9px 17px;color:var(--link-paper);border-radius:14px;border:1px solid var(--link-line);background:var(--link-tint)}
.math-lobby .plan-editor button:disabled{cursor:default;opacity:.5}
.math-lobby .plan-editor button:enabled:is(:hover,:focus-visible){border-color:var(--link-focus);box-shadow:0 0 0 3px var(--link-tint)}
.math-lobby .plan-editor .class-btn:not(.secondary){background:linear-gradient(120deg,#ffdda7,#ffb27b);color:#3a2036;border-color:#ffc489;font-weight:700;padding-inline:26px;border-radius:22px}
html[data-ui-theme="academy"] .math-lobby .plan-editor .class-btn:not(.secondary){background:var(--pill);border-color:#4263bc;color:white}
.math-lobby .plan-editor .plan-picker {border-style:dashed;border-width:1px;min-height:66px}
.math-lobby .plan-editor .plan-picker svg {width:22px;height:22px;color:var(--link-focus)}
.math-lobby .plan-editor label {color:var(--link-paper)}
.math-lobby .plan-editor textarea {color:var(--link-paper);border-color:var(--link-line)}
.math-lobby .plan-editor textarea::placeholder {color:var(--link-muted);opacity:.77}
.math-lobby .plan-editor textarea:focus {border-color:var(--link-focus)}
.math-lobby .rubric-intro section {background:var(--link-tint);border:1px solid var(--link-line)}
.math-lobby :is(.rubric-intro,.plan-editor) small {color:var(--link-muted)}
.plan-picker{display:flex;align-items:center;justify-content:center;gap:.7em}
.plan-picker svg{width:1.3em;height:1.3em}
.plan-editor textarea{color:var(--class-ink);border-color:var(--line);margin-top:6px}
.plan-editor>div{display:flex;justify-content:space-between}
.plan-editor p,.rubric-intro p{margin:0;line-height:1.65}
.plan-editor small,.rubric-intro small{color:var(--class-muted);line-height:1.6}
.plan-editor :is(.over,[role=alert]){color:var(--class-orange-text,#ffb575)}
.rubric-intro section{padding:14px;border:1px solid var(--line);border-radius:12px;background:var(--class-surface-raised)}
@media(max-height:820px) and (min-width:851px){.math-lobby{padding:8px 12px;gap:9px}.setup{gap:8px;padding-block:12px}.setup .strip,.setup .video-link{padding:.53em .78em}.setup :is(input,textarea,select){padding:.54em .76em}.setup h2{font-size:1.33em}}
@media(max-height:750px) and (min-width:851px){.setup{gap:6px;padding-block:9px}.setup label{gap:3px}.setup .actions{grid-template-columns:1fr 1fr}.setup .strip{padding:.6em .12em}.setup .strip small{display:none}}
@media(max-width:1050px){.seats{inset:auto 2% 8% 4%}.seats span{min-width:min(100%,8.2em);padding:.46em}.math-lobby{font-size:14px}}
@media(max-width:850px){
 .math-lobby{padding:9px;gap:10px;display:block}
 .lobby-header{grid-template-columns:1fr auto;gap:8px;margin-bottom:9px}
 .lobby-header nav{grid-row:2;grid-column:1/-1}
 .lobby-header nav button{flex:1;padding:.6em .3em;font-size:.96em}
 .lobby-header .minor{padding:.52em .56em;font-size:.94em}
 .lobby-body{display:flex;flex-direction:column;gap:10px}
 .math-scene{aspect-ratio:1.48;min-height:0;width:100%;max-height:460px}
 .seats{bottom:4%}.seats span small{display:none}.seats span{border-radius:20px;font-size:clamp(10px,2.7vw,14px)}
 .role-bubble{font-size:12px;line-height:1.38}
 .setup{gap:12px}.setup .actions{grid-template-columns:1fr 1fr}.setup .strip{padding:.72em .2em}.setup .strip small{display:none}
 .setup h2{font-size:1.27em}
}
@media(max-width:395px){
 .math-lobby .lobby-header .minor{padding:.58em .48em;gap:.24em;font-size:12px}
 .lobby-links{gap:4px}
}
@media(max-width:355px){
 .lobby-header .minor svg,.lobby-header nav svg{display:none}
 .lobby-header nav button{font-size:12px}
}
.chalk-dust{display:none}
html[data-link-motion] .math-lobby{
  --track-color:#33203b;--pill:linear-gradient(112deg,#ffe5e1 0%,#ebc8fb 38%,#ca9aea);
  --accent:#ffda9f;
  background:radial-gradient(ellipse at 80% 86%,#875a765c,transparent 58%),radial-gradient(ellipse at 24% 5%,#5e4566,transparent 65%),#201728;
}
html[data-link-motion] .lobby-header nav{
  display:grid;grid-template-columns:repeat(2,1fr);position:relative;isolation:isolate;
  box-shadow:inset 0 2px 6px #1d102680,0 1px #ffdfef14;
}
html[data-link-motion] .lobby-header nav::before{
  content:"";position:absolute;z-index:-1;inset:4px auto 4px 4px;width:calc(50% - 5.5px);border-radius:32px;
  background:var(--pill);box-shadow:inset 0 1px 2px #fffc,0 2px 16px #cc8cff55;pointer-events:none;
}
html[data-link-motion] .post .lobby-header nav::before{transform:translateX(calc(100% + 3px))}
html[data-link-motion] .lobby-header nav button{white-space:nowrap}
html[data-link-motion] .lobby-header nav [aria-pressed=true]{background:transparent;color:var(--track-color);box-shadow:none}
html[data-link-motion] .math-scene{box-shadow:0 10px 28px #1d0a2348,0 0 0 1px #ffdfbc44}
html[data-link-motion] .math-scene::before{
  content:"";position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(ellipse at 2% 24%,#ffe0a329,transparent 32%),linear-gradient(36deg,transparent 34%,#ffefbd15 36%,transparent 55%);
  box-shadow:inset 0 0 25px #33173b4a;
}
html[data-link-motion] .math-lobby .setup{
  background:radial-gradient(at 0 0,#f4b3e028,transparent 56%),linear-gradient(152deg,#493552a8,#291f36cd);
  box-shadow:inset 0 1px 1px #ffe6c33b,0 12px 26px #23152b36;
}
html[data-link-motion] .setup h2{display:flex;align-items:center;gap:.85em;justify-content:center}
html[data-link-motion] .setup h2::before,html[data-link-motion] .setup h2::after{
  content:"";height:1px;flex:0 1 24%;background:linear-gradient(to right,transparent,#ffcf9985);
}
html[data-link-motion] .setup h2::after{scale:-1 1}
html[data-link-motion] .setup :is(input,textarea,select):focus,
html[data-link-motion] .plan-editor textarea:focus-visible{box-shadow:0 0 0 3px #f3c69625;outline:none;border-color:var(--accent,#e9b96b)}
html[data-link-motion] .setup .plan-ready{border-color:#ebc69580;background-color:#ffdb9712}
html[data-link-motion] .setup .start{position:relative;overflow:hidden;background-image:linear-gradient(112deg,#ffdfac,#ffbf7e 64%,#ffb586)}
html[data-link-motion] .plan-editor .plan-picker{border:1px dashed color-mix(in srgb,currentColor 38%,transparent);padding:.9em;border-radius:14px}
html[data-link-motion] .math-lobby .setup :disabled{cursor:default}
html[data-link-motion] .math-lobby .minor:active,html[data-link-motion] .setup button:enabled:active{background-color:#edae661e}
@media(min-width:851px){
  html[data-link-motion] .setup .launch{min-height:calc(clamp(44px,6vh,62px) + 3.72em);align-content:center}
}
@media(min-width:851px) and (max-height:820px){
  html[data-link-motion] .setup .launch{min-height:calc(44px + 3.35em)}
}
html[data-link-motion][data-ui-theme="academy"] .math-lobby{
  --edge:#597aaa54;--accent:#28539f;--track-color:#f9fbff;
  --pill:linear-gradient(112deg,#4874ce,#325bc4);color:#193966;color-scheme:light;
  background:radial-gradient(ellipse at 23% 4%,#fff4de,transparent 55%),linear-gradient(128deg,#edf5ff,#d7e3fd);
}
html[data-link-motion][data-ui-theme="academy"] .lobby-header :is(nav,.minor){background:#ffffffa8;box-shadow:0 3px 12px #2544870c}
html[data-link-motion][data-ui-theme="academy"] .math-lobby .setup{
  background:linear-gradient(160deg,#fffffff0,#f7faffc9);box-shadow:inset 0 1px 1px white,0 12px 24px #2c538815;
}
html[data-link-motion][data-ui-theme="academy"] .math-lobby .setup :is(label,h2,small,.video-link){color:#25436c}
html[data-link-motion][data-ui-theme="academy"] .setup :is(input,select,option,textarea){background:#fff;color:#193665}
html[data-link-motion][data-ui-theme="academy"] .setup .hint{color:#435978}
html[data-link-motion][data-ui-theme="academy"] .setup :is(.strip,.video-link){background-color:#e0ebff80}
html[data-link-motion][data-ui-theme="academy"] .setup :is(.strip,.video-link):hover{background-color:#c7dbff96;border-color:#4569bf88}
html[data-link-motion][data-ui-theme="academy"] .setup .start{background:var(--pill);color:white;box-shadow:0 4px 14px #3359ba3b}
html[data-link-motion][data-ui-theme="academy"] .math-scene{color:#fff7f0;--accent:#ffda9f}
@media (prefers-reduced-motion:no-preference){
  html[data-link-motion="full"] .lobby-header nav::before{transition:transform .4s cubic-bezier(.23,1.16,.39,1)}
  html[data-link-motion="full"] .lobby-header nav button{transition:color .24s,background-color .22s}
  html[data-link-motion="full"] .lobby-header button[aria-pressed=true] svg{animation:lesson-stamp .4s ease-out}
  html[data-link-motion="full"] .class-paint .chalk h2{animation:lesson-reveal .32s ease-out}
  html[data-link-motion="full"] .class-paint .chalk h2::after{transform-origin:left;animation:lesson-underline .58s ease-out}
  html[data-link-motion="full"] .chalk-branch path{stroke-dasharray:1;animation:chalk-ink 1.25s .24s var(--link-settle) backwards}
  html[data-link-motion="full"] .math-lobby .role-bubble{animation:lesson-stamp .25s ease-out}
  html[data-link-motion="full"] .math-lobby .seats button{animation:lesson-reveal .36s ease-out backwards}
  html[data-link-motion="full"] .seats button:nth-child(2){animation-delay:55ms}
  html[data-link-motion="full"] .seats button:nth-child(3){animation-delay:110ms}
  html[data-link-motion="full"] .chalk-dust{display:block;position:absolute;inset:0;pointer-events:none}
  html[data-link-motion="full"] .chalk-dust i{
    position:absolute;left:calc(var(--n) * 7.65%);top:52%;height:3px;width:3px;border-radius:50%;
    background:#fff9d0;box-shadow:0 0 7px 2px #ffcc619c;
    animation:lesson-dust 8s ease-in-out infinite;animation-delay:calc(var(--n) * -3.3s);
  }
  html[data-link-motion="full"] .chalk-dust i:nth-child(even){top:78%;animation-duration:11s;width:2px;height:2px}
  html[data-link-motion="full"] .chalk-dust i:nth-child(3n){top:39%;animation-duration:6s}
  html[data-link-motion="full"] .math-lobby .setup{animation:lesson-reveal .42s ease-out both}
  html[data-link-motion="full"] .math-lobby .setup :is(input,textarea,select){transition:box-shadow .24s,border-color .24s}
  html[data-link-motion="full"] .setup .strip svg,html[data-link-motion="full"] .lobby-header .minor svg{transition:transform .26s}
  html[data-link-motion="full"] .setup .strip:is(:hover,:focus-visible) svg:last-child{transform:translateX(3px)}
  html[data-link-motion="full"] .lobby-header .minor:is(:hover,:focus-visible) svg{transform:translateY(-1px) rotate(-10deg)}
  html[data-link-motion="full"] .setup .start:enabled::after{
    content:"";position:absolute;inset:0;pointer-events:none;
    background:linear-gradient(115deg,transparent 32%,#ffffff61,transparent 63%);transform:translateX(-100%);
  }
  html[data-link-motion="full"] .setup .start:enabled:is(:hover,:focus-visible)::after{transform:translateX(100%);transition:transform .7s ease-in-out}
  html[data-link-motion="full"] .plan-editor .plan-picker[aria-busy=true] svg{animation:lesson-spin 1.3s linear infinite}
  html[data-link-motion="full"] .setup .plan-ready svg:first-child{animation:lesson-stamp .42s ease-out}
}
@keyframes lesson-underline{from{scale:0 1}to{scale:1}}
@keyframes lesson-spin{to{rotate:1turn}}
@keyframes chalk-ink{from{stroke-dashoffset:1}}
@keyframes lesson-dust{0%{transform:translate(0,8cqh);opacity:0}28%{opacity:.95}66%{opacity:.58}100%{transform:translate(6cqw,-26cqh);opacity:0}}
@keyframes lesson-stamp{0%{opacity:.3;scale:.86}70%{scale:1.04}100%{opacity:1;scale:1}}
@keyframes lesson-reveal{from{opacity:.24;translate:0 12px}to{opacity:1;translate:0}}
html[data-link-motion="quiet"] .math-lobby *{transition:none!important}
@media(prefers-reduced-motion:reduce){.math-lobby *{transition:none!important}}
</style>
