<template>
  <div class="page-dashboard" :aria-busy="dashboardStatus === 'loading'">
    <TagWall :key="auth.user?.id" :owner="auth.user?.id" :greeting="greeting.title || greeting.periodZh + '，' + greeting.name" :weekly="weekly" :course="continueTraining" :feedback="aiFeedback" :growth="growthTrajectory" :entries="availableEntries" :status="dashboardStatus" @panel="openPanel" @resume="resumeTraining" @retry="loadDashboard" />
    <dialog ref="journalDialog" class="wall-review" :data-panel="panel" aria-labelledby="wall-review-title"
      @close="panel = null" @click.self="journalDialog.close()">
      <div class="wall-review__page">
        <header>
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path v-if="panel==='weekly'" d="M6 3h13v18H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM4 18q0-2 2-2h13M9 8h6m-6 3h4"/>
            <path v-else-if="panel==='growth'" d="M3 4v16h18M6 14l5-6 4 3 6-8m-5 0h5v5"/>
            <path v-else d="M5 3h14v14H9l-4 4zM9 8h6m-6 4h3"/>
          </svg>
          <h2 id="wall-review-title">{{ sheetTitle }}</h2>
          <button type="button" class="review-dismiss" aria-label="关闭" autofocus @click="journalDialog.close()">×</button>
        </header>
        <div class="wall-review__body" ref="reviewBody">
          <div v-if="panel === 'weekly'">
            <div class="week-summary"><span>本周训练 <b>{{ weekly.sessions }}</b> 次</span><span>累计 <b>{{ weekly.total_minutes }}</b> 分钟</span></div>
            <div class="range-switch">
              <button type="button" :aria-pressed="heatRange === 'week'" :class="{ active: heatRange === 'week' }" @click="heatRange = 'week'">本周</button>
              <button type="button" :aria-pressed="heatRange === 'month'" :class="{ active: heatRange === 'month' }" @click="heatRange = 'month'">本月</button>
            </div>
            <div class="journal-calendar" :class="heatRange">
              <button
                v-for="cell in heatCells"
                :key="cell.date"
                type="button"
                :class="{ on: cell.count, pick: cell.date === pickedDay }"
                :title="`${cell.date} ${cell.count} 次`" :aria-label="`${cell.date}，训练 ${cell.count} 次`" :aria-pressed="cell.date === pickedDay"
                @click="pickedDay = cell.date"
              >
                <i :data-level="cell.level"></i>
                <em>{{ cell.label }}</em>
              </button>
            </div>
            <p v-if="!heatCells.length" class="dashboard-empty">暂无训练记录。</p>
            <p class="dock-hint">{{ dayHint }}</p>
            <form class="review-entry" @submit.prevent="submitJournal">
              <textarea v-model="journalBody" rows="3" placeholder="记录本次练习的发现…" aria-label="训练日志"></textarea>
              <button class="journal-submit" type="submit" :disabled="journalSaving">{{ journalSaving ? '保存中…' : '写下日志' }}</button>
            </form>
            <p v-if="journalError" class="dashboard-inline-error" role="alert">{{ journalError }}</p>
            <ul class="review-history">
              <li v-for="item in weekly.journals || []" :key="item.id">
                <em>{{ item.entry_date }}</em>
                <span>{{ item.body }}</span>
              </li>
            </ul>
            <p v-if="!(weekly.journals || []).length" class="dashboard-empty">暂无训练日志。</p>
            <div class="summary-cards">
              <SummaryCard v-for="item in weekly.summaries || []" :key="item.id" :item="item" />
            </div>

          </div>

          <div v-else-if="panel === 'feedback' && aiFeedback" class="feedback-sheet">
            <p class="dock-hint">{{ aiFeedback.course_title || '最近一次片段教学' }} · {{ feedbackReport.mode_label || '评课报告' }}</p>
            <div class="feedback-sheet__hero">
              <b>{{ aiFeedback.overall_score }}</b>
              <div>
                <strong>综合分</strong>
                <p>{{ feedbackReport.next_action || aiFeedback.suggestion }}</p>
              </div>
            </div>
            <p v-if="regenOk" class="dock-hint">已按勾选重写本份报告。</p>
            <p v-if="regenError" class="dashboard-inline-error" role="alert">{{ regenError }}</p>

            <h3 v-if="feedbackDims.length">分项反馈</h3>
            <ul class="dim-list dim-list--brief">
              <li v-for="item in feedbackDims" :key="item.key">
                <div>
                  <span>{{ item.label }}</span>
                  <em>{{ item.brief }}</em>
                </div>
                <b>{{ item.score }}</b>
              </li>
            </ul>

            <article v-for="section in feedbackSections" :key="section.title" class="sheet-section">
              <h3>{{ section.title }}</h3>
              <p>{{ section.body }}</p>
            </article>

            <div v-if="feedbackReport.strengths?.length || feedbackReport.fixes?.length" class="review-lists">
              <div>
                <h3>已稳住</h3>
                <ul>
                  <li v-for="item in feedbackReport.strengths || []" :key="item">{{ item }}</li>
                </ul>
              </div>
              <div>
                <h3>下次改进</h3>
                <ul>
                  <li v-for="item in feedbackReport.fixes || []" :key="item">{{ item }}</li>
                </ul>
              </div>
            </div>

            <div class="sheet-actions">
              <button type="button" @click="showCorrect = !showCorrect">校对不准，重新生成</button>
              <button type="button" class="ghost-link" @click="router.push({ path: '/ai-review', query: { feedbackId: aiFeedback.id } })">查看完整报告 →</button>
            </div>
            <div v-if="showCorrect" class="correct-box">
              <p>勾选你认为评课误判的点，可多选，再生成一版。</p>
              <div class="correction-options">
                <div v-for="item in corrections" :key="item.id" class="correction-option">
                  <input
                    :id="`correction-${item.id}`"
                    v-model="pickedNotes"
                    type="checkbox"
                    :value="item.id"
                  />
                  <label :for="`correction-${item.id}`">{{ item.label }}</label>
                </div>
              </div>
              <button class="primary" type="button" :disabled="regenSaving" @click="doRegenerate">按校正点重写</button>
            </div>
          </div>
          <div v-else-if="panel === 'growth'">
            <p class="dock-hint">近 30 天 · 选择节点查看训练报告</p>
            <VChart
              v-if="growthLineRows.length"
              class="growth-modal-line"
              :option="growthLineOption"
              autoresize
              @click="onGrowthChartClick"
            />
            <p v-else class="dashboard-empty">暂无成长轨迹。</p>
            <div class="range-switch growth-dates">
              <button type="button" :class="{ active: !growthDay }" @click="growthDay = ''">全部</button>
              <button
                v-for="day in growthDates"
                :key="day"
                type="button"
                :class="{ active: growthDay === day }"
                @click="growthDay = day"
              >{{ day }}</button>
            </div>
            <ol class="replay-list">
              <li v-for="item in visibleGrowth" :key="item.id">
                <button type="button" :class="{ active: item.id === growthFocus }" @click="openGrowthReplay(item)">
                  <strong>{{ item.date }} {{ item.time }}</strong>
                  <span>{{ item.course_title }} · {{ item.overall_score }} 分 · {{ item.mode_label || '评课' }}</span>
                  <em>{{ item.suggestion }}</em>
                </button>
              </li>
            </ol>
            <p v-if="!visibleGrowth.length" class="dock-hint">近 30 天暂无历史训练报告。</p>
          </div>
        </div>
      </div>
    </dialog>
  </div>
</template>
<style src="../styles/wall-review.css"></style>

<script setup>
import TagWall from "../components/TagWall.vue"
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { addJournal, fetchDashboardOverview, regenerateFeedback } from '../services/dashboard'
import { useAuthStore } from '../stores/auth'
import { formatGreeting } from '../utils/greeting'
import {
  dashboardLoadErrorMessage,
  journalSubmitErrorMessage,
  regenerateErrorMessage,
} from '../utils/dashboardState'
import SummaryCard from '../components/SummaryCard.vue'
import { useReducedMotion } from '../utils/useReducedMotion.js'
import { useChartColors } from '../utils/uiTheme.js'
const chartColor = useChartColors()
const reducedMotion = useReducedMotion()

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const router = useRouter()
const auth = useAuthStore()
const firstGreet = formatGreeting(auth.user?.name || '同学')
const panel = ref(null)
const journalDialog = ref(null)
const reviewBody = ref(null)
const heatRange = ref('week')
const pickedDay = ref('')
const journalBody = ref('')
const showCorrect = ref(false)
const regenOk = ref(false)
const regenError = ref('')
const regenSaving = ref(false)
const pickedNotes = ref([])
const growthRecords = ref([])
const growthDay = ref('')
const growthFocus = ref(null)
const dashboardStatus = ref('loading')
const dashboardError = ref('')
const journalSaving = ref(false)
const journalError = ref('')

const greeting = ref({
  kicker: firstGreet.kicker,
  title: firstGreet.title,
  periodEn: firstGreet.periodEn,
  periodZh: firstGreet.periodZh,
  name: auth.user?.name || '同学',
  subtitle: '准备好开始今天的模拟课堂了吗？',
  role_label: '师范生',
})
const weekly = ref({
  sessions: 0,
  total_minutes: 0,
  sparkline: [],
  heatmap: [],
  month_heatmap: [],
  journals: [],
  summaries: [],
})
const continueTraining = ref(null)
const aiFeedback = ref(null)
const quickEntries = ref([])
// Navigation stays useful for a new account; training data is never synthesized.
const availableEntries = computed(() => quickEntries.value.length ? quickEntries.value : [
  { title: '课程中心', icon: '▤', description: '挑选一项教学技能', route: '/courses' },
  { title: '教学资源', icon: '▧', description: '查阅教案与实操清单', route: '/resources' },
  { title: '成长档案', icon: '↗', description: '回看训练与反思', route: '/growth' },
  { title: '知识书架', icon: '▥', description: '查看教学参考资料', route: '/knowledge' },
])
const growthTrajectory = ref([])
const corrections = [
  { id: 'pace_ok', label: '节奏其实正常，没有赶课' },
  { id: 'waited', label: '提问后已经等够了' },
  { id: 'had_interaction', label: '互动其实发生了' },
  { id: 'board_clear', label: '板书分区是清楚的' },
  { id: 'intro_enough', label: '导入并不短' },
  { id: 'posture_ok', label: '教态没有背对学生' },
]
const feedbackReport = computed(() => aiFeedback.value?.report || {})
const feedbackDims = computed(() => {
  const fromCard = aiFeedback.value?.dimensions || []
  if (fromCard.length) return fromCard
  return feedbackReport.value.dimensions || []
})
const feedbackSections = computed(() => feedbackReport.value.sections || [])

const sheetTitle = computed(() => ({
  weekly: '训练日志',
  growth: '成长轨迹',
  feedback: 'AI 反馈报告',
}[panel.value] || ''))

const growthDates = computed(() => {
  const seen = []
  for (const item of growthRecords.value) {
    if (item.date && !seen.includes(item.date)) seen.push(item.date)
  }
  return seen
})
const visibleGrowth = computed(() => {
  const rows = growthRecords.value || []
  if (!growthDay.value) return rows
  return rows.filter((item) => item.date === growthDay.value)
})
const growthLineRows = computed(() => [...visibleGrowth.value].slice().reverse())
const growthLineOption = computed(() => {
  const rows = growthLineRows.value
  return {
    animation: !reducedMotion.value,
    animationDuration: 450,
    animationDurationUpdate: 250,
    grid: { left: 8, right: 16, top: 32, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      backgroundColor: chartColor('#120f16'),
      borderColor: chartColor('rgba(255,255,255,.16)'),
      textStyle: { color: chartColor('#f4f2f6') },
    },
    xAxis: {
      type: 'category',
      data: rows.map((item) => (item.time ? `${item.date} ${item.time}` : item.date)),
      boundaryGap: false,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: chartColor('rgba(255,255,255,.16)') } },
      axisLabel: { color: chartColor('#9d97a3'), hideOverlap: true },
    },
    yAxis: {
      type: 'value',
      min: 60,
      max: 100,
      splitLine: { lineStyle: { color: chartColor('rgba(255,255,255,.08)') } },
      axisLabel: { color: chartColor('#9d97a3') },
    },
    series: [
      {
        type: 'line',
        data: rows.map((item) => ({
          value: item.overall_score,
          itemStyle: { color: item.id === growthFocus.value ? chartColor('#ff7a18') : chartColor('#b45cff') },
        })),
        smooth: false,
        symbol: 'circle',
        symbolSize: 10,
        lineStyle: { width: 2, color: chartColor('#b45cff') },
        areaStyle: { color: chartColor('rgba(180,92,255,.12)') },
      },
    ],
  }
})

function emptyWeekly() {
  return {
    sessions: 0,
    total_minutes: 0,
    sparkline: [],
    heatmap: [],
    month_heatmap: [],
    journals: [],
    summaries: [],
  }
}

const heatCells = computed(() => (
  heatRange.value === 'month' ? (weekly.value.month_heatmap || []) : (weekly.value.heatmap || [])
))

const dayHint = computed(() => {
  const cell = heatCells.value.find((item) => item.date === pickedDay.value)
  if (!cell) return '点一个日期，查看当天训练。也可以在下方写日志。'
  return `${cell.date} 训练 ${cell.count} 次，共 ${cell.minutes} 分钟。`
})

function applyGreeting(data) {
  const name = data?.name || auth.user?.name || greeting.value.name || '同学'
  const formatted = formatGreeting(name)
  greeting.value = {
    ...(data || greeting.value),
    name,
    kicker: formatted.kicker,
    title: formatted.title,
    periodZh: formatted.periodZh,
    periodEn: formatted.periodEn,
    period: formatted.periodEn,
  }
}

function resumeTraining() {
  const courseId = continueTraining.value?.course_id
  router.push(courseId ? { path: '/training', query: { courseId } } : '/training')
}

function openPanel(name) {
  panel.value = name
  nextTick(() => {
    if (!journalDialog.value || !panel.value) return
    journalDialog.value.showModal()
    reviewBody.value.scrollTop = 0
  })
  showCorrect.value = false
  regenOk.value = false
  regenError.value = ''
  if (name === 'growth') {
    growthDay.value = ''
    growthFocus.value = visibleGrowth.value[0]?.id || null
  }
}

function openGrowthReplay(item) {
  growthFocus.value = item.id
  router.push({ path: '/ai-review', query: { feedbackId: item.id } })
}

function onGrowthChartClick(params) {
  const item = growthLineRows.value[params.dataIndex]
  if (!item) return
  growthFocus.value = item.id
  router.push({ path: '/ai-review', query: { feedbackId: item.id } })
}

async function submitJournal() {
  const body = journalBody.value.trim()
  journalError.value = ''
  if (!body) {
    journalError.value = '请先写一句训练日志'
    return
  }
  if (journalSaving.value) return
  journalSaving.value = true
  try {
    const item = await addJournal({ entry_date: pickedDay.value || new Date().toISOString().slice(0, 10), body })
    weekly.value.journals = [item, ...(weekly.value.journals || [])]
    journalBody.value = ''
  } catch (error) {
    journalError.value = journalSubmitErrorMessage(error)
  } finally {
    journalSaving.value = false
  }
}

async function doRegenerate() {
  if (!aiFeedback.value?.id) return
  if (regenSaving.value) return
  regenError.value = ''
  regenOk.value = false
  regenSaving.value = true
  try {
    aiFeedback.value = await regenerateFeedback(aiFeedback.value.id, pickedNotes.value)
  } catch (error) {
    regenError.value = regenerateErrorMessage(error)
    return
  } finally {
    regenSaving.value = false
  }
  showCorrect.value = false
  regenOk.value = true
}

async function loadDashboard() {
  dashboardStatus.value = 'loading'
  dashboardError.value = ''
  applyGreeting()
  try {
    const data = await fetchDashboardOverview()
    applyGreeting(data.greeting)
    weekly.value = { ...emptyWeekly(), ...(data.weekly_training || {}) }
    continueTraining.value = data.continue_training ?? null
    aiFeedback.value = data.ai_feedback ?? null
    quickEntries.value = data.quick_entries ?? []
    growthTrajectory.value = data.growth_trajectory ?? []
    growthRecords.value = data.growth_records || []
    if (data.greeting) auth.user = { ...auth.user, ...data.greeting }
    dashboardStatus.value = 'ready'
  } catch (error) {
    dashboardStatus.value = 'error'
    dashboardError.value = dashboardLoadErrorMessage(error)
    weekly.value = emptyWeekly()
    continueTraining.value = null
    aiFeedback.value = null
    quickEntries.value = []
    growthTrajectory.value = []
    growthRecords.value = []
  }
}

onMounted(() => {
  loadDashboard()
  window.addEventListener('link-settings', refreshGreeting)
})
onUnmounted(() => {
  window.removeEventListener('link-settings', refreshGreeting)
})

function refreshGreeting() {
  applyGreeting({ name: greeting.value.name })
}
</script>
