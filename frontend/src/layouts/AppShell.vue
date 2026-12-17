<template>
  <main v-ambient-ui="!isAcademy && !isStudio" class="dashboard app-shell" :class="{ immersive: immersive, 'sidebar-folded': sidebarFolded, 'protected-shell': protectedShell, 'studio-ui': isStudio, 'account-shell': accountPage, 'desk-fullscreen': isStudio && (['/courses','/dashboard','/growth'].includes(route.path) || archiveCoverPage) }">
    <a class="skip-content" href="#workspace-content">跳到页面内容</a>
    <AmbientVideo
      v-if="!immersive && !protectedShell && !isAcademy && !isStudio"
      class="app-shell-bg-video"
      source="/assets/login-bg-lite.mp4"
      fallback-source="/assets/login-bg.mp4"
      poster="/assets/login-bg.png"
      aria-hidden="true"
    />
    <div v-if="!immersive && !protectedShell && !isAcademy && !isStudio" class="app-shell-bg-shade" aria-hidden="true"></div>
    <Aurora v-if="!isAcademy && !isStudio" />
    <aside id="primary-sidebar" class="sidebar">
      <BrandMark home-link />
      <nav aria-label="主导航">
        <i v-if="isStudio && activeIndex >= 0" class="nav-light" aria-hidden="true" :style="{ '--slot': activeIndex }"></i>
        <router-link
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          @pointerenter="warmPage(item.to)" @focus="warmPage(item.to)" @click.capture="sidebarTravel=true"
          :class="{ active: isActive(item.to) }"
          :aria-current="isActive(item.to) ? 'page' : undefined"
        ><svg class="academy-nav-icon shell-nav-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path :d="item.icon" /></svg><span>{{ item.label }}</span></router-link>
      </nav>
      <StudioConstellation v-if="isStudio" />
      <div class="side-bottom">
        <p v-if="isAcademy && !isStudio" class="academy-motto">先临课<br />再上课<small>把每一次练习，变成经验。</small></p>

        <button type="button" @click="logout">退出登录</button>
      </div>
    </aside>

    <section class="workspace" :class="{ 'workspace--immersive': immersive }">
      <button class="fold-nav" type="button" aria-controls="primary-sidebar" :aria-expanded="!sidebarFolded" :aria-label="sidebarFolded ? '展开导航' : '收起导航'" @click="sidebarFolded = !sidebarFolded">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 5-7 7 7 7" /></svg>
      </button>
      <header v-if="!immersive" class="topbar">
        <div id="workspace-tools" class="shell-tools">
        <select class="mobile-page-nav" aria-label="切换页面" :value="route.path" @change="router.push($event.target.value)">
          <option v-if="!nav.some(item => item.to === route.path)" :value="route.path" disabled>{{ crumb }}</option>
          <option v-for="item in nav" :key="item.to" :value="item.to">{{ item.label }}</option>
        </select>
        <form class="cir-search" role="search" @submit.prevent="goSearch">
          <svg class="cir-search__icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.8"/>
            <path d="M16.2 16.2L20 20" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
          </svg>
          <input
            v-model="search"
            class="cir-search__field"
            type="search"
            placeholder="搜索课程"
            aria-label="搜索课程"
          />
          <kbd class="cir-search__kbd">Enter</kbd>
        </form>
        <div ref="appearance" class="shell-appearance" :class="{ 'is-open': appearanceOpen }" @click.stop @keydown.esc.stop.prevent="closeAppearance">
          <button
            class="appearance-trigger"
            type="button"
            aria-label="外观" title="外观" aria-controls="appearance-panel"
            :aria-expanded="appearanceOpen"
            @click="menuOpen = false; appearanceOpen = !appearanceOpen"
          ><svg viewBox="0 0 24 24" width="21" height="21" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17Z" fill="currentColor"/></svg></button>
          <div v-if="appearanceOpen" id="appearance-panel" class="appearance-panel"><fieldset v-for="group in appearanceGroups" :key="group.label">
              <legend>{{ group.label }}</legend>
              <button v-for="option in group.options" :key="option.id" type="button" :aria-pressed="option.id === group.current" @click="applyAppearance(group,option.id)">
                <i :class="['appearance-dot', option.id]" aria-hidden="true"></i>{{ option.name }}<b v-if="option.id === group.current" aria-hidden="true">✓</b>
              </button>
            </fieldset>
            <small v-if="systemReduced">已跟随系统减少动态</small>
            <span v-if="appearanceError" role="alert">{{ appearanceError }}</span>
            <button class="music-shortcut" @click="closeAppearance();musicPanel=true">♫　背景音乐</button></div>
        </div>
        <div class="profile" @keydown.esc.stop.prevent="closeProfile" @focusout="leaveProfile">
          <button
            ref="profileTrigger"
            class="profile-btn"
            type="button"
            aria-label="账户选项"
            aria-controls="profile-menu"
            :aria-expanded="menuOpen"
            @click.stop="appearanceOpen = false; menuOpen = !menuOpen"
          >
            <UserPortrait :url="auth.user?.avatar_url" :initial="profileInitial"/>
            <span>{{ displayName }} · {{ roleLabel }}</span>
            <em :class="{ open: menuOpen }">▾</em>
          </button>
          <div v-if="menuOpen" id="profile-menu" class="profile-menu" @click.stop>
            <button type="button" @click="goProfile('archive')">个人中心</button>
            <button type="button" @click="goProfile('settings')">设置</button>
            <button type="button" @click="goProfile('contact')">留言板</button>
            <button type="button" @click="menuOpen = false; productsOpen = true">谱联产品</button>
            <button class="mobile-logout" type="button" @click="logout">退出登录</button>
          </div>
        </div>
        </div>
      </header>

      <div id="workspace-content" class="page-frame" tabindex="-1" :aria-label="pageTitle">
        <router-view v-slot="{ Component }">
          <transition :name="sidebarTravel ? 'nav-reveal' : accountPage ? 'account-fade' : 'scene-pan'" @after-enter="sidebarTravel=false" :css="usePageAnimation()">
            <div class="page-slot" :key="route.path === '/classroom' ? route.path : route.fullPath">
              <component :is="Component" />
            </div>
          </transition>
        </router-view>
        <SceneLink direction="left" v-if="route.path === '/resources'" class="shelf-desk-return" to="/courses" aria-label="返回办公桌"><img src="/assets/desk/wood-arrow.webp" alt="" /></SceneLink>
      </div>
    </section>

    <MusicPanel />
    <HelpChat v-if="!(route.path==='/classroom' && route.query.study)" />
    <NModal v-model:show="productsOpen" preset="card" class="studio-glass products-glass" title="谱联产品" :style="{width:'min(480px, calc(100vw - 32px))', maxHeight:'85dvh', overflowY:'auto'}">
      <ProductLinks current="link" />
    </NModal>
    <OnboardingTour v-if="!(route.path==='/classroom' && route.query.study)" />
  </main>
</template>

<script setup>
import SceneLink from '../components/SceneLink.vue'
import StudioConstellation from '../components/StudioConstellation.vue'
import { MOTION_OPTIONS, motionMode, systemReduced, setMotionMode } from '../utils/interfaceMotion.js'
import { computed, onMounted, onUnmounted, provide, shallowRef, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NModal } from 'naive-ui'
import ProductLinks from '../components/products/ProductLinks.vue'
const productsOpen = ref(false)
import BrandMark from '../components/BrandMark.vue'
import HelpChat from '../components/HelpChat.vue'
import OnboardingTour from '../components/OnboardingTour.vue'
import Aurora from '../components/fx/Aurora.vue'
import AmbientVideo from '../components/fx/AmbientVideo.vue'
import UserPortrait from '../components/UserPortrait.vue'
import MusicPanel from '../components/MusicPanel.vue'
import { mountMusic, musicPanel } from '../services/studioMusic.js'
import { UI_VERSIONS, useUiVersion } from '../utils/uiVersion.js'
import { UI_THEMES, useUiTheme } from '../utils/uiTheme.js'
import { ambientUi as vAmbientUi } from '../utils/ambientUi.js'
import { useAuthStore } from '../stores/auth'
import { buildSearchLocation } from '../utils/navigation'
import { classroomHelpKey } from '../utils/classroomHelpContext.js'

const route = useRoute()
const { isStudio, version, setVersion } = useUiVersion()
const { isAcademy, theme, setTheme } = useUiTheme()
const appearanceError = ref('')
const appearanceGroups = computed(() => [
  { label:'配色', options:UI_THEMES, current:theme.value, apply:setTheme },
  { label:'界面', options:UI_VERSIONS, current:version.value, apply:setVersion },
  { label:'动效', options:MOTION_OPTIONS, current:motionMode.value, apply:setMotionMode },
])
function applyAppearance(group, id) {
  try { group.apply(id); appearanceError.value='' }
  catch { appearanceError.value='设置未保存，请检查浏览器存储权限。' }
}
let stopMusic
const router = useRouter()
const sidebarTravel=ref(false)
const warmed=new Map()
function warmPage(to) {
  const record=router.resolve(to).matched.at(-1)
  const loader=record?.components?.default
  if(typeof loader!=='function' || warmed.has(to)) return
  warmed.set(to,loader().catch(()=>warmed.delete(to)))
}
const accountPage = computed(() => ['/profile', '/profile/badges', '/membership'].includes(route.path))
function usePageAnimation() {
  if (motionMode.value === 'quiet' || systemReduced.value) return false
  return !document.startViewTransition || !document.documentElement.dataset.deskTravel
}
const auth = useAuthStore()
provide(classroomHelpKey, shallowRef(null))
const search = ref('')
provide('deskSearch', search)
const sidebarFolded = ref(false)
const menuOpen = ref(false)
const appearance = ref(null)
const appearanceOpen = ref(false)
const profileTrigger = ref(null)

const nav = [
  ...(import.meta.env.VITE_ADAPTIVE_ENABLED === 'true' ? [{ label: '自适应学习', to: '/adaptive', icon: 'M4 19V5h16v14H4zm4-9h8M8 14h5' }] : []),
  { label: '标签墙', to: '/dashboard', icon: 'M21 5v6L11 21a2 2 0 0 1-3 0l-5-5a2 2 0 0 1 0-3L13 3h6q2 0 2 2ZM17 8a1 1 0 1 1-2 0 1 1 0 0 1 2 0Z' },
  { label: '办公桌', to: '/courses', icon: 'M2 10h20v3H2zM4 13v8m16-8v8M12 13v5h8m-5-2.5h2M5 10V7l4-4 3 3-2 2-3-3' },
  { label: '演绎厅', to: '/classroom', icon: 'M2 3h20v18h-4C16 17 17 13 18 12Q14 10 12 4 10 10 6 12q2 5 0 9H2zM2 12h4m12 0h4M8 19h8' },
  { label: '档案袋', to: '/ai-review', icon: 'M3 9V6q0-2 2-2h5l2 3h7q2 0 2 2v1M4 20 2 10h20l-2 10H4zM10 13h4' },
  { label: '小书架', to: '/resources', icon: 'M3 20V4h4v16m0-14h4v14m3-14 4-1 3 14-4 1zM3 8h4m0 8h4M2 20h20' },
]
const activeIndex = computed(() => nav.findIndex(item => isActive(item.to)))

const crumb = computed(() => {
  if (route.path === '/profile') {
    if (route.query.tab === 'settings') return '设置'
    if (route.query.tab === 'contact') return '留言板'
    return '个人中心'
  }
  return route.meta.crumb || '工作台  /  总览'
})
const pageTitle = computed(() => nav.find(item => isActive(item.to))?.label || crumb.value)
const immersive = computed(() => Boolean(route.meta.immersive))
const archiveCoverPage = computed(() => route.path === '/ai-review' && !Object.keys(route.query).length)
// Keep console shell chrome (sidebar / workspace) consistent on every authenticated page.
const protectedShell = computed(() => false)
const displayName = computed(() => auth.user?.name || '临客')
const roleLabel = computed(() => auth.user?.role_label || '师范生')
const profileInitial = computed(() => displayName.value.slice(0, 1))

function isActive(path) {
  return route.path === path || route.path.startsWith(`${path}/`) || (path === '/resources' && route.path === '/knowledge')
}

function goSearch() {
  router.push(buildSearchLocation(search.value))
}

function goProfile(tab) {
  menuOpen.value = false
  router.push({ path: '/profile', query: tab === 'archive' ? {} : { tab } })
}

function logout() {
  auth.logout()
  router.push('/')
}

function closeMenu() {
  menuOpen.value = false
  appearanceOpen.value = false
}

function closeAppearance() {
  appearanceOpen.value = false
  appearance.value?.querySelector('.appearance-trigger')?.focus()
}

function closeProfile() {
  menuOpen.value = false
  profileTrigger.value?.focus()
}

function leaveProfile(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) menuOpen.value = false
}

watch(() => route.fullPath, closeMenu)

watch(() => route.query.q, (value) => {
  search.value = String(value || '')
}, { immediate: true })

onMounted(() => {
  stopMusic = mountMusic()
  auth.hydrate()
  window.addEventListener('click', closeMenu)
})

onUnmounted(() => {
  stopMusic?.()
  window.removeEventListener('click', closeMenu)
})
</script>

<style>
.fold-nav {display:none}
@media(min-width:801px){
 .app-shell .workspace{position:relative}
 .app-shell .fold-nav{position:absolute;z-index:12;display:grid;place-items:center;left:2px;top:22%;width:26px;height:40px;border:1px solid #b99163;border-radius:0 12px 12px 0;background:#392a21e6;color:#fff1cf;font:700 20px/1 system-ui;cursor:pointer}
 html[data-ui-theme] .app-shell.sidebar-folded{grid-template-columns:minmax(0,1fr)!important}
 html[data-ui-theme] .app-shell.sidebar-folded .sidebar{display:none!important}
 html[data-ui-theme] .app-shell.sidebar-folded .workspace{grid-column:1/-1;width:100%;margin-left:0}
 html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen:not(.protected-shell) .workspace{position:relative;padding:0!important}
 html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen:not(.protected-shell) .topbar{position:absolute;inset:8px 12px auto auto;z-index:8;width:auto;background:transparent!important}
 html[data-ui-theme] .app-shell.desk-fullscreen .page-frame,html[data-ui-theme] .app-shell.desk-fullscreen .page-slot{height:100%!important;padding:0;border-radius:0}
 html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen .desk-page__tools{position:absolute;left:12px;top:8px}
 html[data-ui-theme] .app-shell.desk-fullscreen .desk-heading{display:none}
 html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen .course-desk{height:100%;border:none;border-radius:0}
}
/* Use the same workspace bounds through the last frame of the tablet zoom. */
html[data-ui-theme] .app-shell.studio-ui:not(.protected-shell):has(.hall-entry) .workspace {
  position: relative;
  padding: 0 !important;
}
html[data-ui-theme] .app-shell.studio-ui:not(.protected-shell):has(.hall-entry) .topbar {
  position: absolute;
  inset: 8px 12px auto auto;
  width: auto;
  z-index: 8;
  margin: 0;
  background: transparent;
}
html[data-ui-theme] .app-shell.studio-ui:has(.hall-entry) :is(.page-frame,.page-slot) {
  position: relative;
  height: 100%;
  overflow: hidden;
  padding: 0;
  border-radius: 0;
}
 .page-frame {position:relative;}
.page-frame .account-fade-leave-active {position:absolute;inset:0;pointer-events:none;animation:account-hold .22s both;}
.page-frame .account-fade-enter-active {position:relative;z-index:1;animation:account-reveal .22s ease-out both;}
@keyframes account-hold {from,to {opacity:1;}}
@keyframes account-reveal {from {opacity:0;} to {opacity:1;}}
@media(prefers-reduced-motion:reduce){.page-frame :is(.account-fade-enter-active,.account-fade-leave-active){animation:none;}}
.page-frame .scene-pan-leave-active {position:absolute;inset:0;pointer-events:none;animation:desk-lower .7s ease-in-out both;}
.page-frame .scene-pan-enter-active {animation:tablet-rise .7s ease-in-out both;}
html[data-desk-travel] {--travel-x:0%;--travel-y:17%;}
html[data-desk-travel=up] {--travel-y:-17%;}
html[data-desk-travel=left] {--travel-x:-17%;--travel-y:0%;}
html[data-desk-travel=right] {--travel-x:17%;--travel-y:0%;}
html[data-desk-travel] .page-frame {view-transition-name:studio-scene;}
::view-transition-old(studio-scene) {animation:scene-out .65s ease-in-out both;}
::view-transition-new(studio-scene) {animation:scene-in .65s ease-in-out both;}
html[data-desk-travel] .scene-pan-leave-active {animation:scene-out .65s ease-in-out both;}
html[data-desk-travel] .scene-pan-enter-active {animation:scene-in .65s ease-in-out both;}
@keyframes scene-out {to {transform:translate(calc(-1 * var(--travel-x)), calc(-1 * var(--travel-y))) scale(1.07);opacity:0;}}
@keyframes scene-in {from {transform:translate(var(--travel-x),var(--travel-y)) scale(.97);opacity:0;}}
.workspace:has(.hall-entry) .topbar {pointer-events:none;}
.workspace:has(.hall-entry) .topbar > * {pointer-events:auto;}
.scene-pan-enter-active .hall-scene {animation:none;}
@media(prefers-reduced-motion:reduce){.page-frame :is(.scene-pan-enter-active,.scene-pan-leave-active){animation:none;}}
.shelf-desk-return {position:absolute;z-index:3;left:4px;top:50%;translate:0 -50%;width:clamp(44px,5vw,76px);display:grid;place-items:center;border-radius:12px;}
.shelf-desk-return img {width:100%;filter:drop-shadow(0 3px 3px #29170880);}
.shelf-desk-return:is(:hover,:focus-visible) img {scale:1.06;}

@keyframes desk-lower{to{transform:translateY(-17%) scale(1.07);opacity:0}}
@keyframes tablet-rise{from{transform:translateY(17%) scale(.97);opacity:0}}
html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen:has(.tag-wall) .workspace {position:relative;padding:0!important;height:100dvh}
html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen:has(.tag-wall) .topbar {position:absolute;inset:6px 10px auto auto;width:auto;max-width:100%;padding:0;min-height:0;margin:0;background:transparent;z-index:8}
.app-shell:has(.tag-wall) .topbar :is(.page-crumb,.cir-search){display:none}
html[data-ui-theme] .app-shell.studio-ui.desk-fullscreen .page-dashboard:has(.tag-wall) {height:100%!important;padding:0;overflow:hidden}

/* Every workspace places the same control cluster against its upper-right edge. */
.app-shell .shell-tools {position:fixed;inset:8px 12px auto auto;z-index:12;display:flex;align-items:center;gap:8px;max-width:calc(100vw - 24px);pointer-events:auto;}
html[data-ui-theme] .app-shell .topbar {z-index:12;}
html[data-ui-theme] .app-shell .shell-tools .appearance-trigger {width:40px;height:40px;min-width:40px;padding:0;display:grid;place-items:center;}
html[data-ui-theme] .app-shell .shell-tools :is(.appearance-trigger,.profile-btn,.cir-search) {box-sizing:border-box;border-radius:12px;height:40px;margin:0;border:1px solid var(--workspace-border,#9987aa66);color:var(--workspace-ink,var(--text));background:var(--workspace-surface,var(--panel));}
html[data-ui-theme] .app-shell .shell-tools .profile-btn b {background:var(--workspace-accent,#ba98cf);color:#30253b;}
.app-shell .appearance-panel {width:235px;padding:14px;border-radius:16px;box-shadow:0 12px 36px #130f2638;}
.appearance-panel fieldset {margin:0 0 10px;padding:0;border:0;display:grid;gap:4px;}
.appearance-panel legend {padding:0 0 4px;font-size:12px;opacity:.75;}
.appearance-panel button {width:100%;border:1px solid transparent;background:transparent;color:inherit;text-align:left;padding:7px 9px;border-radius:8px;display:flex;align-items:center;gap:8px;cursor:pointer;}
.appearance-panel button:hover,.appearance-panel button[aria-pressed=true] {background:#a891bc26;}
.appearance-panel button b {margin-left:auto;}
.appearance-dot {width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#a480c4 50%,#ffc17d 50%);}
.appearance-dot.academy {background:linear-gradient(135deg,#3861ae 50%,#cfdef1 50%);}
.appearance-dot.studio,.appearance-dot.original {border-radius:4px;background:#c39969;}
.appearance-dot.original {background:#958ca9;}
@media(min-width:701px){html[data-ui-theme] .app-shell .workspace .topbar .shell-tools .cir-search {display:flex;width:clamp(160px,22vw,300px);}}
@media(max-width:700px){.app-shell .shell-tools {left:10px;right:10px;justify-content:flex-end;}html[data-ui-theme] .app-shell .shell-tools .cir-search {display:none;}.app-shell .shell-tools .mobile-page-nav {margin-right:auto;}}

/* Keep the account slot independent of each scene's fullscreen treatment. */
#workspace-tools .profile-btn {width:148px;min-height:40px;height:40px;justify-content:flex-start;gap:7px;padding:0 7px;border:0;border-radius:11px;background:var(--workspace-surface,var(--panel));}
#workspace-tools .profile-btn > span {display:block;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
#workspace-tools .profile-btn > b {width:30px;height:30px;display:grid;place-items:center;border-radius:50%;background:var(--workspace-accent,#ba98cf);color:#30253b;}
#workspace-tools .cir-search {border-radius:11px;background:var(--workspace-surface,var(--panel));}
@media(max-width:1180px){#workspace-tools .profile-btn {width:56px;}#workspace-tools .profile-btn > span {display:none;}}
.page-frame .nav-reveal-leave-active {display:none;}
.page-frame .nav-reveal-enter-active {transition:opacity .15s ease-out;}
.page-frame .nav-reveal-enter-from {opacity:.7;}
@media(prefers-reduced-motion:reduce){.page-frame .nav-reveal-enter-active {transition:none;}}
</style>
