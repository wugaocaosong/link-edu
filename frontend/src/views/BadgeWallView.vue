<script setup>
import { computed, ref, watch } from 'vue'
import ClassroomDialog from '../components/ClassroomDialog.vue'
import StudioArt from '../components/StudioArt.vue'
import { fetchProfile } from '../services/dashboard'
import { useAuthStore } from '../stores/auth'
import { badgeArtIndex } from '../utils/studioPresentation.js'

const auth = useAuthStore()
const badges = ref([])
const query = ref('')
const filter = ref('全部')
const selected = ref(null)
const loading = ref(true)
const failed = ref(false)
const retry = ref(0)

watch([() => auth.user?.id, retry], async ([uid], _, onCleanup) => {
  let current = true
  onCleanup(() => { current = false })
  badges.value = []
  selected.value = null
  failed.value = false
  loading.value = true
  if (!uid) return
  try {
    const profile = await fetchProfile()
    if (current) badges.value = profile.badges || []
  } catch {
    if (current) failed.value = true
  } finally {
    if (current) loading.value = false
  }
}, { immediate: true })

const visible = computed(() => badges.value.filter(item =>
  item.name.includes(query.value.trim()) &&
  (filter.value === '全部' || item.earned === (filter.value === '已获得'))
))
</script>

<template>
  <section class="badge-wall-page" aria-label="我的勋章墙">
    <div class="cabinet-content">
    <header class="cabinet-title">
      <router-link class="badge-back" to="/profile">← 返回成绩单</router-link>
      <h1>我的勋章墙</h1>
      <span class="badge-count" aria-live="polite">{{ !loading && !failed ? '已获得 ' + badges.filter(item => item.earned).length + ' / ' + badges.length + ' 枚' : '　' }}</span>
    </header>
    <div class="badge-wall-toolbar">
      <label class="badge-search"><input v-model="query" type="search" placeholder="搜索勋章" aria-label="搜索勋章"></label>
      <div class="badge-filters" role="group" aria-label="获得状态">
        <button v-for="option in ['全部','已获得','未点亮']" :key="option" type="button"
          :aria-pressed="filter === option" :class="{active:filter === option}" @click="filter = option">{{ option }}</button>
      </div>
    </div>
    <div class="badge-board">
      <p v-if="loading" role="status">正在读取勋章…</p>
      <p v-else-if="failed" role="alert">暂时无法读取勋章。 <button type="button" @click="retry++">重试</button></p>
      <p v-else-if="!visible.length" role="status">{{ badges.length ? '没有符合条件的勋章。' : '暂无勋章记录。' }}</p>
      <ul v-else class="badge-list">
        <li v-for="item in visible" :key="item.id">
          <button type="button" class="badge-card" :class="{'is-locked':!item.earned}" @click="selected = item">
            <StudioArt kind="badge" :index="badgeArtIndex(item)" />
            <strong>{{ item.name }}</strong><small>{{ item.earned ? '已获得' : '未点亮' }}</small>
          </button>
        </li>
      </ul>
    </div>
    </div>
    <ClassroomDialog :model-value="!!selected" :title="selected?.name || '勋章'" @update:model-value="open => { if (!open) selected = null }">
      <p v-if="selected">{{ selected.earned ? '已获得' : '未点亮' }} · {{ selected.hint }}</p>
    </ClassroomDialog>
  </section>
</template>

<style scoped>
.badge-wall-page {
  height:100%; min-height:0; box-sizing:border-box; overflow:auto; scrollbar-width:thin;
  background:#163d34 url('/assets/badges/velvet-cabinet.webp') center / cover no-repeat;
  color:#fff3cd;
}
.cabinet-content {max-width:1050px; margin:auto; padding:clamp(72px,10vh,110px) clamp(20px,8vw,116px) 64px;}
.cabinet-title {display:grid; grid-template-columns:1fr auto; align-items:baseline; gap:5px 1rem;}
.badge-back {grid-column:1/-1;justify-self:start;color:#fff3cd;text-decoration:underline;text-underline-offset:4px;font-size:14px;}
.cabinet-title h1 {margin:0;font:600 clamp(28px,3.5vw,52px)/1.35 "Songti SC",SimSun,serif;letter-spacing:.06em;color:#fff4d7;text-shadow:0 2px 6px #10251e;}
.badge-count {font-size:14px;color:#fff1c9;font-variant-numeric:tabular-nums;}
.badge-wall-toolbar {margin:16px 0 0;padding:10px 0;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;border-block:1px solid #ddcb9c70;}
.badge-search input, .badge-filters button {font:inherit;font-size:14px;color:#fff3cd;background:#122e28db;border:1px solid #cbb78582;border-radius:5px;padding:7px 12px;}
.badge-search input {width:clamp(136px,16vw,210px);}
.badge-search input::placeholder {color:#e1dfcc;}
.badge-filters {display:flex;gap:6px;}
.badge-filters button {cursor:pointer;}
.badge-filters button.active {background:#ead8aa;color:#26382d;}
.badge-list {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(14px,3vh,34px) 12px;list-style:none;padding:clamp(16px,3vh,34px) 0 0;margin:0;}
.badge-card {width:100%;display:grid;justify-items:center;gap:6px;color:#fff3d1;background:transparent;border:0;padding:6px;cursor:pointer;}
.badge-card strong {font:600 clamp(16px,1.6vw,23px)/1.4 "Songti SC",SimSun,serif;letter-spacing:.08em;text-shadow:0 2px 5px #10251e;}
.badge-card small {font-size:12px;color:#e6d7b6;}
.badge-card :deep(.studio-art--badge) {display:block;max-width:clamp(66px,min(10vw,16vh),136px);height:auto;aspect-ratio:1;background-image:url('/assets/warm-studio/badges.png');background-size:300% 200%;filter:drop-shadow(0 5px 5px #001c17aa);transition:transform .18s ease;}
.badge-card.is-locked :deep(.studio-art) {filter:grayscale(1) brightness(.87);}
.badge-card:is(:hover,:focus-visible) :deep(.studio-art) {transform:translateY(-3px);}
.badge-wall-page :is(button,a,input):focus-visible {outline:2px solid #ffdf94;outline-offset:3px;}
.badge-board > p {color:#fff3d1;background:#14362fe0;padding:12px;width:fit-content;}
@media(max-width:650px){
  .cabinet-content{padding:72px 6vw 58px;}
  .badge-wall-toolbar{margin-top:9px;}
  .badge-list{grid-template-columns:repeat(2,minmax(0,1fr));}
  .badge-filters button{padding:7px 9px;}
}
@media(prefers-reduced-motion:reduce){.badge-card :deep(.studio-art){transition:none;}}
</style>
