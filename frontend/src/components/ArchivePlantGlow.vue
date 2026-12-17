<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, Droplet, Leaf, Plant2, X } from '@vicons/tabler'
import { useAuthStore } from '../stores/auth.js'
import { api } from '../services/api.js'
import { growthLessons, plantLessonAction, plantPlacement, readPlantCare, recordPlantCare } from '../services/archivePlant.js'
import { musicPanel } from '../services/studioMusic.js'
import ArchivePlantPour from './ArchivePlantPour.vue'

const props = defineProps({
  sceneElement: Object,
  completedLessons: { type: Array, default: () => [] },
  lessonsLoaded: Boolean,
  historyError: String,
  papersVisible: Boolean,
})
const auth = useAuthStore()
const owner = computed(() => auth.user?.id)
const background = computed(() => props.papersVisible ? '/assets/growth-archive-desk-scene.webp' : '/assets/archive-cover-scene.webp')
const root = ref(null)
const trigger = ref(null)
const placement = ref(plantPlacement(0, 0))
const open = ref(false)
const action = ref('')
const status = ref('')
const care = ref({})
const plans = ref([])
const error = ref('')
const selected = ref(0)
const lessons = computed(() => growthLessons(props.completedLessons))
const lesson = computed(() => lessons.value[selected.value])
const state = computed(() => plantLessonAction(lesson.value, plans.value))
const count = computed(() => lessons.value.filter(item => care.value[item.session_id]).length)
const storageKey = computed(() => 'link.archive.plant-care.v2.' + owner.value)
const careLabel = { water: '已浇水', fertilizer: '已施肥', both: '已浇水施肥' }
const sceneStyle = computed(() => {
  const { left, top, scale } = placement.value
  return {
    '--art-left': left + 'px', '--art-top': top + 'px',
    '--art-width': scale * 1672 + 'px', '--art-height': scale * 941 + 'px',
    '--plant-width': scale * 460 + 'px', '--plant-height': scale * 394 + 'px',
    '--journal-left': Math.max(14, left + 28 * scale) + 'px',
  }
})

watch([storageKey, lessons, () => props.lessonsLoaded], () => {
  selected.value = 0
  action.value = ''
  status.value = ''
  care.value = {}
  if (owner.value && props.lessonsLoaded && lessons.value.length) {
    try { care.value = readPlantCare(localStorage, storageKey.value, lessons.value) } catch {}
  }
}, { immediate: true })

// Fetch only on opening a conventional classroom entry, with no extra writes or AI calls.
let planRequest
let loadedPlanOwner
watch([owner, open, lesson], async ([id, visible, current], [previous]) => {
  if (id !== previous) {
    planRequest?.abort()
    plans.value = []
    loadedPlanOwner = null
    error.value = ''
  }
  if (!id || !visible || !current || current.assessment_track || current.study_attempt ||
      current.study_stage || current.report_state !== 'completed' || loadedPlanOwner === id) return
  planRequest?.abort()
  const request = planRequest = new AbortController()
  error.value = ''
  try {
    const { data } = await api.get('/classroom/practice-plans', {
      signal: request.signal, skipBusy: true, timeout: 10000,
    })
    if (request.signal.aborted) return
    plans.value = Array.isArray(data.items) ? data.items : []
    loadedPlanOwner = id
  } catch {
    if (!request.signal.aborted) error.value = '复练任务暂时无法读取'
  }
})

let closeTimer, observer, warmed = false
function show() {
  clearTimeout(closeTimer)
  open.value = true
  if (!warmed) {
    warmed = true
    for (const name of ['watering-can', 'fertilizer']) {
      const art = new Image()
      art.src = '/assets/desk/archive-' + name + '.png'
    }
  }
}
function close(returnFocus = false) {
  clearTimeout(closeTimer)
  if (returnFocus) trigger.value?.focus({ preventScroll: true })
  open.value = false
  status.value = ''
  action.value = ''
}
function deferClose(event) {
  if (event.pointerType === 'touch' || !open.value) return
  clearTimeout(closeTimer)
  closeTimer = setTimeout(() => {
    if (!action.value && !root.value?.querySelector(':focus-visible')) close()
  }, 390)
}
function outside(event) {
  if (open.value && !root.value?.contains(event.target)) close()
}
function changeEntry(step) {
  if (action.value) return
  status.value = ''
  selected.value = (selected.value + step + lessons.value.length) % lessons.value.length
}
function tend(kind) {
  if (action.value) return
  show()
  status.value = ''
  action.value = kind
}
function finish() {
  const kind = action.value
  if (!kind) return
  action.value = ''
  status.value = kind === 'water' ? '浇水完成' : '施肥完成'
  const id = lesson.value?.session_id
  const next = recordPlantCare(care.value[id], kind)
  if (owner.value && props.lessonsLoaded && id && care.value[id] !== next) {
    care.value = { ...care.value, [id]: next }
    try {
      localStorage.setItem(storageKey.value, JSON.stringify(care.value))
      status.value += ' · 本课已养护'
    } catch { status.value += ' · 本次有效' }
  }
  if (!root.value?.matches(':hover, :focus-within')) deferClose({})
}

function place() {
  const scene = props.sceneElement
  if (scene) placement.value = plantPlacement(scene.clientWidth, scene.clientHeight)
}
watch(() => props.sceneElement, scene => {
  observer?.disconnect()
  if (scene) observer?.observe(scene)
  place()
})
onMounted(() => {
  observer = new ResizeObserver(place)
  if (props.sceneElement) observer.observe(props.sceneElement)
  place()
  document.addEventListener('pointerdown', outside, true)
})
onBeforeUnmount(() => {
  observer?.disconnect()
  clearTimeout(closeTimer)
  planRequest?.abort()
  document.removeEventListener('pointerdown', outside, true)
})
</script>

<template>
  <svg class="archive-plant-glow" :style="sceneStyle" viewBox="0 0 1672 941" role="group" aria-label="档案袋场景互动">
    <g class="speaker-hotspot" role="button" tabindex="0" aria-label="小音箱，设置背景音乐" aria-haspopup="dialog"
       @click="musicPanel=true" @keydown.enter.prevent="musicPanel=true" @keydown.space.prevent="musicPanel=true">
      <title>背景音乐</title>
      <path d="M1248 28 Q1250 23 1258 24 L1309 20 L1387 42 Q1395 45 1394 53 L1387 207 Q1387 215 1380 217 L1310 227 L1228 198 Q1220 195 1221 185 L1225 171 L1248 165 Z"/>
    </g>
  </svg>
  <div ref="root" class="archive-plant-interaction" :style="sceneStyle"
       :class="{compact:placement.compact}" @keydown.esc.stop="close(true)"
       @pointerleave="deferClose" @focusout="event => { if (!root.contains(event.relatedTarget)) close() }">
    <button ref="trigger" type="button" class="archive-plant-hitbox"
            :aria-expanded="open" aria-label="打开盆栽照料菜单" :aria-controls="open ? 'plant-notes' : undefined"
            @pointerenter="event => { if (event.pointerType !== 'touch' && !placement.compact) show() }"
            @focus="event => { if (event.target.matches(':focus-visible')) show() }" @click="show">
      <Plant2 v-if="placement.compact" aria-hidden="true" />
    </button>
    <section v-if="open" id="plant-notes" class="plant-notes" aria-label="盆栽照料与训练手记" @pointerenter="show">
      <div class="plant-stage">
        <ArchivePlantPour v-if="action" :action="action" :background="placement.compact ? '/assets/archive-cover-scene.webp' : background" @finish="finish"/>
        <div class="archive-plant-care-actions" role="group" aria-label="盆栽照料">
          <button type="button" class="archive-care-bubble archive-care-bubble--water" aria-label="浇水"
                  :aria-disabled="!!action" @click.stop="tend('water')">
            <Droplet aria-hidden="true"/><span>浇水</span>
          </button>
          <button type="button" class="archive-care-bubble archive-care-bubble--fertilizer" aria-label="施肥"
                  :aria-disabled="!!action" @click.stop="tend('fertilizer')">
            <Leaf aria-hidden="true"/><span>施肥</span>
          </button>
        </div>
      </div>
      <div class="plant-journal">
        <header>
          <Plant2 aria-hidden="true"/><strong>成长手记</strong>
          <span role="status">{{ action ? (action === 'water' ? '浇水中…' : '施肥中…') : status ||
            (lessons.length ? '已养护 ' + count + ' / ' + lessons.length + ' 课' : '') }}</span>
          <button type="button" aria-label="关闭成长手记" @click="close(true)"><X aria-hidden="true"/></button>
        </header>
        <p v-if="historyError" role="alert">{{ historyError }}</p>
        <p v-else-if="!lessonsLoaded">读取课堂记录中…</p>
        <template v-else>
          <template v-if="lesson">
            <div class="plant-lesson">
              <span>{{ lesson.created_at?.slice(5,10).replace('-', '/') }} · 课堂 #{{ lesson.session_id }}</span>
              <span v-if="care[lesson.session_id]" class="tended">{{ careLabel[care[lesson.session_id]] }}</span>
              <template v-if="lessons.length > 1">
                <button type="button" aria-label="上一条课堂" :aria-disabled="!!action" @click="changeEntry(-1)"><ChevronLeft aria-hidden="true"/></button>
                <button type="button" aria-label="下一条课堂" :aria-disabled="!!action" @click="changeEntry(1)"><ChevronRight aria-hidden="true"/></button>
              </template>
            </div>
            <strong class="plant-topic" :title="lesson.topic">{{ lesson.topic || '模拟课堂' }}</strong>
            <p v-if="state.suggestion" class="plant-tip" :title="state.suggestion">{{ state.suggestion }}</p>
            <p v-else-if="error && !lesson.assessment_track && !lesson.study_attempt">{{ error }}</p>
          </template>
          <p v-else>完成第一节课，就能在这里养护、复盘和再练。</p>
          <footer>
            <router-link v-if="state.report" :to="state.report.to">{{ state.report.label }}</router-link>
            <router-link v-if="state.next" :to="state.next.to">{{ state.next.label }}</router-link>
          </footer>
        </template>
      </div>
    </section>
  </div>
</template>

<style scoped>
.archive-plant-glow, .archive-plant-interaction {
  position:absolute; z-index:8; pointer-events:none;
}
.archive-plant-glow {
  left:var(--art-left); top:var(--art-top);
  width:var(--art-width); height:var(--art-height); overflow:visible;
}
.speaker-hotspot {pointer-events:all;cursor:pointer;outline:none}
.speaker-hotspot path {fill:#ffe9ba12;stroke:#ffe0a7;stroke-width:2;vector-effect:non-scaling-stroke;filter:drop-shadow(0 1px 2px #493626);transition:fill .2s}
.speaker-hotspot:is(:hover,:focus-visible) path {fill:#ffdca34a;stroke:#fff6da;stroke-width:3}
.archive-plant-interaction {
  inset:0;
  --paper:#fff6e7f7;
  --ink:#422e27;
  --muted:#765a46;
  --line:#cba77d88;
  --accent:#3d6855;
}
:global(html[data-ui-theme=academy] .archive-plant-interaction) {
  --paper:#f8fbfff7; --ink:#233946; --muted:#425b73;
  --line:#9ab4cb88; --accent:#2c5c7e;
}
.archive-plant-interaction button {
  display:grid; place-content:center; justify-items:center; cursor:pointer;
  padding:0; border:0; background:none; font:inherit; color:inherit;
}
.plant-journal svg {width:17px;height:17px}
.archive-plant-interaction .archive-plant-hitbox,.plant-stage {
  position:absolute;
  left:var(--art-left);top:var(--art-top);
  width:var(--plant-width);height:var(--plant-height);
}
.archive-plant-interaction .archive-plant-hitbox {
  pointer-events:auto; border-radius:25%; outline-offset:-6px;
}
.archive-plant-hitbox:focus-visible {outline:3px solid #fff7d2; box-shadow:inset 0 0 0 6px #18392d}
.archive-plant-care-actions {position:absolute;left:69%;top:46%;display:flex;gap:5px;align-items:flex-start;pointer-events:auto}
.archive-plant-interaction .archive-care-bubble {
  position:relative; width:52px; height:52px; border-radius:50%;
  background:linear-gradient(145deg,#fff,var(--paper) 75%); color:var(--ink);
  box-shadow:0 5px 13px #2c1b0c55,inset 0 1px 3px #fffc;
  border:1px solid #fff8; font-size:12px; line-height:1.2; font-weight:650;
  animation:plant-bubble .29s cubic-bezier(.2,.75,.26,1.27) backwards;
  transition:transform .18s,box-shadow .2s;
}
.archive-care-bubble::before {
  content:''; position:absolute; right:104%; top:60%; width:8px; height:8px;
  background:var(--paper); border-radius:50%; box-shadow:-9px 6px 0 -2px var(--paper)
}
.archive-care-bubble svg {width:21px;height:21px;margin-bottom:1px}
.archive-care-bubble--water svg {color:#26738b;fill:#76cada6b}
.archive-plant-interaction .archive-care-bubble--fertilizer {margin-top:40px;animation-delay:60ms}
.archive-care-bubble--fertilizer svg {color:#407150;fill:#9bc05e55}
.archive-care-bubble:not([aria-disabled=true]):is(:hover,:focus-visible) {
  transform:translateY(-3px) scale(1.06); box-shadow:0 8px 20px #43200852,0 0 0 3px #fff9;
}
.archive-plant-interaction button[aria-disabled=true] {opacity:.75;cursor:wait}
.plant-journal {
  position:absolute; top:calc(var(--art-top) + var(--plant-height) + 4px);
  left:var(--journal-left); width:clamp(278px,21vw,320px); padding:10px 15px 13px;
  font-size:13px; line-height:1.5; pointer-events:auto; box-sizing:border-box;
  background:var(--paper); color:var(--ink); border:1px solid #fff9;
  border-radius:14px 14px 14px 4px; box-shadow:0 6px 22px #261a1540;
  animation:plant-notes-in .23s ease-out;
}
.plant-journal header,.plant-lesson,.plant-journal footer {display:flex;align-items:center;gap:5px}
.plant-journal header {padding-bottom:5px;border-bottom:1px solid var(--line)}
.plant-journal header strong {font-size:15px}
.plant-journal header > svg,.plant-lesson .tended {color:var(--accent)}
.plant-journal header span {margin-left:auto}
.plant-journal header span, .plant-lesson {font-size:12px; color:var(--muted)}
.plant-journal .plant-lesson {margin-top:5px}
.plant-lesson span:first-child {margin-right:auto}
.plant-journal button {border-radius:8px; width:28px; height:28px}
.plant-journal button:is(:hover,:focus-visible) {background:var(--line)}
.plant-topic {display:block; font-size:16px; text-overflow:ellipsis; overflow:hidden; white-space:nowrap}
.plant-journal p {margin:6px 0; color:var(--muted)}
.plant-tip {display:-webkit-box; -webkit-box-orient:vertical; -webkit-line-clamp:2; overflow:hidden; overflow-wrap:anywhere}
.plant-journal footer {margin-top:10px;gap:9px}
.plant-journal footer a {
  color:var(--ink); text-decoration:none; flex:1; border:1px solid var(--line);
  padding:6px 4px; border-radius:8px; font-weight:600; text-align:center;
}
.plant-journal footer a:last-child {background:var(--accent); color:white; border-color:transparent}
.plant-journal footer a:is(:hover,:focus-visible) {box-shadow:0 2px 9px #2f231533; text-decoration:underline}
.plant-notes :is(a,button):focus-visible {outline:2px solid #1c6a99;outline-offset:2px}

/* On narrow screens cover-cropping moves the physical plant out of the viewport. */
.compact .archive-plant-hitbox {
  left:14px; top:72px; width:46px; height:46px; border-radius:50%;
  background:var(--paper); box-shadow:0 4px 12px #210e1433; color:var(--accent)
}
.compact .archive-plant-hitbox svg {width:26px;height:26px}
.compact .plant-notes {
  position:absolute; top:64px; left:14px; width:min(290px,100% - 28px);
  max-height:calc(100% - 76px); overflow:auto; overscroll-behavior:contain;
  background:var(--paper); border-radius:14px; box-shadow:0 7px 30px #20172566;
  pointer-events:auto; animation:plant-notes-in .22s ease-out;
}
.compact .plant-stage {
  position:relative; left:0; top:0; width:100%; height:auto; aspect-ratio:460/394;
  background:url('/assets/archive-cover-scene.webp') left top / 363.48% auto;
}
.compact .archive-plant-care-actions {left:auto;right:9px;top:48%}
.compact .plant-journal {
  position:static; width:100%; background:var(--paper); box-shadow:none; border:none;
  border-radius:0; animation:none;
}
@keyframes plant-bubble {from{opacity:0;transform:translate(-6px,5px) scale(.7)}}
@keyframes plant-notes-in {from{opacity:0;transform:translateY(-6px)}}
@media (prefers-reduced-motion:reduce) {
  .archive-plant-interaction * {animation:none!important;transition:none!important}
}
:global(html[data-link-motion=quiet] .archive-plant-interaction *) {animation:none!important;transition:none!important}
</style>
