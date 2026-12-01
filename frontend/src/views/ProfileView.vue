<template>
  <div class="sparse-page profile-page" :class="`profile-page--${page}`">
<PaperTitle v-if="!isStudio" :text="pageTitle" />
    <p v-if="profileError" class="dock-hint studio-error" role="alert">{{ profileError }} <button type="button" :disabled="profileLoading" @click="load">重新加载</button></p>

    <div ref="contentScroll" class="page-scroll" data-tour="profile">
    <h1 v-if="isStudio && page === 'settings'" class="workshop-title">教室装修台</h1>
    <!-- 成绩单：底图只保留木框/皇冠/蜡封，三个卡片独立成层，hover 时整张浮起 -->
    <div v-if="isStudio && page === 'center'" class="scorecard">
      <div class="scorecard__stage">
        <h1 class="sc-title">微格训练成绩单</h1>
        <div class="sc-subtitle"><i></i><span class="sc-stars">✦✦</span><em>Training Report</em><span class="sc-stars">✦✦</span><i></i></div>

        <h2 class="sc-section sc-section--identity">考生信息</h2>
        <div class="sc-archive" aria-label="档案完整度">
          <span>档案完整度</span><b>{{ profileCompleteness }}%</b>
          <i><em :style="{ width: `${profileCompleteness}%` }"></em></i>
        </div>

        <span class="sc-label sc-label--name">姓名</span>
        <span class="sc-label sc-label--role">角色</span>
        <span class="sc-label sc-label--school">学校</span>
        <span class="sc-label sc-label--major">专业</span>
        <span class="sc-label sc-label--grade">年级</span>
        <span class="sc-label sc-label--bio">自我介绍</span>

        <input v-model="form.name" class="sc-field sc-name" aria-label="姓名" placeholder="同学" @blur="save" @keyup.enter="$event.target.blur()" />
        <select v-model="form.role" class="sc-field sc-role" aria-label="角色" @change="save">
          <option value="student">师范生</option>
          <option value="teacher">指导教师</option>
        </select>
        <input v-model="form.school" class="sc-field sc-school" aria-label="学校" @blur="save" @keyup.enter="$event.target.blur()" />
        <input v-model="form.major" class="sc-field sc-major" aria-label="专业" @blur="save" @keyup.enter="$event.target.blur()" />
        <input v-model="form.grade" class="sc-field sc-grade" aria-label="年级" placeholder="如本科二年级" @blur="save" @keyup.enter="$event.target.blur()" />
        <textarea v-model="form.bio" class="sc-field sc-bio" aria-label="自我介绍" @blur="save"></textarea>

        <button class="sc-card sc-card--grade" type="button" aria-label="查看成绩详情" @click="router.push('/ai-review')">
          <img src="/assets/desk/report/card-grade.png" alt="" aria-hidden="true" />
          <span class="sc-section sc-section--level">成绩栏</span>
          <span class="sc-lv">{{ profile.level_label || 'Lv.1 微格学员' }}</span>
          <span class="sc-hint">完成训练可提升等级</span>
          <span class="sc-xp">经验 {{ profile.xp || 0 }} · 累计训练 {{ profile.session_count || 0 }} 次</span>
          <span class="sc-xp-bar" :style="{ width: `${Math.max(2, profile.xp_percent || 0)}%` }"></span>
          <span class="sc-metric">{{ recent.length ? `最近 ${recent[0].overall_score} 分` : '暂无评分' }}</span>
        </button>

        <button class="sc-card sc-card--badge" type="button" aria-label="进入徽章墙" @click="router.push('/profile/badges')">
          <img src="/assets/desk/report/card-badge.png" alt="" aria-hidden="true" />
          <span class="sc-section sc-section--badge">徽章墙</span>
          <span class="sc-badge-copy">完成训练后，在这里查看获得的徽章。</span>
          <span class="sc-badge-count">{{ earnedBadgeCount }} / 8 已点亮</span>
        </button>

        <button class="sc-card sc-card--recent" type="button" aria-label="查看最近训练摘要" @click="openLatestReview">
          <img src="/assets/desk/report/card-recent.png" alt="" aria-hidden="true" />
          <span class="sc-section sc-section--recent">最近训练摘要</span>
          <span class="sc-recent-score" v-if="recent.length">{{ recent[0].overall_score }} 分</span>
        </button>

        <p v-if="saved" class="sc-status" role="status">档案已保存</p>
        <p v-else-if="saveError" class="sc-status sc-status--error" role="alert">{{ saveError }}</p>
        <p v-else-if="saving" class="sc-status" role="status">正在保存…</p>
      </div>
    </div>
    <!-- 个人中心：身份、等级、徽章、最近训练（非 studio 场景） -->
    <div v-else-if="page === 'center'" class="profile-stack">
      <section class="identity-card">
        <header v-if="isStudio" class="studio-section-heading"><h2><img v-if="isStudio" class="block-icon" src="/assets/desk/report/icon-laurel.png" alt="" aria-hidden="true" />考生信息</h2></header>
        <div class="identity-card__face">
          <b>{{ initial }}</b>
          <div>
            <h2>{{ form.name || '未填写姓名' }}</h2>
            <p>{{ roleLabel }} · {{ form.school || '未填写学校' }}</p>
          </div>
        </div>
        <form class="profile-grid" @submit.prevent="save">
          <label>姓名<input v-model="form.name" /></label>
          <label>
            角色
            <select v-model="form.role">
              <option value="student">师范生</option>
              <option value="teacher">指导教师</option>
            </select>
          </label>
          <label>学校<input v-model="form.school" /></label>
          <label>专业<input v-model="form.major" /></label>
          <label>年级<input v-model="form.grade" placeholder="如本科三年级" /></label>
          <label class="span-2">自我介绍<textarea v-model="form.bio" rows="4"></textarea></label>
          <button class="primary" type="submit" :disabled="saving || profileLoading || !!profileError">{{ saving ? '正在保存…' : '保存档案' }}</button>
          <p v-if="saved" class="dock-hint" role="status">档案已保存。</p>
          <p v-if="saveError" class="dock-hint" role="alert">{{ saveError }}</p>
        </form>
      </section>

      <section class="level-card">
        <div class="level-card__meta">
          <strong>{{ profile.level_label || 'Lv.1 微格学员' }}</strong>
          <span>{{ profile.next_hint || '完成训练可提升等级' }}</span>
        </div>
        <div class="xp-bar" aria-label="经验进度">
          <i :style="{ width: `${profile.xp_percent || 0}%` }"></i>
        </div>
        <p class="dock-hint">经验 {{ profile.xp || 0 }} · 累计训练 {{ profile.session_count || 0 }} 次</p>
      </section>

      <section class="profile-badges">
        <div class="profile-badges__head">
          <h3>徽章墙</h3>
        </div>
        <div class="badge-grid">
          <article v-for="item in badges" :key="item.id" :class="{ earned: item.earned }">
            <div class="badge-copy">
            <strong>{{ item.name }}</strong>
            <span>{{ item.hint }}</span>
            <b>{{ item.earned ? '已获得' : '未点亮' }}</b>
            </div>
          </article>
        </div>
      </section>

      <section class="profile-recent">
        <h3>最近训练摘要</h3>
        <div v-if="recent.length" class="recent-list">
          <button
            v-for="item in recent"
            :key="item.id"
            type="button"
            class="recent-item"
            @click="openReview(item.id)"
          >
            <b>{{ item.overall_score }}</b>
            <div>
              <strong>{{ item.course_title || '微格训练' }}</strong>
              <p>{{ item.suggestion }}</p>
            </div>
          </button>
        </div>
        <p v-else class="profile-copy">暂无历史训练报告。<router-link to="/ai-review">查看模拟课堂评课 →</router-link></p>
      </section>
    </div>

    <!-- 设置：只做系统操作 -->
    <div v-else-if="page === 'settings'" class="settings-stack">
      <section class="settings-block appearance-settings">
        <h3>教室配色</h3>
        <p>随时切换，选择会保存在当前浏览器。</p>
        <ThemeSwitcher cards />
      </section>
      <section class="settings-block settings-guide">
        <h3>使用引导</h3>
        <button type="button" @click="startTour">重新查看新手引导</button>
        <p>摄像头、音量与字幕可在课堂内调整。</p>
        <router-link to="/classroom">前往模拟课堂 →</router-link>
      </section>

      <section class="settings-block settings-display">
        <h3>显示与评课</h3>
        <div class="settings-row">
          <span>问候语</span>
          <div class="mode-picks">
            <button type="button" :aria-pressed="settings.greetingLang === 'zh'" :class="{ active: settings.greetingLang === 'zh' }" @click="setSetting('greetingLang', 'zh')">中文</button>
            <button type="button" :aria-pressed="settings.greetingLang === 'en'" :class="{ active: settings.greetingLang === 'en' }" @click="setSetting('greetingLang', 'en')">英文</button>
            <button type="button" :aria-pressed="settings.greetingLang === 'both'" :class="{ active: settings.greetingLang === 'both' }" @click="setSetting('greetingLang', 'both')">中英都要</button>
          </div>
        </div>
      </section>

      <section class="settings-block settings-account">
        <h3>账号</h3>
        <dl class="account-dl">
          <div><dt>账号</dt><dd>{{ auth.user?.account || '—' }}</dd></div>
          <div><dt>姓名</dt><dd>{{ auth.user?.name || profile.name || '—' }}</dd></div>
          <div><dt>角色</dt><dd>{{ auth.user?.role_label || roleLabel }}</dd></div>
        </dl>
        <button type="button" @click="logout">退出登录</button>
      </section>

      <section class="settings-block settings-data">
        <h3>数据与偏好</h3>
        <p>偏好保存在当前浏览器。课堂数据的使用范围以授课前的授权说明为准。</p>
        <button type="button" @click="clearPrefs">清除本机偏好，恢复默认</button>
        <p v-if="prefsCleared" class="dock-hint">已恢复默认训练项与显示选项。</p>
        <p v-if="settingsError" class="dock-hint" role="alert">{{ settingsError }}</p>
      </section>
    </div>

    <!-- 联系我们 -->
    <div v-else class="contact-stack">

      <section v-if="supportEmail" class="contact-card contact-support">
        <h3>技术支持</h3>
        <ul class="contact-people">
          <li>
            <strong>技术支持</strong>
            <span>{{ supportEmail }}</span>
            <button type="button" class="ghost-link" @click="copyEmail">复制邮箱</button>
          </li>
        </ul>
        <p v-if="copied" class="dock-hint">邮箱已复制。</p>
        <p v-if="copyError" class="dock-hint" role="alert">{{ copyError }}</p>
      </section>


      <section v-if="isStudio" class="pinned-board" aria-label="我的留言板">
        <header><h1>留言板</h1><button ref="newNoteButton" type="button" :aria-expanded="writing" @click="openNote">＋ 写留言</button></header>
        <p v-if="notesError" role="alert">{{ notesError }} <button @click="readNotes">重试</button></p>
        <p v-if="messageOk" class="board-status" role="status">邮件已发送，留言已贴上。</p>
        <div class="board-notes">
          <form v-if="writing" class="pinned-paper note-editor" @submit.prevent="submitMessage">
            <select v-model="message.topic" aria-label="留言主题"><option v-for="topic in topics" :key="topic">{{ topic }}</option></select>
            <textarea ref="noteBody" v-model="message.body" maxlength="4000" aria-label="留言内容" rows="4" placeholder="写给项目团队的邮件…" required></textarea>
            <label>落款 <input v-model="message.name" aria-label="落款" placeholder="匿名"></label>
            <footer><button type="button" :disabled="messageSaving" @click="closeNote">收起</button><button type="submit" :disabled="messageSaving">{{ messageSaving ? '发送中…' : '发邮件并贴上' }}</button></footer>
            <p v-if="messageError" role="alert">{{ messageError }}</p>
          </form>
          <article v-for="note in notes" :key="note.id" class="pinned-paper"><small>{{ note.topic }}</small><p>{{ note.text }}</p><footer>{{ note.author }} · {{ note.date }}</footer></article>
        </div>
      </section>
      <section v-else class="contact-card contact-form">
        <h3>留言板</h3>
        <p class="dock-hint">留言会发送至项目邮箱，并保存到你的训练日志。</p>
        <form class="profile-grid" @submit.prevent="submitMessage">
          <label>姓名<input v-model="message.name" /></label>
          <label>
            主题
            <select v-model="message.topic">
              <option>训练故障</option>
              <option>评课异议</option>
              <option>课程资源</option>
              <option>其他</option>
            </select>
          </label>
          <label class="span-2">内容<textarea v-model="message.body" rows="5" placeholder="写清发生了什么、哪一次训练或哪份评课。"></textarea></label>
          <button class="primary" type="submit" :disabled="messageSaving">{{ messageSaving ? '发送中…' : '发送邮件' }}</button>
          <p v-if="messageOk" class="dock-hint" role="status">邮件已发送，留言已保存。</p>
          <p v-if="messageError" class="dock-hint" role="alert">{{ messageError }}</p>
        </form>
      </section>
    </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { startTour } from '../utils/onboarding.js'
import { sendBoardMessage, fetchJournals, fetchFeedbacks, fetchProfile, saveProfile } from '../services/dashboard'
import { useAuthStore } from '../stores/auth'
import { loadSettings, resetSettings, saveSettings } from '../utils/settings'
import { journalSubmitErrorMessage } from '../utils/dashboardState'
import ThemeSwitcher from '../components/ThemeSwitcher.vue'
import StudioArt from '../components/StudioArt.vue'
import { useUiVersion } from '../utils/uiVersion.js'
import { badgeArtIndex } from '../utils/studioPresentation.js'
const { isStudio } = useUiVersion()
const saving = ref(false)
const messageSaving = ref(false)
const profileLoading = ref(true)

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const contentScroll = ref(null)
const saved = ref(false)
const saveError = ref('')
const profileError = ref('')
const prefsCleared = ref(false)
const settingsError = ref('')
const copied = ref(false)
const copyError = ref('')
const messageOk = ref(false)
const messageError = ref('')
const configuredEmail = String(import.meta.env.VITE_SUPPORT_EMAIL || '').trim()
const supportEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(configuredEmail) ? configuredEmail : ''
const profile = ref({
  badges: [],
  recent_feedbacks: [],
  school: '',
  major: '',
  grade: '',
  bio: '',
  name: '',
  role: 'student',
  level_label: '',
  xp: 0,
  xp_percent: 0,
  session_count: 0,
  next_hint: '',
})
const form = reactive({ name: '', school: '', major: '', grade: '', bio: '', role: 'student' })
const settings = reactive(loadSettings())
const message = reactive({ name: '', topic: '训练故障', body: '' })
let pendingMail
const topics = ['训练故障','评课异议','课程资源','其他']
const writing = ref(false), notes = ref([]), notesError = ref('')
const noteBody = ref(null), newNoteButton = ref(null)
function openNote() {
  writing.value = true
  messageOk.value = false
  nextTick(() => noteBody.value?.focus())
}
function closeNote() {
  writing.value = false
  nextTick(() => newNoteButton.value?.focus())
}
async function readNotes() {
  notesError.value = ''
  try {
    notes.value = (await fetchJournals()).flatMap(item => {
      const match = /^\[留言\/([^\]]+)\] (.*?)：([\s\S]*)$/.exec(item.body)
      return match ? [{ id:item.id, topic:match[1], author:match[2], text:match[3], date:item.entry_date }] : []
    })
  } catch { notesError.value = '暂时无法读取墙上的留言。' }
}

const page = computed(() => {
  const tab = String(route.query.tab || '')
  if (tab === 'settings' || tab === 'contact') return tab
  return 'center'
})
const pageTitle = computed(() => ({
  center: '个人中心',
  settings: '设置',
  contact: '留言板',
}[page.value]))
watch(() => isStudio.value && page.value === 'contact', active => { if (active) readNotes() }, { immediate:true })
const initial = computed(() => (form.name || profile.value.name || '临').slice(0, 1))
const roleLabel = computed(() => (form.role === 'teacher' ? '指导教师' : '师范生'))
const badges = computed(() => profile.value.badges || [])
const recent = computed(() => profile.value.recent_feedbacks || [])
const earnedBadgeCount = computed(() => badges.value.filter((item) => item.earned).length)
const profileCompleteness = computed(() => {
  const fields = [form.name, form.school, form.major, form.grade, form.bio]
  return Math.round(fields.filter((value) => String(value || '').trim()).length / fields.length * 100)
})

watch(() => route.query.tab, () => {
  nextTick(() => { if (contentScroll.value) contentScroll.value.scrollTop = 0 })
  saved.value = false
  saveError.value = ''
  profileError.value = ''
  prefsCleared.value = false
  settingsError.value = ''
  messageOk.value = false
  copied.value = false
  copyError.value = ''
  messageError.value = ''
})

onMounted(load)

async function load() {
  profileLoading.value = true
  try {
    profile.value = await fetchProfile()
    profileError.value = ''
  } catch (error) {
    profile.value = {
      name: auth.user?.name || '',
      role: auth.user?.role || 'student',
      school: '',
      major: '',
      grade: '',
      bio: '',
      level_label: '',
      xp: 0,
      xp_percent: 0,
      session_count: 0,
      next_hint: '',
      recent_feedbacks: [],
      badges: [],
    }
    profileError.value = error?.response?.data?.message || '个人资料加载失败，请检查服务后重试。'
  }
  form.name = profile.value.name || ''
  form.school = profile.value.school || ''
  form.major = profile.value.major || ''
  form.grade = profile.value.grade || ''
  form.bio = profile.value.bio || ''
  form.role = profile.value.role === 'teacher' ? 'teacher' : 'student'
  if (!profile.value.recent_feedbacks?.length) {
    try {
      const items = await fetchFeedbacks()
      profile.value.recent_feedbacks = (items || []).slice(0, 3).map((row) => ({
        id: row.id,
        overall_score: row.overall_score,
        suggestion: row.suggestion,
        course_title: row.course_title || '微格训练',
        created_at: row.created_at,
      }))
    } catch {
      /* 没有评课记录时保持空列表 */
    }
  }
  message.name = form.name
  profileLoading.value = false
}

async function save() {
  if (saving.value || profileLoading.value || profileError.value) return
  saving.value = true
  saved.value = false
  saveError.value = ''
  try {
    profile.value = await saveProfile({ ...form })
    auth.user = {
      ...auth.user,
      name: form.name,
      role: form.role,
      role_label: roleLabel.value,
      school: form.school,
      major: form.major,
    }
    saved.value = true
  } catch (error) {
    saveError.value = error?.response?.data?.message || '档案保存失败，请检查后端连接后重试。'
  } finally {
    saving.value = false
  }
}

function setSetting(key, value) {
  settings[key] = value
  persistSettings()
}

function persistSettings() {
  settingsError.value = ''
  try {
    saveSettings({ ...settings })
  } catch {
    settingsError.value = '设置保存失败，请检查浏览器存储权限后重试。'
  }
  prefsCleared.value = false
}

function clearPrefs() {
  settingsError.value = ''
  try {
    Object.assign(settings, resetSettings())
    prefsCleared.value = true
  } catch {
    settingsError.value = '设置清除失败，请检查浏览器存储权限后重试。'
  }
}

function logout() {
  auth.logout()
  router.push('/')
}

function openReview(id) {
  router.push({ path: '/ai-review', query: { feedbackId: id } })
}

function openLatestReview() {
  if (recent.value.length) openReview(recent.value[0].id)
  else router.push('/ai-review')
}


async function copyEmail() {
  copied.value = false
  copyError.value = ''
  try {
    if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
    await navigator.clipboard.writeText(supportEmail)
    copied.value = true
  } catch {
    copyError.value = '邮箱复制失败，请手动选择邮箱地址。'
  }
}

async function submitMessage() {
  if (messageSaving.value) return
  messageOk.value = false
  messageError.value = ''
  const body = message.body.trim()
  if (!body) {
    messageError.value = '请填写留言内容。'
    return
  }
  const payload = { topic: message.topic, author: message.name || form.name || '匿名', body }
  const signature = JSON.stringify(payload)
  if (pendingMail?.signature !== signature) pendingMail = { signature, id: crypto.randomUUID() }
  messageSaving.value = true
  try {
    await sendBoardMessage({ ...payload, request_id: pendingMail.id })
    pendingMail = null
    message.body = ''
    messageOk.value = true
    if (isStudio.value) { closeNote(); await readNotes() }
  } catch (error) {
    messageError.value = journalSubmitErrorMessage(error)
  } finally {
    messageSaving.value = false
  }
}
</script>

<style scoped>
/* ==== 成绩单：纸面是底图，右侧卡片是独立图层，整卡浮起 ==== */
.profile-page{position:relative}
.scorecard{position:relative;width:100%;height:100%;display:flex;align-items:center;justify-content:center}
.scorecard__stage{
  position:relative;width:100%;height:100%;max-width:1435px;aspect-ratio:1435/920;margin:auto;
  --sc-ink:#3b2b20;      /* 主文字色 */
  --sc-ink-2:#54402e;    /* 次级文字色 */
  --sc-serif:"Songti SC","SimSun","Noto Serif CJK SC",serif;
}
.scorecard__stage :is(.sc-title,.sc-subtitle,.sc-section--identity,.sc-archive,.sc-label,.sc-field,.sc-status){position:absolute;box-sizing:border-box;margin:0}

/* 标题 */
.sc-title{left:32.06%;top:20.11%;width:25.78%;height:6.09%;text-align:center;
  font:700 clamp(20px,2.05vw,34px)/1.15 var(--sc-serif);color:#332319;letter-spacing:.06em;
  display:flex;align-items:center;justify-content:center}
.sc-subtitle{left:32.06%;top:27.39%;width:25.78%;height:3.48%;display:flex;align-items:center;justify-content:center;gap:8px;white-space:nowrap}
.sc-subtitle em{font:italic 600 clamp(12px,1.05vw,17px)/1 Georgia,var(--sc-serif);color:#7d5637;letter-spacing:.04em;white-space:nowrap;flex:0 0 auto}
.sc-subtitle .sc-stars{font:400 clamp(10px,.8vw,13px)/1 var(--sc-serif);color:#a97c48;letter-spacing:.1em;white-space:nowrap;flex:0 0 auto}
.sc-subtitle i{display:block;height:1px;flex:1 1 0;min-width:10px;background:linear-gradient(90deg,transparent,#b98d55)}
.sc-subtitle i:last-child{background:linear-gradient(90deg,#b98d55,transparent)}

/* 左侧考生信息：保持原位置不动 */
.sc-section{font:700 clamp(13px,1.15vw,19px)/1 var(--sc-serif);color:var(--sc-ink);display:flex;align-items:center;letter-spacing:.04em}
.sc-section--identity{left:18.12%;top:35.22%;width:6.97%;height:3.26%}
.sc-archive{left:18.12%;top:39.6%;width:24%;height:3.1%;display:flex;align-items:center;gap:8px;font:600 clamp(10px,.85vw,14px)/1 var(--sc-serif);color:var(--sc-ink)}
.sc-archive b{font-weight:700;color:#7a5134}
.sc-archive i{display:block;flex:1;height:4px;border-radius:4px;background:rgba(124,84,45,.16);overflow:hidden}
.sc-archive em{display:block;height:100%;border-radius:4px;background:linear-gradient(90deg,#c39a5f,#e6c894);transition:width .3s}
.sc-label{font:600 clamp(11px,1vw,16px)/1 var(--sc-serif);color:var(--sc-ink);display:flex;align-items:center;letter-spacing:.04em}
.sc-label--name{left:14.63%;top:44.24%;width:2.86%;height:2.28%}
.sc-label--role{left:30.59%;top:44.24%;width:2.93%;height:2.28%}
.sc-label--school{left:14.70%;top:53.04%;width:2.86%;height:2.39%}
.sc-label--major{left:30.66%;top:53.04%;width:2.86%;height:2.39%}
.sc-label--grade{left:14.63%;top:62.07%;width:2.93%;height:2.39%}
.sc-label--bio{left:14.77%;top:70.87%;width:5.30%;height:2.39%}
.sc-field{border:0;background:transparent;color:var(--sc-ink);font:400 clamp(11px,1vw,16px)/1.2 var(--sc-serif);padding:0 2%;outline:none;resize:none;overflow:hidden;letter-spacing:.03em}
.sc-field::placeholder{color:#9a846c}
.sc-field:focus{background:rgba(255,248,232,.34);border-radius:4px}
.sc-role{appearance:none;-webkit-appearance:none;cursor:pointer}
.sc-name{left:15.68%;top:47.28%;width:13.31%;height:3.70%}
.sc-role{left:31.36%;top:47.28%;width:11.57%;height:3.70%}
.sc-school{left:15.68%;top:56.52%;width:13.31%;height:3.70%}
.sc-major{left:31.36%;top:56.52%;width:11.57%;height:3.70%}
.sc-grade{left:15.68%;top:65.54%;width:13.31%;height:3.80%}
.sc-bio{left:15.68%;top:74.67%;width:27.25%;height:9.02%;padding-top:.4%}

/* 右侧卡片：图片 + 文字同一层，整卡浮起，不再有白色透明覆盖 */
.sc-card{
  position:absolute;display:block;padding:0;border:0;background:transparent;
  cursor:pointer;transform-origin:center center;
  transition:transform .26s cubic-bezier(.2,.75,.25,1),filter .26s ease;
  -webkit-tap-highlight-color:transparent;
}
.sc-card img{display:block;width:100%;height:100%;object-fit:fill;pointer-events:none;user-select:none}
.sc-card:hover,.sc-card:focus-visible{
  transform:translateY(-10px) scale(1.025);
  filter:drop-shadow(0 12px 16px rgba(80,48,21,.26));
  outline:0;z-index:6;
}
.sc-card--grade{left:45.85%;top:31.63%;width:38.96%;height:22.61%}
.sc-card--badge{left:45.85%;top:54.67%;width:38.96%;height:18.04%}
.sc-card--recent{left:45.85%;top:73.59%;width:38.96%;height:11.52%}
.sc-card :is(.sc-section,.sc-lv,.sc-hint,.sc-xp,.sc-xp-bar,.sc-badge-copy,.sc-metric,.sc-badge-count,.sc-recent-score){position:absolute;box-sizing:border-box;margin:0;line-height:1;white-space:nowrap}
.sc-card .sc-section{left:16.6%;font:700 clamp(13px,1.15vw,19px)/1 var(--sc-serif);color:var(--sc-ink)}
.sc-card--grade .sc-section{top:18.3%}
.sc-card--badge .sc-section{top:22.9%}
.sc-card--recent .sc-section{top:37.7%}
.sc-lv{left:3.9%;top:43.8%;width:24%;font:700 clamp(12px,1.1vw,18px)/1 var(--sc-serif);color:var(--sc-ink);display:flex;align-items:center}
.sc-hint{left:63%;top:47.1%;width:32%;font:400 clamp(10px,.9vw,14px)/1 var(--sc-serif);color:var(--sc-ink-2);display:flex;align-items:center;justify-content:flex-end}
.sc-xp{left:3.9%;top:75%;width:52%;font:400 clamp(11px,.95vw,15px)/1 var(--sc-serif);color:var(--sc-ink-2);display:flex;align-items:center}
.sc-badge-copy{left:3.9%;top:62%;width:70%;font:400 clamp(11px,.95vw,15px)/1 var(--sc-serif);color:var(--sc-ink-2);display:flex;align-items:center}
.sc-xp-bar{left:3.9%;top:63.9%;height:5%;max-height:8px;border-radius:6px;background:linear-gradient(90deg,#c39a5f,#e6c894);box-shadow:0 1px 2px #6b472a22;transition:width .35s}
.sc-metric,.sc-badge-count{right:4%;font:600 clamp(10px,.85vw,14px)/1 var(--sc-serif);color:#7a5134;background:rgba(255,247,228,.42);border:1px solid rgba(151,105,57,.22);border-radius:999px;padding:4px 9px}
.sc-metric{bottom:12%}
.sc-badge-count{bottom:12%}
.sc-recent-score{right:9%;top:37.7%;font:700 clamp(11px,.95vw,15px)/1 var(--sc-serif);color:#8a5b36}
.sc-status{left:15.68%;top:86%;width:28%;font:400 clamp(10px,.9vw,13px)/1.4 var(--sc-serif);color:var(--sc-ink-2)}
.sc-status--error{color:#9c3b2c}
@media(max-width:850px){.scorecard__stage{width:100%;height:auto}}
</style>
