<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { ArrowLeft, ArrowRight, ChartBar, Check, Download, Paperclip, Pencil, PlayerPlay, Plus, VideoPlus, X } from '@vicons/tabler'
import { api } from '../services/api'
import { inServiceCriteria as criteria, trackStatuses, levels, grades, emptyNote, hasNote, noteProblem,
  evidenceTime, reviewItems, recordingSignature, draftVersion, readReviewDraft } from '../services/inServiceReview.js'
import { readMaterial } from '../services/reviewMaterial.js'
import TrackFeedback from './TrackFeedback.vue'

const emit = defineEmits(['back'])
const props = defineProps({ lesson:Object })
const grade = ref(grades.includes(props.lesson?.grade) ? props.lesson.grade : grades[0])
const topic = ref(props.lesson?.topic ?? ''), goal = ref(props.lesson?.lesson_goal ?? ''), complete = ref(false)
const video = ref(null), media = ref(null), duration = ref(0), mediaError = ref('')
const videoFile = ref(null), draftFile = ref(null), auxFile = ref(null)
const index = ref(0), busy = ref(false), problem = ref(''), report = ref(null)
const material = ref(null), materialError = ref(''), importing = ref(false)
const newNotes = () => Object.fromEntries(criteria.map(({key})=>[key,emptyNote()]))
const notes = ref(newNotes())
const current = computed(()=>criteria[index.value])
const active = computed(()=>notes.value[current.value.key])
const count = computed(()=>Object.values(notes.value).filter(hasNote).length)
const editing = computed(()=>!report.value && !busy.value && !importing.value)
const validMedia = computed(()=>duration.value > 0 && !mediaError.value)
const confirmDiscard = () => !count.value || window.confirm('继续将替换当前标注。若要保留进度，请先下载标注文件。')
let controller, materialId = 0
function release(asset) { if (asset?.url) URL.revokeObjectURL(asset.url) }
function leaveReview() {
  return !count.value || window.confirm('本页不会自动保存，请确认已下载需要的标注。确定离开复盘吗？')
}
function confirmUnload(e) { e.preventDefault(); e.returnValue='' }
watch(count, value=>{
  if (value) window.addEventListener('beforeunload', confirmUnload)
  else window.removeEventListener('beforeunload', confirmUnload)
})
onBeforeRouteLeave(leaveReview)
onBeforeUnmount(()=>{
  window.removeEventListener('beforeunload', confirmUnload)
  controller?.abort()
  materialId++
  release(media.value)
  release(material.value)
})
function back() {
  if (!leaveReview()) return
  emit('back')
}
function select(i) { index.value = i; problem.value = '' }
function takeFile(e) {
  const file = e.target.files[0]
  e.target.value = ''
  return file
}
function loadVideo(e) {
  const file = takeFile(e)
  if (!file || busy.value || (media.value && !confirmDiscard())) return
  release(media.value)
  if (media.value) {
    clearMaterial()
    notes.value = newNotes()
  }
  media.value = {url:URL.createObjectURL(file), name:file.name, signature:recordingSignature(file).catch(()=>'')}
  duration.value = 0
  complete.value = false
  report.value = null
  mediaError.value = ''
  select(0)
}
function setDuration(e) {
  const el = e.target
  if (el !== video.value || !el.videoWidth || !Number.isFinite(el.duration) || el.duration <= 0) return
  duration.value = Math.round(el.duration * 1000)
  mediaError.value = duration.value > 14400000 ? '录像超过四小时。' : ''
}
function metadata(e) {
  const el = e.target
  if (!el.videoWidth) { mediaError.value = '未检测到视频画面，请选择课堂录像。'; return }
  if (el.duration === Infinity) {
    // Some MediaRecorder WebMs have no duration header. Probe their final frame once.
    el.addEventListener('seeked',()=>{ setDuration(e); el.currentTime=0 },{once:true})
    el.currentTime = 1e9
  } else setDuration(e)
}
function seek(ms) {
  if (!validMedia.value || !video.value) return
  video.value.pause()
  video.value.currentTime = ms/1000
  video.value.scrollIntoView({block:'nearest'})
}
function mark() {
  if (!validMedia.value || active.value.evidence.length >= 5) return
  video.value.pause()
  const start_ms = Math.max(0,Math.min(duration.value-1,Math.floor(video.value.currentTime*1000)))
  active.value.evidence.push({start_ms,fact:''})
  problem.value=''
  nextTick(()=>document.getElementById('ir-fact-'+(active.value.evidence.length-1))?.focus())
}
function clearMaterial() {
  materialId++
  release(material.value)
  material.value=null
  materialError.value=''
}
async function loadMaterial(e) {
  const file = takeFile(e)
  if (!file) return
  clearMaterial()
  const id = materialId
  try {
    const data = await readMaterial(file)
    if (id !== materialId) { release(data); return }
    material.value = {name:file.name,...data}
  } catch (err) {
    if (id === materialId) materialError.value = err.message || '材料读取失败。'
  }
}
function payload() {
  return { assessment_track:'in_service_lesson',rubric_version:'in-service-math-v0.2',simulated:false,
    grade:grade.value, topic:topic.value.trim(), lesson_goal:goal.value.trim(),
    duration_ms:duration.value, complete_recording:complete.value, items:reviewItems(notes.value) }
}
async function submit() {
  if (!validMedia.value || !editing.value) return
  if (!topic.value.trim() || !goal.value.trim()) { problem.value='请填写课题与本节课的教学目标。'; return }
  if (!complete.value) { problem.value='请确认这是完整的真实课堂录像。'; return }
  for (const [i,item] of criteria.entries()) {
    const note=notes.value[item.key]
    if (!hasNote(note)) continue
    const err=noteProblem(note,duration.value)
    if (err) { select(i); problem.value=item.label+' · '+err; return }
  }
  video.value.pause()
  problem.value=''
  busy.value=true
  controller=new AbortController()
  try {
    const {data}=await api.post('/classroom/in-service/review',payload(),{timeout:20000,signal:controller.signal,skipBusy:true})
    if (data?.assessment_track !== 'in_service_lesson' || data.simulated !== false || !Array.isArray(data.items)) {
      problem.value='试评结果格式异常，请保留标注并重试。'
      return
    }
    report.value=data
  } catch (err) {
    problem.value=err.response?.data?.message || '暂时无法生成试评，请下载标注后重试。'
  } finally { busy.value=false }
}
async function download() {
  const data={format:draftVersion,...payload(),
    report:report.value,recording_signature:await media.value.signature}
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  const a=document.createElement('a')
  a.href=url
  a.download='LINK-职后整课'+(data.report?'试评':'标注')+'-'+Date.now()+'.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
async function restore(e) {
  const file=takeFile(e)
  if (!file || !media.value || !confirmDiscard()) return
  if (file.size>1024*1024) { problem.value='标注文件超过 1 MB。'; return }
  importing.value=true
  const activeMedia=media.value
  try {
    const draft=readReviewDraft(JSON.parse(await file.text()),duration.value,await activeMedia.signature)
    if (activeMedia !== media.value) return
    notes.value=draft.notes
    grade.value=draft.grade
    topic.value=draft.topic
    goal.value=draft.lesson_goal
    complete.value=false
    report.value=null
    select(0)
  } catch (err) { problem.value=err instanceof SyntaxError ? '无法读取 JSON 标注文件。' : err.message }
  finally { importing.value=false }
}
</script>

<template>
  <section class="ir" aria-label="职后教师优质课人工试评">
    <div class="ir-bar">
      <button type="button" @click="back"><ArrowLeft/>返回课前准备</button>
      <div><strong>职后教师优质课</strong> · 真实整课复盘</div>
      <div class="ir-tools" v-if="validMedia">
        <input ref="draftFile" type="file" accept=".json" hidden @change="restore"/>
        <button v-if="!report" type="button" @click="draftFile.click()" :disabled="busy||importing">读取标注</button>
        <button type="button" @click="download" :disabled="busy||importing"><Download/>{{ report?'下载试评与标注':'下载标注' }}</button>
      </div>
    </div>
    <div class="ir-layout">
      <section class="ir-side">
        <input ref="videoFile" type="file" hidden accept="video/*" @change="loadVideo"/>
        <button v-if="!media" class="ir-upload" type="button" @click="videoFile.click()">
          <VideoPlus/><strong>选择完整课堂录像</strong>
          <span>初中数学 · 首轮建议七至八年级，约 40 分钟</span>
          <small>录像与辅助材料仅在本机打开</small>
        </button>
        <template v-else>
          <video ref="video" :key="media.url" :src="media.url" controls playsinline preload="metadata"
            @loadedmetadata="metadata" @durationchange="setDuration" @error="mediaError='无法播放该录像，请更换浏览器支持的视频格式。'"/>
          <div class="ir-line ir-video-bar">
            <small>{{ media.name }}<template v-if="!mediaError"> · {{ duration?evidenceTime(duration):'读取时长中' }}</template></small>
            <button type="button" @click="videoFile.click()" :disabled="busy||importing">更换录像</button>
          </div>
          <button type="button" class="ir-nearby" v-if="validMedia && editing" @click="mark" :disabled="active.evidence.length>=5">
            <Plus/>标记当前时间 · {{ current.short }}
          </button>
          <p class="ir-warning" v-if="mediaError" role="alert">{{ mediaError }}</p>
        </template>
        <fieldset :disabled="!editing||importing" class="ir-meta" v-if="!report">
          <div class="ir-pair">
            <label>年级<select v-model="grade"><option v-for="g in grades" :key="g">{{ g }}</option></select></label>
            <label>数学课题<input v-model="topic" maxlength="128" placeholder="例如 一元一次方程"/></label>
          </div>
          <label>教学目标<textarea v-model="goal" rows="2" maxlength="500" placeholder="本节课希望学生能解释或完成什么？"/></label>
          <label class="ir-check"><input type="checkbox" v-model="complete" :disabled="!validMedia"/>已核对这是完整的真实课堂录像，未使用模拟学生。</label>
        </fieldset>
        <details v-if="lesson?.lesson_plan" class="ir-material">
          <summary>对照已导入的教案</summary>
          <p style="white-space:pre-wrap;overflow-wrap:anywhere">{{lesson.lesson_plan}}</p>
        </details>
        <div class="ir-material">
          <input ref="auxFile" type="file" hidden accept=".docx,.pptx,.pdf,.txt,.md,.png,.jpg,.jpeg,.webp" @change="loadMaterial"/>
          <button type="button" @click="auxFile.click()"><Paperclip/>{{ material?'更换辅助材料':'核对教案、课件或学生作品' }}</button>
          <p role="alert" class="ir-warning" v-if="materialError">{{ materialError }}</p>
          <template v-if="material">
            <div class="ir-line"><small>{{ material.name }}</small><button type="button" @click="clearMaterial" aria-label="关闭材料"><X/></button></div>
            <img v-if="material.kind==='image'" :src="material.url" alt="辅助材料"/>
            <object v-else-if="material.kind==='pdf'" :data="material.url" type="application/pdf" aria-label="辅助材料">当前浏览器不支持 PDF 预览。</object>
            <pre v-else>{{ material.text }}</pre>
            <small>材料仅供核对{{ material.kind==='text'?'，仅预览前 5 万字':'' }}。评分需依据录像中实际发生的行为。</small>
          </template>
        </div>
      </section>
      <section v-if="report" class="ir-results">
        <button type="button" @click="report=null"><Pencil/>回到标注</button>
        <TrackFeedback :report="report" :seekable="validMedia" @seek="seek"/>
      </section>
      <fieldset v-else class="ir-panel" :disabled="busy||importing">
        <div class="ir-line"><h2>八项人工标注</h2><small>试行 v0.2 · 已记录 {{ count }}/8</small></div>
        <div v-for="(domain,row) in ['通用课堂质量 40%','数学学科质量 60%']" :key="domain" class="ir-domain">
          <small>{{ domain }}</small>
          <div>
            <button v-for="(item,j) in criteria.slice(row*4,row*4+4)" type="button" :key="item.key" :title="item.label"
              :aria-pressed="index===row*4+j" @click="select(row*4+j)">
              <Check v-if="hasNote(notes[item.key])&&!noteProblem(notes[item.key],duration)"/>{{ item.short }}
            </button>
          </div>
        </div>
        <div class="ir-line ir-title"><h3>{{ index+1 }}　{{ current.label }}</h3><b>{{ current.weight }}%</b></div>
        <details class="ir-anchors">
          <summary>查看四级行为标准</summary>
          <p v-for="(anchor,i) in current.anchors" :key="i">{{ i+1 }} 级 · {{ anchor }}</p>
        </details>
        <div class="ir-line">
          <label>评价状态
            <select v-model="active.status" @change="active.level=null">
              <option value="">尚未标注</option>
              <option v-for="(s,k) in trackStatuses" :key="k" :value="k">{{ k==='scored'?'可评分':s }}</option>
            </select>
          </label>
          <button type="button" @click="mark" :disabled="!validMedia||active.evidence.length>=5"><Plus/>标记当前时间</button>
        </div>
        <small v-if="active.evidence.length>=5">本项已有 5 条标记。删除旧标记后可选择新的时间点。</small>
        <div class="ir-levels" v-if="active.status==='scored'">
          <button v-for="(s,i) in levels" :key="s" type="button" :aria-pressed="active.level===i+1" :title="current.anchors[i]" @click="active.level=i+1">{{ i+1 }} 级<small>{{ s }}</small></button>
        </div>
        <p v-if="active.level" class="ir-hint">{{ current.anchors[active.level-1] }}</p>
        <div v-for="(e,n) in active.evidence" class="ir-evidence" :key="n">
          <button type="button" @click="seek(e.start_ms)"><PlayerPlay/>{{ evidenceTime(e.start_ms) }}</button>
          <textarea v-model="e.fact" :id="'ir-fact-'+n" :aria-label="'课堂事实 '+(n+1)" rows="2" maxlength="500" placeholder="教师或学生当时说了什么、做了什么？"></textarea>
          <button type="button" @click="active.evidence.splice(n,1)" aria-label="移除时间标记"><X/></button>
        </div>
        <label>{{ active.status && active.status!=='scored'?'暂不评分的原因':'判分理由与证据局限' }}
          <textarea v-model="active.rationale" rows="2" maxlength="500" placeholder="结合课堂事实说明判断依据，缺少材料时指出影响。"/>
        </label>
        <label>改进建议（可选）<input v-model="active.next_step" maxlength="500" placeholder="依据已标记的行为，下一次可以怎样调整？"/></label>
        <small>仅提交课程信息和标注，请隐去学生姓名。缺项不计零分，覆盖率达 70% 才显示试行总分。离开前请下载标注。</small>
        <p v-if="problem" role="alert" class="ir-warning">{{ problem }}</p>
        <div class="ir-line ir-actions">
          <button type="button" @click="select((index+1)%8)">{{ index===7?'回到首项':'下一项' }}<ArrowRight/></button>
          <button class="ir-submit" type="button" @click="submit" :disabled="!validMedia"><ChartBar/>{{ busy?'计算中…':'生成试评' }}</button>
        </div>
      </fieldset>
    </div>
  </section>
</template>

<style scoped src="./in-service-review.css"></style>
