<script setup>
import { computed, ref, onBeforeUnmount, onMounted, watch, nextTick } from 'vue';
import { ArrowUpRight, Focus2, ListDetails, ShieldCheck, Bulb, Photo, Refresh, Printer, MoodSmile, School, Book2 } from '@vicons/tabler';
import { api } from '../services/api';
import { buildReview, formatReportTime as time, formatReportDate, rubricStatusLabel } from '../services/classroomReview.js';
import { fetchRagChunk } from '../services/rag.js';
import { eventLabel, eventText } from '../services/classroomStatus.js';
import { getClassroomRecording } from '../services/classroomRecordingStore.js';
import { useAuthStore } from '../stores/auth';
import ClassroomDialog from './ClassroomDialog.vue';
import ClassroomReplay from './ClassroomReplay.vue';
const props=defineProps({room:Object,busy:Boolean});
const auth=useAuthStore();
const emit=defineEmits(['regenerate','plans-created','refresh','print']);
const view=computed(()=>buildReview(props.room));
const activeReplayEvent=ref(null);
function replayAt(event){
  if(!event)return;
  activeReplayEvent.value=null;
  nextTick(()=>{activeReplayEvent.value=event;});
}
const priorityRecommendations=computed(()=>view.value.coachingFocuses
  .filter(item=>item.recommendation)
  .slice(0,3));
function conciseCoachText(value,maxLength=92){
  const text=withEvidenceTimes(value).replace(/\s+/g,' ').trim();
  if(text.length<=maxLength)return text;
  const sample=text.slice(0,maxLength);
  const lastBoundary=Math.max(sample.lastIndexOf('，'),sample.lastIndexOf('；'),sample.lastIndexOf('。'));
  const end=lastBoundary>=Math.floor(maxLength*.58)?lastBoundary+1:maxLength;
  return `${text.slice(0,end).replace(/[，；\s]+$/,'')}…`;
}
const lessonCases=computed(()=>{
  const topic=String(props.room?.topic||props.room?.report?.topic||'').toLowerCase();
  if(/分数|分之一|分数的初步认识/.test(topic))return [
    {title:'2024年全国“田家炳杯”小学数学决赛入围作品——分数的初步认识',meta:'同课题 · 课堂试讲视频',why:'可对照决赛课例如何从具体情境引出分数，并组织概念说明与课堂互动。',award:'视频标题标注：决赛入围作品',awardTone:'verified',url:'https://www.bilibili.com/video/BV1CPpdzqEw3/',embedUrl:'https://player.bilibili.com/player.html?bvid=BV1CPpdzqEw3&page=1&autoplay=0&danmaku=0',source:'哔哩哔哩 · BV1CPpdzqEw3',focusTags:['情境引入','概念建构','课堂互动']},
    {title:'《分数的初步认识》第一课时公开课',meta:'同课题 · 小学数学公开课视频',why:'可对照第一课时的教学流程、分数意义讲解和学生参与方式。',award:'视频标题标注：小学数学优质课',awardTone:'unverified',url:'https://www.bilibili.com/video/BV1hmxx64Ems/',embedUrl:'https://player.bilibili.com/player.html?bvid=BV1hmxx64Ems&page=1&autoplay=0&danmaku=0',source:'哔哩哔哩 · BV1hmxx64Ems',focusTags:['教学流程','分数意义','学生参与']},
  ];
  return [];
});
const lessonSearchUrl=computed(()=>`https://www.bing.com/search?q=${encodeURIComponent(`${props.room?.topic||'课堂主题'} 同课异构 优质课 获奖 课堂实录`)}`);
const lessonSearchModes=computed(()=>{
  const topic=props.room?.topic||'课堂主题';
  return [
    {key:'video',label:'公开课实录',hint:'看课堂流程与师生互动',query:`${topic} 公开课 课堂实录`},
    {key:'award',label:'优质课案例',hint:'查找获奖与优质课资源',query:`${topic} 优质课 获奖 教学案例`},
    {key:'design',label:'教学设计',hint:'对照目标、活动与评价设计',query:`${topic} 教学设计 课件`},
  ].map(item=>({...item,url:`https://www.bing.com/search?q=${encodeURIComponent(item.query)}`}));
});
const mmAvailable=ref(false);
onMounted(async()=>{try{const {data}=await api.get('/classroom/capabilities',{skipBusy:true});mmAvailable.value=data.mm_tba_available===true;}catch{}});
const linkedCoachCount=computed(()=>view.value.coachingFocuses.filter(item=>item.evidence.length).length);
const coachDomainChart=computed(()=>{
  const domains=[
    {key:'emotional_support',label:'情感支持',tone:'emotion'},
    {key:'classroom_organization',label:'课堂组织',tone:'organization'},
    {key:'instructional_support',label:'教学支持',tone:'instruction'},
  ];
  const rows=domains.map(domain=>{
    const focuses=view.value.coachingFocuses.filter(item=>item.domain===domain.key);
    return {...domain,count:focuses.length,evidenceCount:focuses.reduce((sum,item)=>sum+item.evidence.length,0)};
  });
  const total=rows.reduce((sum,row)=>sum+row.count,0);
  return rows.map(row=>({...row,share:total?Math.round(row.count/total*100):0}));
});
const evidenceMix=computed(()=>{
  const events=view.value.events;
  const categories=[
    {key:'transcript',label:'教师转写',color:'#d46c32',matches:event=>event.type==='transcript'},
    {key:'student',label:'模拟学生发言',color:'#7961a8',matches:event=>event.type==='student'},
    {key:'playback',label:'播放记录',color:'#25877d',matches:event=>event.type==='playback'},
    {key:'visual',label:'画面与动作线索',color:'#4778a8',matches:event=>['vision','pose','mm_tba_action'].includes(event.type)},
  ];
  const rows=categories.map(item=>({...item,count:events.filter(item.matches).length}));
  const classified=rows.reduce((sum,item)=>sum+item.count,0);
  rows.push({key:'other',label:'其他课堂记录',color:'#9b8061',count:Math.max(0,events.length-classified)});
  const total=events.length;
  let angle=0;
  const segments=rows.map(item=>{
    const share=total?item.count/total:0;
    const start=angle;
    angle+=share*360;
    return {...item,share:Math.round(share*100),start,end:angle};
  });
  const gradient=segments.filter(item=>item.count).map(item=>`${item.color} ${item.start}deg ${item.end}deg`).join(', ');
  return {rows:segments,total,style:gradient?{background:`conic-gradient(${gradient})`}:undefined};
});
const transcriptTimeline=computed(()=>{
  const span=Math.max(Number(view.value.duration)||0,Number(view.value.span)||0,1);
  const transcripts=view.value.events.filter(event=>event.type==='transcript'&&Number.isFinite(event.at_ms)&&event.at_ms>=0);
  const bucketCount=6;
  const buckets=Array.from({length:bucketCount},(_,index)=>{
    const start=span*index/bucketCount;
    const end=span*(index+1)/bucketCount;
    const events=transcripts.filter(event=>event.at_ms>=start&&(index===bucketCount-1?event.at_ms<=end:event.at_ms<end));
    return {key:index,start,end,events,count:events.length,label:`${time(start)}–${time(end)}`};
  });
  const max=Math.max(1,...buckets.map(bucket=>bucket.count));
  return buckets.map(bucket=>({...bucket,height:bucket.count?Math.max(8,Math.round(bucket.count/max*100)):0}));
});
const rubricGroups=computed(()=>{
  const domains=view.value.rubric?.domains||[];
  return domains.map(domain=>({...domain,items:(view.value.rubric?.items||[]).filter(item=>item.domain_key===domain.key)}));
});
const status=computed(()=>({deleted:'报告已删除',idle:'待评课',running:'评课进行中',completed:'已完成',failed:'生成失败',insufficient:'证据不足 · 未生成'}[props.room.report_state]||'待评课'));
const drawerOpen=ref(false), drawerTitle=ref('课堂证据'), evidence=ref([]), filter=ref('');
const playbackEvent=ref(null);
const reportStage=computed(()=>({checking:'整理采集情况',preparing:'整理课堂证据',judging:'AI 评审中',validating:'校验评审结果',completed:'完成',failed:'生成失败'}[props.room.report_stage]||'等待评审状态'));
const missingReadiness=computed(()=>props.room.report?.data_readiness?.checks?.filter(item=>!item.passed)||[]);
const imageOpen=ref(false), image=ref(''), imageError=ref(''), imageLoading=ref(false), objection=ref('');
const kbOpen=ref(false), kbLoading=ref(false), kbError=ref(''), kbChunk=ref(null), kbDocument=ref(null), kbEvidence=ref([]);
let imageRequest=0;
const filtered=computed(()=>evidence.value.filter(e=>!filter.value || `${eventLabel(e)} ${eventText(e)} #${e.id} ${time(e.at_ms)}`.includes(filter.value.trim())));
const motion=computed(()=>props.room.report?.motion_evidence);
const sources=computed(()=>props.room.report?.sources||[]);
const behaviorLabels={teacher_question:'教师提问',student_response:'学生完整回应',question_response:'提问与回应',teacher_followup:'教师追问',teacher_feedback:'教师反馈',teacher_summary:'课堂小结',post_question_silence:'提问后的静默间隔',board_observation:'可见板书',board_speech_context:'板书与授课发言',motion_speech_context:'动作与授课发言',teacher_writing_observation:'书写动作线索',teacher_pointing_observation:'指向动作线索',facial_appearance_observation:'面部外观描述'};
const coachingVisuals={
  emotional_support:{icon:MoodSmile,caption:'师生回应与支持',tone:'emotion'},
  classroom_organization:{icon:School,caption:'流程组织与课堂节奏',tone:'organization'},
  instructional_support:{icon:Book2,caption:'讲解、反馈与思维支持',tone:'instruction'},
};
const behaviors=computed(()=>props.room.behavior_analysis?.segments||[]);
const teachingProfileSummary=computed(()=>{
  const evidencedFocuses=view.value.coachingFocuses.filter(item=>item.evidence.length);
  const positiveKeys=new Set(['positive_climate','teacher_sensitivity','student_perspective','concept_development','analysis_inquiry','instructional_dialogue','productivity','learning_formats']);
  const positive=evidencedFocuses.find(item=>positiveKeys.has(item.key))||evidencedFocuses[0];
  const improvement=evidencedFocuses.find(item=>item!==positive&&item.recommendation)||evidencedFocuses.find(item=>item.recommendation);
  const concise=value=>withEvidenceTimes(value).replace(/\s+/g,' ').trim().replace(/[；。]+$/,'').slice(0,52);
  const praise=positive
    ? `${positive.label}方面有值得肯定的表现，${concise(positive.observation)||'课堂中呈现了相应的教学实践'}`
    : '本节课堂记录中有可供复盘的教学内容与课堂表现';
  const next=improvement
    ? `${improvement.label}方面，${concise(improvement.recommendation)||'可结合本节教学目标进一步打磨'}`
    : '本节暂未形成明确的改进建议，可结合教学目标、课堂节奏和师生互动继续复盘';
  return {praise,next};
});
const mmEvents=computed(()=>(props.room.events||[]).filter(event=>event.type==='mm_tba_action'));
const mmStatus=computed(()=>(props.room.events||[]).filter(event=>event.type==='mm_tba_status').at(-1)?.data);
const mmCounts=computed(()=>mmEvents.value.reduce((counts,event)=>{const label=event.data.label;counts[label]=(counts[label]||0)+1;return counts;},{Normal:0,Writing:0,Pointing:0}));
const mmActionStats=computed(()=>{
  const total=['Normal','Writing','Pointing'].reduce((sum,label)=>sum+(Number(mmCounts.value[label])||0),0);
  return [
    {key:'Normal',label:'正常状态',color:'normal',count:Number(mmCounts.value.Normal)||0},
    {key:'Writing',label:'书写动作',color:'writing',count:Number(mmCounts.value.Writing)||0},
    {key:'Pointing',label:'指向动作',color:'pointing',count:Number(mmCounts.value.Pointing)||0},
  ].map(item=>({...item,percent:total?Math.round(item.count/total*100):0}));
});
const mmActionTotal=computed(()=>mmActionStats.value.reduce((sum,item)=>sum+item.count,0));
const mmFilter=ref('Writing');
const mmShown=computed(()=>mmEvents.value.filter(event=>mmFilter.value==='all'||event.data.label===mmFilter.value));
const mmBusy=ref(false),mmMessage=ref('');
const mmAdvice=ref(''),mmAdviceBusy=ref(false),mmAdviceError=ref('');
let mmPoll=null;
async function analyzeMmTba(){
  if(mmBusy.value || mmStatus.value?.status==='running')return;
  mmBusy.value=true;mmMessage.value='正在读取本机录像…';
  try{
    const recording=await getClassroomRecording(location.origin,auth.user?.id,props.room.session_id);
    if(!recording){mmMessage.value='请先在课后录像预览中点击“保存到本机”，然后返回报告页。';return;}
    const form=new FormData();form.append('file',recording.blob,recording.filename);
    form.append('segments',JSON.stringify(recording.segments));
    mmMessage.value='正在把本机录像交给本机 MM-TBA 推理服务…';
    await api.post(`/classroom/sessions/${props.room.session_id}/mm-tba`,form,{timeout:300000,skipBusy:true});
    mmMessage.value='已开始分析，完成后此页会更新。';emit('refresh');
    clearInterval(mmPoll);mmPoll=setInterval(()=>emit('refresh'),5000);
  }catch(error){mmMessage.value=error.response?.data?.message||'分析启动失败，请检查本机模型环境后重试。';}
  finally{mmBusy.value=false;}
}
async function requestMmAdvice(){
  if(mmAdviceBusy.value||!mmActionTotal.value)return;
  mmAdviceBusy.value=true;mmAdviceError.value='';mmAdvice.value='';
  try{
    const samples=mmEvents.value.slice(0,12).map(event=>({label:event.data?.label,at_ms:event.at_ms}));
    const {data}=await api.post(`/classroom/sessions/${props.room.session_id}/mm-tba-advice`,
      {counts:mmCounts.value,samples},{timeout:60000,skipBusy:true});
    mmAdvice.value=data.advice;
  }catch(error){mmAdviceError.value=error.response?.data?.message||'AI 建议生成失败，请稍后重试。';}
  finally{mmAdviceBusy.value=false;}
}
watch(mmStatus,status=>{if(status?.status==='completed'||status?.status==='failed'){clearInterval(mmPoll);mmPoll=null;mmMessage.value=status.message||'';}});
function behaviorEvents(segment){return view.value.events.filter(event=>segment.event_ids?.includes(event.id));}
function evidenceExplanation(event){
  const text=eventText(event);
  const messages={
    teacher:'这是一条教师课堂表达记录。下方教学话语标签由原话规则匹配生成，只用于定位可能的话语行为；声音线索是本机音量/基频描述，不代表情绪识别结论。请结合录像和上下文复核。',
    student:'这是一条学生回应记录，可用于判断学生是否有参与、回应是否完整，以及教师是否继续追问。',
    vision:'这是一条画面观察记录，用于说明该时刻检测到的可见板书、动作或课堂场景信息。',
    playback:'这是一条课堂播放记录，可用于核对学生回应是否被完整播放。',
    teacher_question:'这是一条教师提问事件，可用于分析问题设计和课堂互动。',
    student_state_transition:'这是一次模拟学生状态变化，表示课堂互动后虚拟学生的理解状态发生了更新。'
  };
  return messages[event.type]||'这是一条已保存的课堂事件，建议结合视频画面和前后文一起复核。';
}
const evidenceStatusLabel=status=>({supported:'有课堂证据',partial:'部分证据',insufficient:'证据不足'}[status]||'待复核');
function withEvidenceTimes(value){
  const eventTimes=new Map(view.value.events.map(event=>[String(event.id),time(event.at_ms)]));
  return String(value||'').replace(/事件\s*(\d+(?:\s*(?:、|，|,|和|及)\s*(?:事件\s*)?\d+)*)/g,(_match,ids)=>{
    const stamps=[...ids.matchAll(/\d+/g)].map(([id])=>eventTimes.get(id)||'时间未记录');
    return stamps.length?`在 ${[...new Set(stamps)].join('、')} 时`:'';
  });
}
const evidenceTimes=items=>[...new Set((items||[]).map(event=>time(event.at_ms)).filter(value=>value!=='时间未记录'))].join('、');
function focusTimeline(focus){
  const duration=Math.max(Number(view.value.duration)||0,Number(view.value.span)||0,1);
  return focus.evidence.filter(event=>Number.isFinite(event.at_ms)&&event.at_ms>=0).map(event=>({
    event,
    label:time(event.at_ms),
    position:Math.max(0,Math.min(100,event.at_ms/duration*100)),
  }));
}
const transitions=computed(()=>view.value.events.filter(event=>event.type==='student_state_transition'));
const studentNames={ming:'小明',yu:'小雨',lin:'小林'};
const plans=computed(()=>props.room.practice_plans||[]);
const activePractice=computed(()=>props.room.active_practice_plan);
const activePracticeEvidence=computed(()=>{
  const ids=new Set((activePractice.value?.comparison?.retest_event_ids||[]).flat());
  return view.value.events.filter(event=>ids.has(event.id));
});
const generatingPractice=ref(false), practiceError=ref('');
async function generatePractice(){
  if(generatingPractice.value)return;
  generatingPractice.value=true;practiceError.value='';
  try{await api.post(`/classroom/sessions/${props.room.session_id}/practice-plans`,{}, {skipBusy:true});emit('plans-created');}
  catch(e){practiceError.value=e.response?.data?.message||'复练任务生成失败，请稍后重试。';}
  finally{generatingPractice.value=false;}
}
const sourceLink=s=>/^https?:\/\//i.test(s.url||s.source||'')?(s.url||s.source):null;
const modalityLabels={body:'身体姿态',hands:'手势动作',face:'面部几何'};
const ratio=m=>m.total_samples>0?Math.max(0,Math.min(100,m.observed_samples/m.total_samples*100)):0;
function showEvidence(items,title){evidence.value=items;playbackEvent.value=items[0]||null;drawerTitle.value=title;filter.value='';drawerOpen.value=true;}
async function showKbSource(source, linkedEvidence=[]){
  const chunkId=source?.chunkId;
  if(!Number.isInteger(chunkId)){return;}
  kbEvidence.value=linkedEvidence;
  kbError.value='';kbLoading.value=true;kbOpen.value=true;kbChunk.value=null;kbDocument.value=null;
  try{
    const data=await fetchRagChunk(chunkId);
    kbChunk.value=data.chunk;kbDocument.value=data.document;
  }catch{
    kbError.value='无法加载知识库原文。';
  }finally{kbLoading.value=false;}
}
function jumpToEvidence(events){
  if(!events?.length)return;
  showEvidence(events,'维度关联课堂事件');
}
async function showImage(event){
  const request=++imageRequest;
  imageError.value='';imageLoading.value=true;imageOpen.value=true;
  if(image.value)URL.revokeObjectURL(image.value); image.value='';
  try {
    const {data}=await api.get(`/classroom/sessions/${props.room.session_id}/evidence/${event.id}`,{responseType:'blob',timeout:15000,skipBusy:true});
    if(request!==imageRequest)return;
    image.value=URL.createObjectURL(data);
  } catch {if(request===imageRequest)imageError.value='截图不可用或没有访问权限。';}
  finally {if(request===imageRequest)imageLoading.value=false;}
}
function releaseImage(){imageRequest++;if(image.value)URL.revokeObjectURL(image.value);image.value='';}
watch(imageOpen,open=>{if(!open)releaseImage();});
onBeforeUnmount(()=>{releaseImage();clearInterval(mmPoll);});
function regenerate(){
  if(!props.busy && window.confirm('重新评课会调用 AI 并消耗授课额度；成功后更新本节报告。确认继续？'))emit('regenerate',objection.value.trim());
}
</script>
<template>
  <article class="evidence-report" aria-label="课堂 AI 评课报告">
    <div class="report-status-line"><span :class="['report-status',room.report_state]"><i aria-hidden="true" />{{ status }}</span><span>{{ view.hasReport ? '报告版本 v'+(room.report_version||1) : '记录已保留' }}</span></div>
    <div v-if="room.report_state==='running'" class="review-inline-alert" role="status" aria-live="polite">{{reportStage}}。可离开此页，稍后从历史课堂继续查看。</div>
    <button class="review-button no-print" @click="showEvidence(view.events,'录像与课堂记录')">录像与课堂记录</button>
    <p v-if="view.hasReport && room.report?.data_readiness?.dimension_eligibility?.posture===false" class="review-inline-alert" role="status">动作或场景证据不足，本节不形成非语言行为观察。</p>
    <p v-if="room.report_state==='failed'" class="review-inline-alert" role="alert">{{ room.report_error || '报告生成失败，可在下方重试。' }}</p>
    <section v-if="room.report_state==='insufficient'" class="report-blocked review-panel">
      <ShieldCheck aria-hidden="true" /><h2>这节课的证据还不足以形成教练反馈</h2><p>本次没有生成替代结论；请先补足课堂记录，再回看证据。</p>
      <ul><li v-for="reason in room.report_readiness?.reasons || [room.report_error || '请核对课堂采集记录。']" :key="reason">{{ reason }}</li></ul>
      <p class="review-caption">{{ room.report_readiness?.notice }}</p>
    </section>
      <div v-if="view.hasReport" class="report-actions-panel report-toolbar no-print">
        <router-link class="review-button" to="/classroom">模拟课堂<ArrowUpRight aria-hidden="true" /></router-link>
        <button class="review-button" :disabled="busy" @click="emit('refresh')"><Refresh aria-hidden="true" />刷新</button>
        <button v-if="room?.report && room.report_state!=='insufficient'" class="review-button" @click="emit('print')"><Printer aria-hidden="true" />打印 / PDF</button>
      </div>
    <p v-if="room.report?.generation_mode==='basic-records'" class="review-inline-alert" role="status">{{ room.report.notice }}</p>
    <div v-if="view.hasReport" class="report-workspace">
      <div class="report-main-column">
      <section class="review-panel report-video-panel" aria-labelledby="report-video-heading">
        <ClassroomReplay :room="room" :event="activeReplayEvent" recording-title="本节课堂录像" />
      </section>
      <section v-if="view.hasReport" class="review-panel report-evidence-visuals" aria-labelledby="evidence-visuals-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">EVIDENCE IN PICTURES</p><h2 id="evidence-visuals-heading">课堂记录可视化</h2></div><span>按本节已保存记录统计</span></div>
        <div class="report-evidence-visuals__grid">
          <section class="report-evidence-chart" aria-labelledby="evidence-mix-heading">
            <div><h3 id="evidence-mix-heading">记录类型构成</h3><p>各类已保存课堂事件数量</p></div>
            <div class="report-evidence-donut-layout">
              <div class="report-evidence-donut" :class="{'is-empty':!evidenceMix.total}" :style="evidenceMix.style" role="img" :aria-label="`共${evidenceMix.total}条记录：${evidenceMix.rows.map(row=>`${row.label}${row.count}条`).join('，')}`"><div><strong>{{evidenceMix.total}}</strong><span>条记录</span></div></div>
              <ul class="report-evidence-legend"><li v-for="item in evidenceMix.rows" :key="item.key"><span :style="{background:item.color}"/><b>{{item.label}}</b><small>{{item.count}} 条 · {{item.share}}%</small></li></ul>
            </div>
            <small class="report-evidence-chart__note">模拟学生发言与播放记录分开展示；事件数量不代表教学质量。</small>
          </section>
          <section class="report-evidence-chart report-transcript-chart" aria-labelledby="transcript-chart-heading">
            <div><h3 id="transcript-chart-heading">教师转写在课堂中的分布</h3><p>按课堂时长均分为 6 段；点击柱形回看该时段</p></div>
            <div v-if="view.metrics.transcripts" class="report-transcript-bars" role="group" aria-label="教师转写数量分布柱状图">
              <button v-for="bucket in transcriptTimeline" :key="bucket.key" type="button" :disabled="!bucket.count" :aria-label="`${bucket.label}，${bucket.count}条教师转写，点击回看`" :title="`${bucket.label} · ${bucket.count} 条转写`" @click="showEvidence(bucket.events,`${bucket.label} · 教师转写`)"><span class="report-transcript-bars__count">{{bucket.count||''}}</span><i :style="{height:`${bucket.height}%`}"/><small>{{bucket.label}}</small></button>
            </div>
            <p v-else class="report-evidence-chart__empty">本节没有带时间戳的教师转写，暂时无法绘制时间分布。</p>
            <small class="report-evidence-chart__note">柱高只表示该时段保存的转写条数，不代表教师语速或讲授质量。</small>
          </section>
        </div>
      </section>
      <section class="review-panel report-evidence-map" aria-labelledby="evidence-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">{{ view.hasReport?'03':'01' }} / EVIDENCE MAP</p><h2 id="evidence-heading"><ListDetails aria-hidden="true" />课堂证据时间线</h2></div><button class="review-button no-print" @click="showEvidence(view.events,'全部课堂记录')">全部 {{ view.events.length }} 条<ArrowUpRight aria-hidden="true" /></button></div>
        <p class="review-caption">每个刻度是一条事件；密度不代表质量或持续时长。完整播放需关联学生回复，并排除失败、取消与打断。</p>
        <div class="evidence-map" aria-label="课堂事件分层时间线">
          <button v-for="lane in view.lanes" :key="lane.key" class="evidence-lane" :class="lane.key" :disabled="!lane.count" :aria-label="lane.label+'，'+lane.count+' 条，查看记录'" @click="showEvidence(lane.allEvents,lane.label+' · 记录')"><span>{{ lane.label }}</span><span class="lane-track" aria-hidden="true"><i v-for="event in lane.events" :key="event.id" :style="{left:event.position+'%'}"/></span><b>{{ lane.count }}</b></button>
          <div class="evidence-time-axis" aria-hidden="true"><span>0:00</span><span>{{ time(view.span/2) }}</span><span>{{ time(view.span) }}</span></div>
        </div>
        <p v-if="view.duration===null || view.untimed" class="review-caption">{{ view.duration===null?'课堂时长未记录，横轴为已知事件跨度。':'' }}{{ view.untimed ? view.untimed+' 条事件没有有效时间戳，仅在记录列表展示。' : '' }}</p>
      </section>
      <section class="report-video-suggestions" aria-labelledby="video-suggestions-heading">
        <div class="report-video-suggestions__heading"><p class="review-eyebrow">NEXT PRACTICE</p><h2 id="video-suggestions-heading">下一次可以这样练</h2><span>点时间直接回看录像</span></div>
        <article v-for="(item,index) in priorityRecommendations" :key="item.key" class="report-video-suggestion">
          <span class="report-video-suggestion__number">0{{index+1}}</span>
          <div class="report-video-suggestion__body">
            <h3>{{item.label}}</h3>
            <p class="report-video-suggestion__observation"><b>课堂表现</b>{{conciseCoachText(item.observation)}}</p>
            <p class="report-video-suggestion__practice"><b>下次试试</b>{{conciseCoachText(item.recommendation)}}</p>
            <div v-if="focusTimeline(item).length" class="report-video-suggestion__times"><span>复盘时间</span><button v-for="point in focusTimeline(item).slice(0,4)" :key="`${item.key}-${point.event.id}`" type="button" @click="replayAt(point.event)">{{point.label}} ↗</button></div>
            <small v-else class="report-video-suggestion__no-time">本条建议暂未匹配到精确录像时间点。</small>
            <details class="report-video-suggestion__full"><summary>展开完整观察与建议</summary><p><b>课堂表现</b>{{withEvidenceTimes(item.observation)}}</p><p><b>下次试试</b>{{withEvidenceTimes(item.recommendation)}}</p></details>
          </div>
        </article>
        <p v-if="!priorityRecommendations.length" class="report-video-suggestions__empty">本节暂未形成可关联录像时间点的建议。报告仍保留课堂观察和证据说明。</p>
      </section>

      </div>
      <div class="report-detail-column">
      <p v-if="room.report_state!=='completed'" class="review-inline-alert">以下保留的是上一版报告，本次尚未生成成功。</p>

      <section class="report-overview review-panel" aria-labelledby="report-heading">
        <div class="report-intro"><p class="review-eyebrow">CLASSROOM COACH</p><h2 id="report-heading">本节课堂教练反馈</h2><p>从可回看的课堂事实出发，整理观察与下一步练习。</p><span class="report-method-tag"><ShieldCheck aria-hidden="true" />CLASS-Secondary 相关观察主题 · LINK 辅助复盘</span></div>
        <div class="coach-summary"><strong>{{ view.coachingFocuses.length }}</strong><span>条观察反馈</span><small>{{ linkedCoachCount }} 条关联到课堂事件</small></div>
      </section>
      <section v-if="view.hasReport" class="review-panel report-visual-summary" aria-labelledby="visual-summary-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">REPORT AT A GLANCE</p><h2 id="visual-summary-heading">本节概览</h2></div><span>建议条目与证据数量</span></div>
        <div class="report-summary-metrics">
          <div><strong>{{view.coachingFocuses.length}}</strong><span>观察建议</span></div>
          <div><strong>{{linkedCoachCount}}</strong><span>有课堂证据</span></div>
          <div><strong>{{view.metrics.transcripts}}</strong><span>教师转写</span></div>
          <div><strong>{{view.metrics.completed}}</strong><span>完整播放</span></div>
        </div>
        <div class="report-domain-chart" role="img" aria-label="课堂观察建议在三个组织领域中的条目数量分布">
          <div v-for="domain in coachDomainChart" :key="domain.key" class="report-domain-row" :class="'tone-'+domain.tone">
            <div class="report-domain-label"><span>{{domain.label}}</span><b>{{domain.count}} 条</b></div>
            <div class="report-domain-track"><i :style="{width:domain.share+'%'}" /></div>
            <small>{{domain.evidenceCount}} 条证据引用</small>
          </div>
        </div>
        <p class="review-caption">图表展示报告建议条目和被引用的记录数量，不是教学表现分数；点击左侧建议卡片可查看原始课堂证据。</p>
      </section>
      <details v-if="view.rubric" class="review-panel report-rubric report-rubric-fold">
        <summary class="report-section-title"><div><p class="review-eyebrow">LINK RUBRIC · V0.2</p><h2 id="rubric-heading">查看 12 项详细评分与依据</h2></div><span>覆盖 {{view.rubric.coverage_pct||0}}% · 展开查看</span></summary>
        <div class="report-rubric-fold__content">
        <div class="report-section-title"><div><p class="review-eyebrow">LINK RUBRIC · V0.2</p><h2>12 项课堂量规</h2></div><span>1–5 分 · 覆盖 {{view.rubric.coverage_pct||0}}%</span></div>
        <div class="rubric-overall">
          <div><small>已评分项目加权结果</small><strong>{{view.rubric.overall_score==null?'—':Math.round(view.rubric.overall_score)}}</strong><span v-if="view.rubric.overall_score!=null">/100</span></div>
          <p>{{view.rubric.notice||'分数依据已引用的课堂证据计算。'}} 未评分项不按 0 分处理；请结合覆盖率与逐项证据阅读。</p>
        </div>
        <div class="rubric-domain-grid">
          <article v-for="group in rubricGroups" :key="group.key" class="rubric-domain-card">
            <header><div><h3>{{group.label}}</h3><small>权重 {{group.weight}}% · 覆盖 {{group.scored_weight}}%</small></div><strong>{{group.score==null?'—':group.score}}<small>/5</small></strong></header>
            <div class="rubric-domain-track"><i :style="{width:group.score==null?'0%':`${group.score/5*100}%`}" /></div>
            <div class="rubric-item-list">
              <details v-for="item in group.items" :key="item.key" class="rubric-item" :class="`status-${item.status}`">
                <summary><span class="rubric-item-key">{{item.key}}</span><span class="rubric-item-name">{{item.label}} <small>{{item.weight}}%</small></span><span class="rubric-item-status">{{rubricStatusLabel(item.status)}}</span><b>{{item.score==null?'—':item.score}}</b></summary>
                <div class="rubric-item-detail"><p>{{item.rationale}}</p><p v-if="item.next_step"><strong>下一步：</strong>{{item.next_step}}</p><small v-if="item.evidence_notice" class="review-caption">{{item.evidence_notice}}</small>
                  <div class="kb-source-actions"><button type="button" class="review-button" :disabled="!item.evidence.length" @click="showEvidence(item.evidence,`${item.key} ${item.label} · 评分证据`)">回看证据{{item.evidence.length?`（${item.evidence.length}）`:''}}</button><span v-if="item.evidence.length">{{evidenceTimes(item.evidence)||'时间未记录'}}</span><span v-if="item.sources.length">依据 {{item.sources.length}} 项</span></div>
                </div>
              </details>
            </div>
          </article>
        </div>
        <p class="review-caption">这是 LINK 操作性量规试评，不是 CLASS 正式评分或经信效度验证的标准化测验。MM‑TBA 动作类别不单独计分。</p>
        </div>
      </details>
      <details v-else-if="view.hasReport" class="review-panel report-rubric report-rubric--legacy report-rubric-fold">
        <summary class="report-section-title"><div><p class="review-eyebrow">LINK RUBRIC · V0.2</p><h2>查看 12 项详细评分</h2></div><span>历史报告 · 展开查看</span></summary>
        <div class="report-rubric-fold__content">
        <div class="report-section-title"><div><p class="review-eyebrow">LINK RUBRIC · V0.2</p><h2>12 项课堂量规</h2></div><span>历史报告</span></div>
        <p>这份报告生成时尚未使用 12 项评分锚点。原有观察建议和课堂证据已保留；点击页面下方“重新评课”后，系统会按新量规生成逐项结果。</p>
        </div>
      </details>
      <section v-if="view.hasReport" class="review-panel report-teaching-profile" aria-labelledby="teaching-profile-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">TEACHING PROFILE</p><h2 id="teaching-profile-heading">本节授课特点</h2></div><span>依据本节记录归纳</span></div>
        <p class="report-teaching-profile__summary"><span class="report-teaching-profile__positive-label">做得好的地方：</span><span class="report-teaching-profile__positive">{{teachingProfileSummary.praise}}</span><span class="report-teaching-profile__improvement-label">可以改进的地方：</span><span>{{teachingProfileSummary.next}}</span></p>
        <small>结合本节课堂表现与评课建议生成，具体内容会随测评结果变化。</small>
      </section>
      <section class="review-panel report-lesson-cases" aria-labelledby="lesson-cases-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">SAME TOPIC · DIFFERENT LESSONS</p><h2 id="lesson-cases-heading">同课异构｜看看别人怎么教</h2></div><span>{{lessonCases.length?`按“${room.topic}”匹配`:'按本节课题查找'}}</span></div>
        <p class="report-lesson-cases__intro">两段《分数的初步认识》课堂视频，可对照教学流程、概念建构与课堂互动。奖项信息按视频页面标题标注。</p>
        <div v-if="lessonCases.length" class="report-lesson-cases__grid">
          <article v-for="item in lessonCases" :key="item.url" class="report-lesson-case">
            <div class="report-lesson-case__top"><span>{{item.meta}}</span><b :class="`case-award-${item.awardTone}`">{{item.award}}</b></div>
            <h3>{{item.title}}</h3>
            <div v-if="item.embedUrl" class="report-lesson-case__video"><iframe :src="item.embedUrl" :title="item.title" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen /></div>
            <p>{{item.why}}</p>
            <div class="report-case-focus"><small>可对照</small><span v-for="focus in item.focusTags" :key="focus">{{focus}}</span></div>
            <a :href="item.url" target="_blank" rel="noopener noreferrer">在哔哩哔哩打开 ↗</a><small>{{item.source}}</small>
          </article>
        </div>
        <div v-else class="report-lesson-search-grid">
          <a v-for="item in lessonSearchModes" :key="item.key" :href="item.url" target="_blank" rel="noopener noreferrer" class="report-lesson-search-card"><span>{{item.label}}</span><b>{{item.hint}}</b><i>按“{{room.topic}}”搜索 ↗</i></a>
          <p>目前没有已核验的同主题案例条目；上面是按本课题生成的公开网页检索入口，搜索结果需自行核对来源和获奖信息。</p>
          <a class="report-lesson-search-all" :href="lessonSearchUrl" target="_blank" rel="noopener noreferrer">打开综合搜索 ↗</a>
        </div>
      </section>
      </div>
    </div>
    <div v-if="view.hasReport" class="report-full-width">
      <section class="review-panel report-profile" aria-labelledby="profile-heading">
        <div class="report-section-title"><div><p class="review-eyebrow">02 / OBSERVATION THEMES</p><h2 id="profile-heading"><Focus2 aria-hidden="true" />课堂观察与练习建议</h2></div><span>有证据才形成观察</span></div>
        <p class="review-caption">观察主题参考 CLASS-Secondary 的领域组织；LINK 未经过该量表的正式培训、认证或本地信效度验证。</p>
        <template v-if="view.hasCoaching">
          <section v-for="group in view.coachingGroups" :key="group.key" class="coach-domain-group" :class="`tone-${coachingVisuals[group.key]?.tone||'instruction'}`">
            <header class="coach-domain-heading"><span class="coach-domain-icon"><component :is="coachingVisuals[group.key]?.icon||Book2" aria-hidden="true" /></span><div><h3>{{ group.label }}</h3><small>{{coachingVisuals[group.key]?.caption||'课堂观察与练习方向'}}</small></div><span class="coach-domain-count">{{group.focuses.length}} 项观察</span></header>
            <article v-for="focus in group.focuses" :key="focus.key" class="coach-focus-card">
              <header><strong>{{ focus.label }}</strong><span>{{ evidenceStatusLabel(focus.evidence_status) }}</span></header>
              <div class="coach-focus-block coach-focus-observation"><span class="coach-focus-block-icon"><Focus2 aria-hidden="true" /></span><div><b>课堂观察</b><p>{{ withEvidenceTimes(focus.observation) }}</p></div></div>
              <small v-if="focus.validation_notice" class="review-caption">{{ focus.validation_notice }}</small>
              <small v-if="focus.evidence.some(event=>event.type==='student')" class="review-caption">本条引用含 LINK 虚拟学生生成的模拟回应，不代表真实学生表现。</small>
              <div class="coach-focus-block coach-focus-practice"><span class="coach-focus-block-icon"><Bulb aria-hidden="true" /></span><div><b>下一步练习</b><p>{{ withEvidenceTimes(focus.recommendation) }}</p></div></div>
              <div v-if="focusTimeline(focus).length" class="coach-evidence-timeline">
                <div class="coach-evidence-timeline__heading"><span>录像回看位置</span><small>点击时间点查看片段</small></div>
                <div class="coach-evidence-timeline__track" role="group" :aria-label="focus.label+'对应的录像时间点'">
                  <button v-for="(point,index) in focusTimeline(focus)" :key="point.event.id??`${point.label}-${index}`" type="button" class="coach-evidence-timeline__point" :style="{left:`${point.position}%`}" :aria-label="`回看 ${point.label}`" :title="`回看 ${point.label}`" @click="showEvidence([point.event],`${focus.label} · ${point.label}`)" />
                </div>
                <div class="coach-evidence-timeline__axis"><span>0:00</span><span>{{time(Math.max(view.duration||0,view.span||0))}}</span></div>
                <div class="coach-evidence-timeline__labels"><button v-for="(point,index) in focusTimeline(focus)" :key="`time-${point.event.id??index}`" type="button" @click="showEvidence([point.event],`${focus.label} · ${point.label}`)">{{point.label}}</button></div>
              </div>
              <div class="kb-source-actions"><button type="button" class="review-button" :disabled="!focus.evidence.length" @click="showEvidence(focus.evidence,focus.label+' · 课堂片段')">回看课堂片段</button><span v-if="focus.evidence.length" class="coach-evidence-times">录像时间：{{evidenceTimes(focus.evidence)||'时间未记录'}}</span><span v-if="focus.sources.length">教学依据 {{ focus.sources.length }} 项</span></div>
              <details v-if="focus.sources.length" class="dimension-sources"><summary>查看依据原文</summary><article v-for="source in focus.sources" :key="source.id"><strong>{{ source.title }}</strong><p>{{ source.text }}</p><button v-if="source.isKb" type="button" class="review-button" @click="showKbSource(source,focus.evidence)">知识库原文</button></article></details>
            </article>
          </section>
          <p v-if="!view.coachingGroups.length" class="review-inline-alert">本节暂未形成有充分课堂证据支持的观察建议。可以回看时间线并补充课堂目标或教师说明。</p>
          <p class="review-caption">学生投入不根据 LINK 虚拟学生的回答推断；需要真实学生的可观察证据才能讨论该主题。</p>
        </template>
        <section v-else-if="view.legacyNotes.length" class="coach-domain-group legacy-coach-notes">
          <h3>历史报告中的旧版观察项</h3><p class="review-caption">这些内容保留自旧版 LINK 六维报告，仅隐藏旧分数；它们没有被重新验证或转换为 CLASS-Secondary 结论。重新生成后才会按新教练结构输出。</p>
          <article v-for="note in view.legacyNotes" :key="note.key" class="coach-focus-card"><header><strong>{{ note.label }}</strong><span>{{ evidenceStatusLabel(note.evidenceStatus) }}</span></header><p>{{ note.reason }}</p><button type="button" class="review-button" :disabled="!note.evidence.length" @click="showEvidence(note.evidence,note.label+' · 历史证据')">查看 {{ note.evidence.length }} 条课堂证据</button></article>
        </section>
        <p v-else class="review-caption">暂无教练反馈。完成课堂采集后可生成新的证据关联建议。</p>
      </section>
    <section v-if="room.state==='ended' && mmAvailable" class="review-panel" aria-labelledby="mm-tba-heading">
      <div class="report-section-title"><div><p class="review-eyebrow">MM-TBA</p><h2 id="mm-tba-heading">录像动作分析</h2></div><span>SlowFast ACRN · 需回看核对</span></div>
      <p class="review-caption">分析已保存到当前浏览器的课堂录像。点击后录像会传到本机后端运行 MM-TBA；临时录像在分析结束后删除。Normal 是模型的动作类别，不表示表情正常。标签不是教学评分。</p>
      <button v-if="mmStatus?.status!=='completed'" type="button" class="review-button no-print" :disabled="mmBusy||mmStatus?.status==='running'" @click="analyzeMmTba">{{mmBusy?'准备中…':mmStatus?.status==='running'?'分析中…':'用 MM-TBA 分析本机录像'}}</button>
      <p v-if="mmMessage||mmStatus?.message" role="status">{{mmMessage||mmStatus?.message}}</p>
      <p v-if="mmEvents.length">动作采样：Normal {{mmCounts.Normal}} · Writing {{mmCounts.Writing}} · Pointing {{mmCounts.Pointing}}。每条保留置信度与录像时间点；若要让 AI 教练建议参考这些动作线索，可在分析完成后重新生成报告。</p>
      <button v-if="mmActionTotal" type="button" class="review-button no-print" :disabled="mmAdviceBusy" @click="requestMmAdvice">{{mmAdviceBusy?'AI 正在整理建议…':'单独生成 AI 动作建议'}}</button>
      <p v-if="mmAdvice" class="mm-advice-result"><strong>AI 动作建议</strong>{{mmAdvice}}<small>仅供录像复核参考；动作分类本身不代表教学质量评分。</small></p>
      <p v-if="mmAdviceError" class="review-inline-alert" role="alert">{{mmAdviceError}}</p>
      <label v-if="mmEvents.length">查看类别 <select v-model="mmFilter"><option value="Writing">Writing · 书写</option><option value="Pointing">Pointing · 指向</option><option value="Normal">Normal · 其他常态动作</option><option value="all">全部</option></select></label>
      <ol v-if="mmShown.length" class="behavior-list"><li v-for="event in mmShown.slice(0,60)" :key="event.id"><time>{{time(event.at_ms)}}</time><strong>{{event.data.label}}</strong><p>置信度 {{Number(event.data.confidence).toFixed(3)}} · 模型预测，需回看确认</p><button type="button" class="review-button no-print" @click="showEvidence([event],event.data.label+' · 原始录像')">回看录像</button></li></ol>
      <p v-if="mmShown.length>60" class="review-caption">当前类别只展示前60条；全部结果保存在课堂事件中。</p>
    </section>
    <section class="review-panel report-behaviors" aria-labelledby="behavior-heading">
      <div class="report-section-title"><div><p class="review-eyebrow">BEHAVIOR TRACE</p><h2 id="behavior-heading"><ListDetails aria-hidden="true" />可回放的教学行为</h2></div><span>规则识别 · 不代表教学质量评分</span></div>
      <p class="review-caption">只展示能关联到原始课堂事件的片段。云端画面每15秒最多采样一帧，动作线索只代表采样瞬间；面部只描述可见外观，不判断情绪或正常与否。点击证据可定位本机录像。</p>
      <p class="review-caption">可用记录：教师转写 {{ room.behavior_analysis?.coverage?.teacher_transcripts||0 }} 段，完整学生回应 {{ room.behavior_analysis?.coverage?.completed_student_replies||0 }} 次，画面采样 {{ room.behavior_analysis?.coverage?.vision_samples||0 }} 条，本地可观察动作样本 {{ room.behavior_analysis?.coverage?.observed_motion_samples||0 }} 条。</p>
      <ol v-if="behaviors.length" class="behavior-list">
        <li v-for="(segment,index) in behaviors" :key="segment.kind+'-'+segment.event_ids.join('-')+'-'+index">
          <time>{{ time(segment.start_ms) }}</time><strong>{{ behaviorLabels[segment.kind]||segment.kind }}</strong>
          <p>{{ segment.detail || '查看关联课堂记录' }}</p>
          <button type="button" class="review-button no-print" @click="showEvidence(behaviorEvents(segment),(behaviorLabels[segment.kind]||'教学行为')+' · 原始证据')">查看 {{ segment.event_ids.length }} 条证据</button>
        </li>
      </ol>
      <p v-else class="review-caption">暂无足够的已记录事件来识别教学行为片段。</p>
    </section>
    <section v-if="transitions.length" class="review-panel" aria-labelledby="student-change-heading">
      <div class="report-section-title"><div><p class="review-eyebrow">SIMULATED STATE</p><h2 id="student-change-heading">模拟学生状态变化</h2></div><span>情境状态 · 可追溯教师证据</span></div>
      <p class="review-caption">状态只用于复盘虚拟学生如何响应本节教学，不代表真实儿童已掌握知识。</p>
      <ol class="behavior-list">
        <li v-for="transition in transitions" :key="transition.id">
          <time>{{ time(transition.at_ms) }}</time><strong>{{ studentNames[transition.data.student_id]||'虚拟学生' }}</strong>
          <p>{{ transition.data.after?.understanding || '模拟理解状态已更新' }}</p>
          <p>仍保留的误解：{{ transition.data.after?.misconceptions?.join('；') || '无记录' }}</p>
          <button type="button" class="review-button no-print" @click="showEvidence(view.events.filter(event=>transition.data.event_ids?.includes(event.id)),'状态变化 · 教师证据')">查看教师证据</button>
        </li>
      </ol>
    </section>
    <section v-if="view.hasReport && motion?.sample_count" class="review-panel report-motion">
      <div class="report-section-title"><div><p class="review-eyebrow">04 / OBSERVABILITY</p><h2><Focus2 aria-hidden="true" />先看证据质量，再谈教态</h2></div><span>动作摘要 · {{ motion.observed_samples }} 个可观察样本</span></div>
      <div class="modality-grid"><div v-for="(m,key) in motion.modalities" :key="key"><header><span>{{ modalityLabels[key] || key }}</span><b>{{ m.observed_samples }} / {{ m.total_samples }}</b></header><div class="modality-track" :aria-label="(modalityLabels[key]||key)+'可观察样本 '+m.observed_samples+' / '+m.total_samples"><i :key="ratio(m)" :style="{width:ratio(m)+'%'}" /></div><small>可观察样本 / 采样总数</small></div></div>
      <div class="mm-inline-summary">
        <div class="mm-summary-heading"><strong>MM‑TBA 动作分类</strong><span>样本数与占比 · 共 {{mmActionTotal}} 个分类样本</span></div>
        <div class="mm-action-chart" role="img" aria-label="MM-TBA 动作类别样本数量与比例">
          <div v-for="item in mmActionStats" :key="item.key" class="mm-action-row" :class="`is-${item.color}`">
            <div class="mm-action-label"><span>{{item.label}}</span><b>{{item.count}}</b><small>{{item.percent}}%</small></div>
            <div class="mm-action-track"><i :style="{width:item.percent+'%'}" /></div>
          </div>
        </div>
        <button v-if="mmEvents.length" type="button" class="review-button no-print" @click="showEvidence(mmEvents,'MM‑TBA 动作分类 · 录像时间点')">查看 {{mmEvents.length}} 个动作时间点</button>
        <span v-if="!mmActionTotal" class="review-caption">尚无分类结果；在下方“录像动作分析”运行 MM‑TBA 后，这里会显示三个类别及可回看的时间点。</span>
      </div>
      <p class="review-caption">采样可观察率不是教态得分，也不是整课时长占比。面部几何不用于推断情绪、性格或自信程度。</p>
      <details class="report-fold"><summary>查看动作线索与检测边界</summary>
        <p v-if="motion.status!=='observed'">动作证据不足，本节不形成非语言行为观察。</p>
        <article v-for="o in motion.observations" :key="o.code"><h3>{{ o.description }}</h3><p>{{ o.matched_samples }} / {{ o.observed_samples }} 个有效样本出现该线索；连续采样跨度 {{ (o.longest_observed_span_ms/1000).toFixed(1) }} 秒（非持续动作测量）。</p><p>启发式提示：{{ o.suggestion }}</p><p v-if="o.context_notice">{{o.context_notice}}</p><p v-for="c in o.context||[]" :key="c.event_id">#{{c.event_id}} · {{time(c.at_ms)}}：{{c.text}}</p><button class="review-button no-print" @click="showEvidence(view.events.filter(e=>o.event_ids?.includes(e.id)||o.context?.some(c=>c.event_id===e.id||c.playback_event_id===e.id)),o.description+' · 证据')">查看相关记录</button></article>
        <p v-for="note in motion.limitations" :key="note">{{ note }}</p>
      </details>
    </section>
    <section v-if="view.hasReport" class="review-panel" aria-labelledby="practice-heading">
      <div class="report-section-title"><div><p class="review-eyebrow">NEXT PRACTICE</p><h2 id="practice-heading"><Bulb aria-hidden="true" />带着目标再练一次</h2></div><span>同一情境 · 同一行为识别规则</span></div>
      <p class="review-caption">任务关联已保存的观察主题与课堂事件。复练只核对目标行为是否被记录，不把次数解释为教学质量或能力分数。</p>
      <p v-if="practiceError" class="review-inline-alert" role="alert">{{ practiceError }}</p>
      <button v-if="!plans.length && room.report_state==='completed'" type="button" class="review-button no-print" :disabled="generatingPractice" @click="generatePractice">{{ generatingPractice?'生成中…':'生成复练任务' }}</button>
      <ol v-if="plans.length" class="behavior-list">
        <li v-for="plan in plans" :key="plan.id">
          <strong>{{ plan.task_text }}</strong>
          <p>{{ plan.basis==='general'?'通用练习；本次报告没有足够证据指向特定练习主题。':'关联本节观察建议与原始课堂事件。' }}</p>
          <p>完成判据：在复练课堂中至少记录 {{ plan.criteria?.minimum_observed||1 }} 次目标行为（{{ behaviorLabels[plan.target_kind]||plan.target_kind }}）。</p>
          <button v-if="plan.source_event_ids?.length" type="button" class="review-button no-print" @click="showEvidence(view.events.filter(event=>plan.source_event_ids.includes(event.id)),'复练任务 · 来源证据')">查看来源证据</button>
          <router-link v-if="plan.status==='suggested'" class="review-button primary no-print" :to="{path:'/classroom',query:{practice:String(plan.id)}}">开始这项复练</router-link>
          <router-link v-if="plan.retest_session_id" class="review-button no-print" :to="{path:'/ai-review',query:{classroom:String(plan.retest_session_id)}}">查看复练课堂 #{{ plan.retest_session_id }}</router-link>
          <p v-if="plan.comparison">对照结果：{{ {observed:'已记录到目标行为',not_observed:'本次未观察到目标行为',insufficient:'证据不足，无法判断'}[plan.comparison.status]||'待核对' }}。{{ plan.comparison.notice||plan.comparison.reason }}</p>
        </li>
      </ol>
    </section>
    <section v-if="activePractice" class="review-panel" aria-labelledby="active-practice-heading">
      <div class="report-section-title"><div><p class="review-eyebrow">PRACTICE ATTEMPT</p><h2 id="active-practice-heading">本节的复练目标</h2></div><span>来源课堂 #{{ activePractice.source_session_id }}</span></div>
      <p>{{ activePractice.task_text }}</p>
      <p class="review-caption">判据：至少记录 {{ activePractice.criteria?.minimum_observed||1 }} 次“{{ behaviorLabels[activePractice.target_kind]||activePractice.target_kind }}”。这只核对行为是否出现，不把次数当作教学质量评分。</p>
      <p v-if="activePractice.comparison" class="review-caption">{{ {observed:'已记录到目标行为',not_observed:'未观察到目标行为',insufficient:'证据不足，无法判断'}[activePractice.comparison.status]||'待核对' }}：{{ activePractice.comparison.notice||activePractice.comparison.reason }}</p>
      <div class="kb-source-actions no-print">
        <router-link class="review-button" :to="{path:'/ai-review',query:{classroom:String(activePractice.source_session_id)}}">查看来源课堂</router-link>
        <button v-if="activePracticeEvidence.length" type="button" class="review-button" @click="showEvidence(activePracticeEvidence,'复练目标 · 本节证据')">查看本节 {{ activePracticeEvidence.length }} 条目标证据</button>
      </div>
    </section>
    <section v-if="view.hasReport" class="report-methodology review-panel">
      <h2><ShieldCheck aria-hidden="true" />方法、来源与边界</h2>
      <details class="report-fold"><summary>这份反馈如何形成</summary><p v-if="view.rubric">课堂事件与课程材料 → 按 LINK 12 项行为锚点评分 → 服务端核对证据引用并计算加权结果 → 本页关联录像时间点与课堂原文；教练建议作为评分解释和后续练习。</p><p v-else>课堂事实 → CLASS-Secondary 相关观察主题 → AI 整理反馈与练习 → 服务端核对引用 → 本页关联录像和课堂原文。</p><p>LINK 的 12 项评分锚点是操作性试评量规，尚未完成多评分者一致性、信度和效度验证；不用于教师排名或绩效判断。CLASS-Secondary 仅作观察框架参考，LINK 不是 CLASS 正式评分工具。</p><p>转写可能存在识别误差。建议结合原始录像复核；虚拟学生反馈只代表模拟情境，无真人学生证据时不评价真实学生学习成果。</p><p>报告生成：{{ formatReportDate(room.report.generated_at) }} · 模型标识：{{ room.report.model || '此历史报告未记录' }} · 当前展示版本：v{{ room.report_version || 1 }}</p><p>{{ room.report.notice }}</p></details>
      <details class="report-fold"><summary>教学依据与来源（{{ sources.length }}）</summary><p class="review-caption">以下为本次报告保存的检索资料，用于解释教学判断，不代表量表已获得科学验证。</p><article v-for="s in sources" :key="s.id"><h3>{{ s.title }}</h3><small>{{ s.type }} · {{ s.location }}</small><p>{{ s.text }}</p><a v-if="sourceLink(s)" :href="sourceLink(s)" target="_blank" rel="noopener noreferrer">查看原始来源 ↗</a><span v-else>{{ s.source }}</span></article><p v-if="!sources.length">本次报告未记录教学资料来源。</p></details>
    </section>
    <details v-if="room.report_state!=='running' && (room.report_state!=='insufficient' || room.report_readiness?.eligible)" class="review-panel report-correction no-print">
      <summary><Refresh aria-hidden="true" />补充证据 / 重新评课</summary>
      <div class="correction-form"><label for="report-objection">补充说明（可选，不会直接加分）</label><textarea id="report-objection" v-model="objection" maxlength="2000" rows="3" placeholder="例如：02:15 我已更正前面的表述，请结合该段重新核对。" /><button class="review-button" :disabled="busy" @click="regenerate">{{ busy?'请求中…':view.hasReport?'重新评课':room.report_state==='failed'?'重试生成':'生成报告' }}</button><small>仅主动确认后调用 AI，会消耗授课额度。成功后更新报告。</small></div>
    </details>
      <section v-if="missingReadiness.length" class="review-panel report-data-gaps" aria-label="本次材料缺项说明">
        <h3>本次材料缺项说明</h3>
        <p>报告已生成。以下项目缺少相应材料，本次以文字说明代替判断；其他有依据的内容照常反馈。</p>
        <ul><li v-for="item in missingReadiness" :key="item.key"><strong>{{ item.label }}：</strong>{{ item.reason }}补充相关课堂记录后，可再生成完整反馈。</li></ul>
      </section>
    </div>
    <footer class="report-footer">LINK · 每一份判断，都应回到课堂本身。<span>教师自主复核 · AI 辅助成长</span></footer>
    <ClassroomDialog v-model="drawerOpen" :title="drawerTitle">
      <ClassroomReplay v-if="drawerOpen" :room="room" :event="playbackEvent" />
      <div class="report-evidence-drawer"><p class="review-caption">本节课堂原始记录 · {{ evidence.length }} 条</p><label class="evidence-search">查找证据<input v-model="filter" type="search" placeholder="关键词、事件编号或时间" /></label>
        <ol><li v-for="e in filtered" :key="e.id" :id="'review-evidence-'+e.id"><header><span>{{ eventLabel(e) }}</span><button class="review-button" :aria-label="'回放 '+time(e.at_ms)+' 的课堂证据'" @click="playbackEvent=e"><time>{{ time(e.at_ms) }}</time></button><small>#{{ e.id }}</small></header><p class="evidence-main-text">{{ eventText(e) }}</p><section v-if="e.type==='transcript'" class="evidence-explanation"><strong>教学话语候选分类</strong><div v-if="e.data.teaching_speech?.labels?.length"><p v-for="label in e.data.teaching_speech.labels" :key="label.key"><b>{{ label.label }}</b><span v-if="label.cues?.length"> · 匹配线索：{{ label.cues.join('、') }}</span></p></div><p v-else>当前原话未匹配到已配置的话语类型。</p><small>{{ e.data.teaching_speech?.notice || '此历史记录没有话语分类数据。' }}</small><div class="evidence-explanation"><strong>声音表达线索</strong><p>{{ e.data.voice_cues?.cue || '此历史记录没有本机声学特征。' }}</p><small>{{ e.data.voice_cues?.notice || '声音线索与文字含义分开保存；不据此判断正面或负面情绪。' }}</small></div></section><div class="evidence-explanation"><strong>这条证据说明</strong><p>{{ evidenceExplanation(e) }}</p><div class="evidence-facts"><span>课堂时间 {{ time(e.at_ms) }}</span><span>事件类型 {{ eventLabel(e) }}</span><span v-if="e.data?.student_id">对象 {{ e.data.student_id }}</span></div></div><button v-if="e.type==='vision'" class="review-button" @click="showImage(e)"><Photo aria-hidden="true" />查看课堂截图</button></li></ol>
        <p v-if="!filtered.length">没有匹配的记录。</p>
      </div>
    </ClassroomDialog>
    <ClassroomDialog v-model="imageOpen" title="课堂截图证据"><p v-if="imageLoading" role="status">正在读取截图…</p><p v-if="imageError" role="alert">{{ imageError }}</p><img v-if="image" :src="image" alt="此课堂时间点的分析截图" class="report-evidence-image" /></ClassroomDialog>
    <ClassroomDialog v-model="kbOpen" title="知识库依据原文">
      <p v-if="kbLoading" role="status">正在加载切片…</p>
      <p v-if="kbError" role="alert">{{ kbError }}</p>
      <article v-if="kbChunk" class="kb-chunk-view">
        <header><strong>{{ kbDocument?.title }}</strong><small>{{ kbChunk.section }} · #{{ kbChunk.id }}</small></header>
        <pre>{{ kbChunk.text }}</pre>
        <button type="button" class="review-button" :disabled="!kbEvidence.length" @click="jumpToEvidence(kbEvidence)">关联到本节课堂事件</button>
      </article>
    </ClassroomDialog>
  </article>
</template>

<style scoped>
.kb-source-actions{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.35rem;}
.kb-chunk-view pre{white-space:pre-wrap;font-size:.85rem;max-height:40vh;overflow:auto;}
</style>
