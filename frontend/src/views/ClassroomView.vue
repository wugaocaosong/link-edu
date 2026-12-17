<script setup>
import SceneLink from '../components/SceneLink.vue'
import HallLight from '../components/HallLight.vue'
import PaperTitle from '../components/PaperTitle.vue'
import { fetchCourses } from '../services/dashboard'
import { parseCourseId } from '../utils/navigation.js'
import { computed, inject, onMounted, onUnmounted, ref, watch, watchEffect, nextTick } from "vue";
import { useRoute, useRouter, onBeforeRouteLeave } from "vue-router";
import { api } from "../services/api";
import { classroomLoadError, connectionSummary, budgetNotice, classroomStartBlockers } from "../services/classroomStatus.js";
import { useClassroom } from "../services/useClassroom";
import PixelStudentStage from "../components/PixelStudentStage.vue";
import ClassroomPreparation from "../components/ClassroomPreparation.vue";
import ClassroomCamera from "../components/ClassroomCamera.vue";
import ClassroomCountdown from "../components/ClassroomCountdown.vue";
import ClassroomDialog from "../components/ClassroomDialog.vue";
import { classroomDestination, formatReportDate } from "../services/classroomReview.js";
import ClassroomSettings from "../components/ClassroomSettings.vue";
import ClassroomTimeline from "../components/ClassroomTimeline.vue";
import ClassroomIconButton from "../components/ClassroomIconButton.vue";
import { classroomHelpKey } from '../utils/classroomHelpContext.js';
import { useAuthStore } from '../stores/auth';
import { useClassroomRecording } from '../services/useClassroomRecording.js';
import MathLessonLobby from '../components/MathLessonLobby.vue'
import ExaminerStage from '../components/ExaminerStage.vue'
import { PRE, POST, trackPayload, trackLabel, startDraft, lessonSeconds } from '../services/assessmentTracks.js'
import { History, PlayerPlay, PlayerStop, PlayerPause, Video, VideoOff, Microphone, Wifi, Messages, HandStop, Refresh, ShieldCheck } from '@vicons/tabler';
import "../classroom.css";

const route=useRoute(), router=useRouter(), live=useClassroom();
const canChooseTrack = computed(() => !route.query.session && !route.query.practice && !route.query.study && !route.query.tour && !route.query.courseId)
const inLobby = ref(canChooseTrack.value && [PRE,POST].includes(route.query.assessment))
const draft = ref(startDraft(route.query.assessment===POST ? POST : PRE, route.query.mode))
const loadingDraft = ref(inLobby.value && route.query.repeat !== undefined)
const draftError = ref('')
async function loadPreviousLesson() {
  const {repeat,assessment}=route.query
  try {
    if (typeof repeat !== 'string' || !/^[1-9]\d*$/.test(repeat) || !Number.isSafeInteger(Number(repeat))) throw new Error()
    const {data}=await api.get('/classroom/sessions/'+repeat,{timeout:12000,skipBusy:true})
    if (data.state !== 'ended' || data.assessment_track !== assessment || !data.topic || !data.lesson_goal) throw new Error()
    draft.value={...startDraft(assessment,data.mode), topic:data.topic, grade:data.grade,
      lesson_goal:data.lesson_goal, lesson_plan:data.lesson_plan || ''}
  } catch {
    draftError.value='未能读取原课堂，请重新核对课题、目标和教案。'
  } finally { loadingDraft.value=false }
}
const applied = ref(null)
const showTablet = ref(!inLobby.value && !route.query.session && !route.query.practice && !route.query.study && !route.query.tour)
const studyId = computed(() => Number(route.query.study) || room.value?.study_attempt)
const studyArm = ref('')
const concealCamera = computed(() => ['transcript','A','B'].includes(studyArm.value || room.value?.study_arm))
const classroomSurface = ref(null)
async function enterClassroom() {
  showTablet.value = false
  await nextTick()
  classroomSurface.value?.focus({ preventScroll: true })
}
const selectedCourse = ref(null), courseContextError = ref(''), courseContextLoading = ref(false);
const lessonTopic=ref('分数的初步认识'), lessonSubject=ref('小学数学');
let courseRequest = 0;
watch(() => route.query.courseId, async value => {
  const request = ++courseRequest;
  selectedCourse.value = null; courseContextError.value = ''; courseContextLoading.value = false;
  if (value === undefined) return;
  const id = Array.isArray(value) ? null : parseCourseId(value);
  if (!id) { courseContextError.value = '课程参数无效，请重新选课。'; return; }
  courseContextLoading.value = true;
  try {
    const courses = await fetchCourses();
    if (request !== courseRequest) return;
    selectedCourse.value = courses.find(course => Number(course.id) === id) || null;
    if (!selectedCourse.value) courseContextError.value = '课程不存在，请重新选课。';
    else { lessonTopic.value=selectedCourse.value.title.replace(/（AI互动课堂）$/u,''); lessonSubject.value=['小学数学'].includes(selectedCourse.value.category)?selectedCourse.value.category:['信息科技','信息技术'].includes(selectedCourse.value.category)?'信息科技':'其他'; }
  } catch { if (request === courseRequest) courseContextError.value = '课程读取失败，请重新选课。'; }
  finally { if (request === courseRequest) courseContextLoading.value = false; }
}, { immediate: true });
const {room, capabilities, events, messages, error, state, partial, students, activeStudent, raised, manualInteraction, mouth,
  pose, reply, playbackStudent, landmarks, motionStatus, handStatus, faceStatus, cameraEnabled,
  retryMotion, camera, elapsed, cloudVision, busy, send, refreshCapabilities, begin, reconnect,
  finish, load, regenerate, setVision, volume, setVolume, cameraResolution, cameraAdjusting,
  cameraNote, setCameraResolution, previewCamera, pauseCapture, setResearchRecording, capabilitiesLoading, capabilitiesError} = live;
const mode=ref(route.query.mode === 'fragment' ? 'fragment' : 'full'), consent=ref(false), cameraConsent=ref(false), history=ref([]), probing=ref("");
const practicePlan=ref(null);
const practiceLoading=ref(false);
const practiceId=computed(()=>{
  const value=route.query.practice;
  if(typeof value!=='string' || !/^[1-9]\d*$/.test(value))return null;
  const id=Number(value);
  return Number.isSafeInteger(id) ? id : null;
});
const practiceIssue=computed(()=>{
  if(room.value || route.query.practice===undefined)return null;
  if(!practiceId.value)return '复练任务编号无效，请从评课报告重新选择。';
  if(practiceLoading.value)return '正在读取复练任务…';
  if(!practicePlan.value || practicePlan.value.status!=='suggested')return '复练任务不可用或来源报告已更新，请从评课报告重新选择。';
  return null;
});
const showHistory=ref(false), timelineOpen=ref(false), timelineRef=ref(null), cameraRef=ref(null);
const studentRef=ref(null), preparationOpen=ref(false), helpTarget=ref(null);
const track = computed(() => room.value ? room.value.assessment_track : canChooseTrack.value && applied.value?.assessment_track)
const judgesOnly = computed(() => track.value === PRE)
const lessonDetails = computed(() => track.value ? room.value || applied.value : null)
function chooseTrack() {
  if(!canChooseTrack.value || room.value || busy.value || cameraEnabled.value) return
  preparationOpen.value=false
  showTablet.value=false
  inLobby.value=true
  nextTick(() => lobbyView.value?.$el?.focus?.({ preventScroll:true }))
}
const lobbyView=ref(null)
const hallTrigger=ref(null)
function backToHall() {
  inLobby.value=false
  showTablet.value=true
  applied.value=null
  lessonSubject.value='小学数学'
  lessonTopic.value='分数的初步认识'
  mode.value=route.query.mode==='fragment'?'fragment':'full'
  nextTick(() => { if (showTablet.value) hallTrigger.value?.focus({preventScroll:true}) })
}
function enterOrdinary() {
  if (!canChooseTrack.value || room.value || busy.value || cameraEnabled.value) return
  backToHall()
  consent.value=cameraConsent.value=false
  return enterClassroom()
}
async function prepareTrack() {
  const current = draft.value
  if (!canChooseTrack.value || room.value) return
  applied.value={...current}
  lessonSubject.value='初中数学'
  lessonTopic.value=current.topic.trim()
  mode.value=current.mode
  consent.value=cameraConsent.value=false
  inLobby.value=false
  await nextTick()
  preparationOpen.value=true
}
watch(canChooseTrack, allowed=>{
  if(!allowed) {
    inLobby.value=false
    if(!room.value && applied.value) {
      applied.value=null
      lessonTopic.value='分数的初步认识'
      lessonSubject.value='小学数学'
      mode.value=route.query.mode==='fragment'?'fragment':'full'
    }
  }
})
watch(()=>route.query.tour,mode=>{if(mode==='prepare'||mode==='stage'){showTablet.value=false;preparationOpen.value=mode==='prepare'}else if(!mode)preparationOpen.value=false},{immediate:true})
const helpContext=inject(classroomHelpKey, null), helpOwner=Symbol('classroom');
const auth=useAuthStore();
const recording=useClassroomRecording({state,room,getUserId:()=>auth.user?.id,
  snapshot:()=>({...cameraRef.value?.recordingSnapshot(),assessment_track:track.value,studentFrame:studentRef.value?.recordingSnapshot(),reply:reply.value,raised:raised.value,
    playbackStudent:playbackStudent.value,studentStates:room.value?.students,reducedMotion:window.matchMedia('(prefers-reduced-motion: reduce)').matches}),
  wallMs:()=>live.wallElapsed.value*1000,audioStream:()=>live.audioForRecording.value?.()});
const {enabled:recordEnabled,phase:recordPhase,previewOpen:recordPreview,url:recordUrl,result:recordResult,
  saved:recordSaved,saving:recordSaving,error:recordError}=recording;
const previewVideo=ref(null);
watch(recordPreview,open=>{if(!open)previewVideo.value?.pause();});
async function pauseLesson(){recording.pause();await pauseCapture();}
async function finishLesson(){if(elapsed.value>=10){recording.stop();await finish();}}
const defaultStudents=[{id:"ming",name:"小明"},{id:"yu",name:"小雨"},{id:"lin",name:"小林"}];
const statusGroups=computed(()=>[
  {key:"dialogue",title:judgesOnly.value?"评课":"对话",keys:["dialogue"]},
  {key:"speech",title:"语音",keys:judgesOnly.value?["asr"]:["asr","tts"]},
].map(group=>({...group,...(capabilitiesLoading.value ? {tone:"pending",label:"读取中…"} :
  capabilitiesError.value ? {tone:"failed",label:"状态读取失败"} : connectionSummary(capabilities.value?.services,group.keys))})));
const quotaNotice=computed(()=>budgetNotice(capabilities.value?.budget));
const connectionIssue=computed(()=>statusGroups.value.some(g=>["failed","warning"].includes(g.tone)));
const asrProvider=computed(()=>capabilities.value?.services?.asr?.provider);
const llmProvider=computed(()=>capabilities.value?.services?.dialogue?.provider);
watch([asrProvider,llmProvider],()=>{consent.value=false;});
const active=computed(()=>["connecting","listening","speaking","finishing"].includes(state.value));
watch(cameraConsent,allowed=>{if(!allowed && cameraEnabled.value && !active.value) pauseCapture();});
const startBlockers=computed(()=>[...classroomStartBlockers({capabilities:capabilities.value,
  judgesOnly:judgesOnly.value,
  capabilitiesLoading:capabilitiesLoading.value,capabilitiesError:capabilitiesError.value,
  consent:consent.value,cameraConsent:cameraConsent.value,busy:busy.value,state:state.value}),
  ...(practiceIssue.value ? [{code:'practice_plan',message:practiceIssue.value}] : []),
  ...(!room.value && !lessonTopic.value.trim() ? [{code:'lesson_topic',message:'请填写课程名称或本节课题。'}] : []),
  ...(courseContextError.value || courseContextLoading.value ? [{code:'course_context',message:courseContextError.value || '正在读取课程…'}] : [])]);
const startHint=computed(()=>startBlockers.value.length ? startBlockers.value.map(r=>r.message).join('\n') :
  '已就绪，点击开始授课');
const consentOnly=computed(()=>startBlockers.value.length>0 && startBlockers.value.every(r=>['audio_consent','camera_consent'].includes(r.code)));
const conciseHint=computed(()=>consentOnly.value ? '开始前，请勾选'+[!consent.value && '语音与评课',!cameraConsent.value && '摄像头'].filter(Boolean).join('、')+'授权' : startBlockers.value.find(r=>!['audio_consent','camera_consent'].includes(r.code))?.message || startHint.value);
const needsSettings=computed(()=>startBlockers.value.some(r=>r.action==='settings'));
const total=computed(()=>lessonSeconds(room.value,mode.value,track.value));
const remaining=computed(()=>Math.max(0,total.value-elapsed.value));
const progress=computed(()=>Math.min(100, elapsed.value/total.value*100));
const clockLabel=seconds=>`${Math.floor(seconds/60).toString().padStart(2,'0')}:${Math.floor(seconds%60).toString().padStart(2,'0')}`;
const timeLabel=computed(()=>`${clockLabel(elapsed.value)} / ${clockLabel(total.value)}`);
const finishWait=computed(()=>Math.max(0,Math.ceil(10-elapsed.value)));
const stateLabel=computed(()=>({
  idle:"准备中",connecting:"连接中",listening:"授课中",
  speaking:"学生发言中",paused:"课堂已暂停",disconnected:"连接已断开",finishing:"结束处理中",ended:"课堂已结束"
})[state.value]);
const latestTeacher=computed(()=>events.value.filter(e=>e.type==="transcript").at(-1)?.data.text);
function openSettings(){cameraRef.value?.openSettings();}
async function preparationSettings(){preparationOpen.value=false;await nextTick();openSettings();}
watch(concealCamera, value => { setResearchRecording(value); if (value) cameraConsent.value = true; }, {immediate:true});
async function loadStudyArm(){
  if(!studyId.value) return;
  try { studyArm.value = (await api.get('/study', {timeout:10000, skipBusy:true})).data.arm || ''; }
  catch { studyArm.value = room.value?.study_arm || ''; }
}
async function requestPreview(){
  if(concealCamera.value) return;
  if(!cameraConsent.value){preparationOpen.value=true;return;}
  preparationOpen.value=false;
  if(!cameraEnabled.value)await previewCamera(cameraConsent.value);
}
async function launchLesson(){
  if(startBlockers.value.length){preparationOpen.value=true;return;}
  preparationOpen.value=false;
  if(room.value)await resume();else await start();
}
watchEffect(()=>{
  if(helpContext)helpContext.value={owner:helpOwner,state:state.value,active:active.value,hint:conciseHint.value,target:helpTarget.value,
    actions:{prepare:()=>{preparationOpen.value=true;},settings:openSettings,captions:openSettings,timeline:()=>{timelineOpen.value=true;}}};
});
onUnmounted(()=>{if(helpContext?.value?.owner===helpOwner)helpContext.value=null;});
async function refreshHistory(){
  try {history.value=(await api.get("/classroom/sessions",{timeout:10000,skipBusy:true})).data.items;}
  catch(e){error.value=classroomLoadError(e,"历史课堂暂时无法读取");}
}
async function probe(service){
  probing.value=service;
  try {await api.post("/classroom/probe",{service});await refreshCapabilities();}
  catch {error.value="连接检查失败，请稍后重试";}
  finally {probing.value="";}
}
async function start(){
  if(startBlockers.value.length) return;
  if(practiceId.value && (!practicePlan.value || practicePlan.value.status!=='suggested')){
    error.value='复练任务不可用或来源报告已更新，请从评课报告重新选择。';return;
  }
  window.dispatchEvent(new Event("link:classroom-capture"));
  if(studyId.value){ if(!studyArm.value) await loadStudyArm(); recordEnabled.value=true; }
  await begin(studyId.value ? 'full' : mode.value,consent.value,cameraConsent.value,practiceId.value,studyId.value,lessonTopic.value,lessonSubject.value,
    trackPayload(canChooseTrack.value ? applied.value : null));
  if(room.value) router.replace({query:{session:room.value.session_id,
    ...(room.value.study_attempt ? {study:room.value.study_attempt} : {})}});
}
async function resume(){
  if(startBlockers.value.length) return;
  window.dispatchEvent(new Event("link:classroom-capture"));
  if(studyId.value){ if(!studyArm.value) await loadStudyArm(); recordEnabled.value=true; }
  await reconnect(consent.value,cameraConsent.value);
}
function selectStudent(id){
  if(judgesOnly.value) return;
  if(!['listening','speaking'].includes(state.value)){error.value="开始授课后可邀请学生互动。";return;}
  if(raised.value===id) send("select_student",{student_id:id});
  else send("student_interact",{student_id:id});
}
async function openSession(sid){
  if(busy.value || active.value) return;
  if(cameraEnabled.value) pauseCapture();
  try {await load(sid);if(room.value.state==="active") state.value="disconnected";showHistory.value=false;inLobby.value=false;showTablet.value=false;}
  catch {error.value="课堂不存在或没有访问权限";}
}
async function loadPracticePlan(){
  practicePlan.value=null;
  if(!practiceId.value)return;
  practiceLoading.value=true;
  try{practicePlan.value=(await api.get(`/classroom/practice-plans/${practiceId.value}`,{timeout:10000,skipBusy:true})).data;}
  catch{error.value='无法读取这项复练任务，请从评课报告重新选择。';}
  finally{practiceLoading.value=false;}
}
async function jumpEvidence(id){
  timelineOpen.value=true;
  await nextTick();
  await nextTick();
  await timelineRef.value?.reveal(id);
}
watch(()=>route.query.session,sid=>{
  if(sid && Number(sid)!==room.value?.session_id && !active.value) openSession(sid);
});
watch(()=>route.query.practice,()=>loadPracticePlan());
watch(state,s=>{if(s==="ended"){refreshHistory();refreshCapabilities();}});
onMounted(async()=>{
  if(loadingDraft.value) loadPreviousLesson()
  await refreshCapabilities();await refreshHistory();await loadPracticePlan();await loadStudyArm();
  if(route.query.session) await openSession(route.query.session);
});
onBeforeRouteLeave(()=>{
  if(recording.hasUnsaved() && !window.confirm('录像尚未保存，离开会丢失。确定离开吗？'))return false;
  if(active.value && !window.confirm('离开会暂停课堂并停止采集，确定离开吗？'))return false;
  if(active.value)pauseCapture();
  return true;
});
</script>

<template>
  <Transition name="tablet-focus">
    <section v-if="showTablet" class="hall-entry" aria-label="演绎厅">
      <SceneLink class="hall-back" direction="up" to="/courses" aria-label="返回办公桌"><img src="/assets/desk/wood-arrow.webp" alt="" /></SceneLink>
      <div class="hall-scene">
        <HallLight />
        <button ref="hallTrigger" type="button" @click="canChooseTrack ? chooseTrack() : enterClassroom()" aria-label="Class Begin！">
          <span aria-hidden="true" v-for="(letter,i) in 'Class Begin!'" :key="i" :style="{'--letter':i}">{{ letter }}</span>
        </button>
      </div>
    </section>
  </Transition>
  <p v-if="loadingDraft" role="status">正在读取原课堂的教学设计…</p>
  <MathLessonLobby v-else-if="inLobby" ref="lobbyView" v-model="draft" :warning-message="draftError" @prepare="prepareTrack" @ordinary="enterOrdinary" @back="backToHall" @history="showHistory=true;refreshHistory()" />
  <div v-show="!showTablet && !inLobby" ref="classroomSurface" tabindex="-1" class="classroom-page camera-first screen-first">
    <PaperTitle text="模拟授课" legacy-text="模拟课堂" />
    <p v-if="courseContextError" class="class-alert" role="alert">{{ courseContextError }} <router-link to="/courses">返回选课</router-link></p>
    <div v-if="selectedCourse" class="classroom-course-context"><span>训练技能 · {{ selectedCourse.title }}</span><router-link :to="{path:'/courses', query:{courseId:String(selectedCourse.id)}}">更换课程 ↗</router-link></div>
    <p v-if="error" class="class-alert" role="alert">{{ error }}<button aria-label="关闭提示" @click="error=''">×</button></p>
    <div v-if="quotaNotice || connectionIssue" class="class-notice" role="status"><span>{{ quotaNotice || '部分服务待处理，请检查连接设置。' }}</span><button class="text-action" @click="openSettings">查看设置</button></div>
    <p v-if="recordError" role="alert" class="class-alert">{{ recordError }}</p>
    <section class="class-panel camera-stage" aria-label="授课主画面" data-tour="stage">
      <ClassroomCamera ref="cameraRef" :judges-only="judgesOnly" :enabled="cameraEnabled" :disabled="state==='ended'" :landmarks="landmarks"
        :camera-consent="cameraConsent" :camera-busy="busy" :preview-allowed="!active"
        :motion="pose" :face-status="faceStatus" :motion-status="motionStatus" :hand-status="handStatus"
        :teacher-text="partial || latestTeacher" :reply="reply" :messages="messages" :volume="volume" :resolution="cameraResolution" :conceal="concealCamera"
        :resolution-busy="cameraAdjusting || busy" :camera-note="cameraNote" :progress="progress" :time-label="timeLabel"
        @volume="setVolume" @resolution="setCameraResolution" @video="camera=$event" @retry="retryMotion" @toggle="requestPreview" @prepare="preparationOpen=true" @fullscreen-target="helpTarget=$event">
        <template #heading><span class="connection-label" :class="state"><i aria-hidden="true" />{{ trackLabel(lessonDetails) }} {{ stateLabel }}</span><p class="scene-topic">{{ room?.topic || (studyId?'认识几分之一':lessonTopic) }}</p></template>
        <template #timer><ClassroomCountdown :seconds="remaining" /></template>
        <template #students="{ presentation }">
          <ExaminerStage v-if="judgesOnly" :presentation="presentation" />
          <PixelStudentStage v-else ref="studentRef" :presentation="presentation" :students="students.length ? students : defaultStudents"
            :raised="raised" :playback-student="playbackStudent" :reply="reply" :level="mouth"
            :student-states="room?.students" :capturing="recordPhase==='recording'" @select="selectStudent" />
        </template>
        <template #transport>
          <div class="class-controls">
            <button v-if="!room" class="class-btn player-start" :disabled="busy" :title="startHint" aria-describedby="class-start-hint" @click="launchLesson"><PlayerPlay aria-hidden="true" />{{ busy ? '准备中…' : startBlockers.length ? '准备开课' : '开始授课' }}</button>
            <template v-else-if="state!=='ended'">
              <button v-if="['paused','disconnected'].includes(state)" class="class-btn player-start" :disabled="busy" :title="startHint" aria-describedby="class-start-hint" @click="launchLesson"><PlayerPlay aria-hidden="true" />继续授课</button>
              <button class="class-btn player-start" aria-label="结束并评课" :disabled="busy || state==='finishing' || finishWait>0" :title="finishWait ? '还需授课 '+finishWait+' 秒才能评课' : '结束课堂，检查证据并评课'" @click="finishLesson"><PlayerStop aria-hidden="true" />{{ state==='finishing' ? '处理中…' : finishWait>0 ? '结束（'+finishWait+'s）' : '结束并评课' }}</button>
            </template>
            <router-link v-else-if="studyId" class="class-btn player-start" to="/study">填写独立自评</router-link>
            <button v-else class="class-btn player-start" @click="router.push('/classroom').then(()=>router.go(0))"><PlayerPlay aria-hidden="true" />下一节课</button>
          </div>
        </template>
        <template #actions>
          <button v-if="manualInteraction" class="class-btn interaction-wait" aria-live="polite" @click="send('cancel_student_interact')">{{ (students.length ? students : defaultStudents).find(s=>s.id===manualInteraction.student_id)?.name }}等待接话 · 取消</button>
          <ClassroomIconButton v-if="reply.phase==='failed' && !reply.replyId && !reply.manual" label="重试学生回答" :disabled="state!=='listening'" @click="send('retry_generation')"><Refresh /></ClassroomIconButton>
          <ClassroomIconButton v-if="!judgesOnly" label="打断学生" :disabled="!(activeStudent || ['thinking','generating','queued'].includes(reply.phase))" @click="send('cancel')"><HandStop /></ClassroomIconButton>
          <ClassroomIconButton :label="active ? '暂停课堂' : '关闭摄像头预览'" :disabled="!cameraEnabled || busy || state==='finishing'" @click="pauseLesson"><PlayerPause v-if="active" /><VideoOff v-else /></ClassroomIconButton>
        </template>
        <template #utilities>
          <ClassroomIconButton label="课前准备" data-tour="prepare" aria-haspopup="dialog" :aria-expanded="preparationOpen" @click="preparationOpen=true"><ShieldCheck /></ClassroomIconButton>
          <ClassroomIconButton label="课堂记录" aria-haspopup="dialog" :aria-expanded="timelineOpen" @click="timelineOpen=true"><Messages /></ClassroomIconButton>
        </template>
        <template #settings>
          <div v-if="!studyId" class="vision-option">
            <label><input type="checkbox" v-model="cloudVision" :disabled="state==='ended' || busy" @change="setVision" />边录边分析可见行为（云端画面）</label>
            <p class="subtle-note">默认关闭。开启后每{{track===POST?'60':'15'}}秒最多上传 1 张截图，每课最多 40 张并消耗视觉额度。截图仅用于核对采样瞬间的书写与指向等线索，不推断情绪。{{studyId?'实验录像仅保存在本机。':'课堂录像会另行保存到服务器。'}}</p>
          </div>
          <ClassroomSettings :capabilities="capabilities" :probing="probing" :active="active" @probe="probe" @refresh="refreshCapabilities" />
        </template>
        <template #windows>
          <ClassroomPreparation v-model="preparationOpen" :tour-mode="!!route.query.tour" :study="!!studyId" :conceal-camera="concealCamera" v-model:consent="consent" v-model:camera-consent="cameraConsent"
            :assessment="lessonDetails" :can-choose-track="canChooseTrack && !room && !busy && !cameraEnabled" @choose-track="chooseTrack()"
            v-model:record-enabled="recordEnabled" v-model:mode="mode" v-model:topic="lessonTopic" v-model:subject="lessonSubject" :capabilities="capabilities" :practice-plan="practicePlan"
            :room="room" :state="state" :busy="busy" :active="active" :camera-enabled="cameraEnabled" :pose="pose"
            :blockers="startBlockers" :hint="conciseHint" :loading="capabilitiesLoading" :needs-settings="needsSettings"
            @start="launchLesson" @preview="requestPreview" @refresh="refreshCapabilities" @settings="preparationSettings" />
          <ClassroomDialog v-model="timelineOpen" title="课堂记录"><ClassroomTimeline ref="timelineRef" :events="events" /></ClassroomDialog>
        </template>
      </ClassroomCamera>
    </section>
    <ClassroomDialog v-model="recordPreview" title="课后录像预览">
      <video v-if="recordUrl" ref="previewVideo" :src="recordUrl" controls playsinline style="width:100%;max-height:45vh" aria-label="课堂录像预览" />
      <p>{{recordSaved ? (studyId ? '已保存在当前浏览器' : '已保存到服务器') : '本次录像'}} · {{ ((recordResult?.blob.size||0)/1024/1024).toFixed(1) }} MiB</p>
      <div class="class-controls"><button class="class-btn" :disabled="recordSaving || recordSaved" @click="recording.save">{{recordSaving?'正在保存…':recordSaved?(studyId?'已保存到本机':'已保存到服务器'):'重试保存'}}</button><button class="class-btn secondary" @click="recording.download">下载视频</button><button class="text-action" @click="recording.discard">{{recordSaved?'关闭预览':'放弃'}}</button></div>
      <p v-if="recordError" role="alert">{{ recordError }}</p>
    </ClassroomDialog>
    <div class="classroom-services" aria-label="课堂连接状态">
      <button v-if="canChooseTrack && !room && !cameraEnabled && !busy" class="text-action" @click="chooseTrack()">{{track?'更改测评板块':'初中数学双板块'}}</button>
      <router-link v-if="!active" class="text-action" to="/study">实验场次</router-link>
      <span v-if="!room || ['paused','disconnected'].includes(state)" id="class-start-hint" class="classroom-ready-hint" role="status" aria-live="polite">{{ conciseHint }}</span>
      <button class="text-action classroom-history" :disabled="active || busy" aria-haspopup="dialog" :aria-expanded="showHistory" @click="showHistory=true;refreshHistory()"><History aria-hidden="true" />历史课堂</button>
      <span v-if="recordEnabled" role="status">录像 · {{ {idle:'开课后录制',recording:'录制中',paused:'已暂停',preview:'已录制',failed:'不可用'}[recordPhase] }} <button v-if="recordResult && !studyId" class="text-action" @click="recordPreview=true">预览录像</button><button v-if="studyId && recordResult && !recordSaved" class="text-action" @click="recording.save">保存录像</button></span>
      <ClassroomIconButton v-if="!concealCamera" align="start" :label="cameraEnabled ? '摄像头已开启（设置）' : '摄像头已关闭（设置）'" :active="cameraEnabled" @click="openSettings"><Video v-if="cameraEnabled" /><VideoOff v-else /></ClassroomIconButton>
      <ClassroomIconButton align="start" :label="['listening','speaking'].includes(state) ? '麦克风采集中（设置）' : '麦克风未采集（设置）'" :active="['listening','speaking'].includes(state)" @click="openSettings"><Microphone /></ClassroomIconButton>
      <ClassroomIconButton :label="'连接：'+stateLabel+'（设置）'" @click="openSettings"><Wifi /></ClassroomIconButton>
      <span v-for="group in statusGroups" :key="group.key" class="status-item" :class="group.tone"><i aria-hidden="true" />{{ group.title }} <b>{{ group.label }}</b></span>
      <span v-if="!reply.studentId && reply.phase==='thinking'" role="status">学生正在思考…</span>
    </div>
    <section v-if="room?.state==='ended' && !studyId" class="class-panel classroom-review-entry">
      <div><h2>课堂已保存</h2><p>{{ {running:'AI 正在评课，可前往报告页查看进度。',completed:'AI 评课已就绪，查看维度分析与课堂证据。',insufficient:'课堂数据不足，查看具体缺项与补充建议。',failed:'评课未完成，前往报告页查看原因并重试。'}[room.report_state] || '前往 AI 评课页面查看本节课堂。' }}</p></div>
      <router-link class="class-btn" :to="classroomDestination(room)">查看 AI 评课 ↗</router-link>
    </section>
    <ClassroomDialog v-model="showHistory" title="历史课堂">
      <div class="history-panel">
        <p v-if="!history.length" class="empty-state">暂无课堂记录</p>
        <router-link v-for="item in history" :key="item.session_id" :to="item.study_attempt ? '/study' : classroomDestination(item)" @click="!item.study_attempt && item.state==='active' && openSession(item.session_id)">
          <span>{{ item.topic }}<small>{{ trackLabel(item) }} {{ formatReportDate(item.created_at) }}</small></span>
          <b>{{ ['active','paused'].includes(item.state) ? "可继续" : {completed:"查看报告",failed:"待重试",running:"评课中",idle:"待评课",insufficient:"数据不足"}[item.report_state] }}</b>
        </router-link>
      </div>
    </ClassroomDialog>
  </div>
</template>

<style scoped>
.hall-back {position:absolute;z-index:2;top:4px;left:50%;translate:-50% 0;display:grid;place-items:center;width:clamp(46px,5vw,74px);aspect-ratio:1}
.hall-back img {width:100%;transform:rotate(90deg);filter:drop-shadow(0 3px 4px #301e1880)}
.hall-back:is(:hover,:focus-visible) img {scale:1.08}
@media(max-width:800px){.hall-back{top:68px}}
.hall-entry { position:relative; isolation:isolate; overflow:hidden; width:100%; height:100%; min-height:0; background:#352418; }
.hall-scene { position:absolute; inset:0; display:grid; place-items:center; background:url('/assets/desk/hall-tablet.webp') center/cover; }
.hall-scene button { border:1px solid #efd39f; border-radius:14px; background:#241c18db; color:#ffe6be; padding:.55em 1.1em; font:600 clamp(25px,3.5vw,58px)/1.2 Georgia,serif; cursor:pointer; box-shadow:0 4px 22px #0004; }
.hall-scene button { border:0;background:transparent;box-shadow:none;color:#ffebb5;font:1000 italic clamp(44px,7.5vw,116px)/1.1 'Arial Rounded MT Bold','Trebuchet MS',system-ui,sans-serif;letter-spacing:-.055em;text-shadow:0 .04em #844a35,0 .08em #472b27,0 .11em .1em #160e0c;transform:rotate(-4deg);white-space:pre; }
.hall-scene {container-type:size}
.hall-scene button {grid-area:1/1;position:relative; padding:.38em .4em; font-size:min(10.1cqw,15cqh,126px); border-radius:.52em}
.hall-scene button span {display:inline-block}
.hall-scene button span:nth-child(3n){transform:translateY(-.065em) rotate(5deg);color:#ffc47b}
.hall-scene button span:last-child{transform:rotate(11deg);color:#ffac7c}
.hall-scene button:hover span:nth-child(odd){transform:translateY(-.09em)}
.hall-scene button:focus-visible { outline:3px solid white; outline-offset:6px; }
@media(prefers-reduced-motion:no-preference){
  html[data-link-motion=full] .hall-scene button {transition:filter .3s,scale .3s var(--link-spring)}
  html[data-link-motion=full] .hall-scene button span {animation:letter-rise .56s calc(.035s * var(--letter)) var(--link-spring) backwards}
  html[data-link-motion=full] .hall-scene button:is(:hover,:focus-visible) {filter:drop-shadow(0 0 16px #ffac6038);scale:1.035}
  html[data-link-motion=full] .hall-scene button:is(:hover,:focus-visible) span {animation:letter-jump .46s calc(30ms * var(--letter)) ease-out}
  html[data-link-motion=full] .hall-scene button:active {scale:.96}
}
@keyframes letter-rise {from{opacity:0;translate:0 .34em;rotate:7deg;scale:.88}}
@keyframes letter-jump {45%{translate:0 -.1em;rotate:-4deg}}
.tablet-focus-leave-active { position:absolute; inset:0; z-index:5; pointer-events:none; transition:opacity .72s ease-in; }
.tablet-focus-leave-active .hall-scene { animation:none; transition:transform .72s cubic-bezier(.25,.6,.2,1); }
.tablet-focus-leave-to { opacity:0; }
.tablet-focus-leave-to .hall-scene { transform:scale(1.36); }
@media(prefers-reduced-motion:reduce){.hall-scene,.tablet-focus-leave-active,.tablet-focus-leave-active .hall-scene {animation:none;transition:none;}}
</style>
