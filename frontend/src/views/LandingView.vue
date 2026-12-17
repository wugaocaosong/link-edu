<template>
  <main ref="landing" class="landing">
    <section ref="hero" class="hero" id="hero">
      <div ref="heroMedia" class="hero-media" aria-hidden="true">
        <video
          ref="heroGreet"
          class="hero-bg-video hero-bg-greet is-active"
          src="/assets/hero-greet.mp4"
          poster="/assets/hero-clean.png"
          autoplay
          muted
          playsinline
          preload="auto"
        ></video>
        <video
          ref="heroHair"
          class="hero-bg-video hero-bg-hair"
          data-src="/assets/hero-hair.mp4"
          poster="/assets/hero-clean.png"
          muted
          loop
          playsinline
          preload="none"
        ></video>
      </div>
      <LiquidEther
        :mouse-force="11"
        :cursor-size="58"
        :resolution="0.42"
        :auto-speed="0.32"
        :auto-intensity="1.2"
      />
      <div class="hero-foreground">
      <header class="hero-nav">
        <div class="hero-nav-left">
          <BrandMark />
          <div class="menu-wrap">
            <button class="menu motion-control" aria-label="打开导航菜单" :aria-expanded="menuOpen" @click="toggleMenu">
              <span></span><span></span><span></span>
            </button>
            <Transition name="menu-pop">
              <nav v-if="menuOpen" class="nav-popover" aria-label="首屏导航">
                <button @click="goHome">首页</button>
                <button @click="goLogin">登录训练</button>
              </nav>
            </Transition>
          </div>
        </div>
        <div class="hero-nav-right">
          <button class="watch-film motion-control" aria-label="观看演示" aria-haspopup="dialog" @click="playFilm">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/><path d="M10 7.8 16.5 12 10 16.2Z" fill="currentColor"/></svg>
            <span>观看演示</span>
          </button>
          <button class="outline motion-control" @click="goLogin">进入临客</button>
        </div>
      </header>
      <div class="hero-copy hero-copy-left">
        <h1>
          <DepthText
            text="LINK"
            :layers="8"
            :depth="2.4"
            face-color="#f8fafc"
            depth-color="#7c3aed"
            :tilt="10"
            :pointer-tracking="true"
            track="hero"
            :smoothing="0.18"
            :perspective="900"
            :auto-orbit="false"
            font-size="clamp(3.75rem, 8.3vw, 9.375rem)"
            :font-weight="900"
            font-family='"Segoe UI", Inter, "Arial Black", sans-serif'
            :shear-x="0.34"
            :shear-y="0.34"
            shadow
          />
        </h1>
        <p class="hero-en">AI MICROTEACHING PLATFORM</p>
        <p class="hero-cn">面向师范生与职前教师的 AI 微格教学训练平台</p>
      </div>
      <div class="hero-copy hero-copy-right">
        <h2>
          <DepthText
            text="临客"
            :layers="8"
            :depth="2.4"
            face-color="#f8fafc"
            depth-color="#7c3aed"
            :tilt="10"
            :pointer-tracking="true"
            track="hero"
            :smoothing="0.18"
            :perspective="900"
            :auto-orbit="false"
            font-size="clamp(3.4rem, 8vw, 8.875rem)"
            :font-weight="900"
            font-family='"Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif'
            letter-spacing="0.06em"
            :line-height="1"
            :shear-x="-0.34"
            :shear-y="0.34"
            shadow
          />
        </h2>
        <p>先临课，再上课</p>
      </div>
      <button class="scroll-cue motion-control" @click="goLogin" aria-label="向下滚动进入登录">
        <span>SCROLL TO LOGIN</span><i></i>
      </button>
      </div>
    </section>

    <section ref="loginSection" class="login" id="login">
      <div ref="loginBg" class="login-bg" aria-hidden="true">
        <video
          ref="loginVideo"
          class="login-bg-video"
          data-src="/assets/login-bg-lite.mp4"
          :poster="loginVisible ? '/assets/login-bg.png' : undefined"
          muted
          loop
          playsinline
          preload="none"
        ></video>
      </div>
      <div ref="loginHaze" class="login-haze" aria-hidden="true"></div>
      <header ref="loginNav" class="login-nav">
        <div class="hero-nav-left">
          <BrandMark />
        </div>
        <div class="hero-nav-right">
          <button class="outline motion-control" @click="goHome">返回首页</button>
        </div>
      </header>

      <div class="login-shell">
        <section class="login-experience" aria-label="LINK 平台栏目介绍" aria-roledescription="carousel">
          <Transition name="login-slide">
            <article :key="loginSlides[activeLoginSlide].id" class="login-experience-slide">
              <img class="login-experience-image" :src="loginVisible ? loginSlides[activeLoginSlide].image : undefined" :alt="loginSlides[activeLoginSlide].alt" :fetchpriority="activeLoginSlide===0?'high':'auto'" />
              <div class="login-experience-shade" aria-hidden="true"></div>
              <div class="login-experience-top"><img src="/assets/link-seal.svg" alt="" /><span>临客 LINK</span><small>{{ String(activeLoginSlide+1).padStart(2,'0') }} / {{ String(loginSlides.length).padStart(2,'0') }}</small></div>
              <div class="login-experience-copy">
                <p>{{ loginSlides[activeLoginSlide].eyebrow }}</p>
                <h2>{{ loginSlides[activeLoginSlide].title }}</h2>
                <span>{{ loginSlides[activeLoginSlide].description }}</span>
              </div>
            </article>
          </Transition>
          <div class="login-experience-controls" aria-label="切换栏目画面">
            <div class="login-experience-dots">
              <button v-for="(slide,index) in loginSlides" :key="slide.id" type="button" :class="{'is-active':activeLoginSlide===index}" :aria-label="`显示${slide.label}`" :aria-current="activeLoginSlide===index?'true':undefined" @click="setLoginSlide(index)"></button>
            </div>
            <div class="login-experience-arrows">
              <button type="button" aria-label="上一张" @click="stepLoginSlide(-1)">‹</button>
              <button type="button" aria-label="下一张" @click="stepLoginSlide(1)">›</button>
            </div>
          </div>
        </section>
        <div ref="loginCard" class="login-card" :class="{ 'is-register': authMode === 'register' || resetOpen }">
          <div class="login-card-shine" aria-hidden="true"></div>
          <div class="login-card-noise" aria-hidden="true"></div>
          <div class="login-card-inner">
          <div class="login-card-head">
            <img class="login-card-logo" src="/assets/link-seal.svg" alt="" width="28" height="28" draggable="false" />
            <h1>{{ resetOpen ? '重置密码' : authMode === 'login' ? '欢迎回来！' : '创建账号' }}</h1>

          </div>

          <div v-if="!resetOpen" class="roles">
            <button type="button" :class="{ active: role === 'student' }" @click="selectRole('student', $event)">师范生</button>
            <button type="button" :class="{ active: role === 'teacher' }" @click="selectRole('teacher', $event)">指导教师</button>
          </div>

          <form class="login-form" @submit.prevent="resetOpen ? resetPassword() : submit()">
            <template v-if="resetOpen">
              <p class="password-reset-hint">使用注册时设置的安全问题验证身份。</p>
              <label class="login-field"><span>账号</span><input v-model="resetAccount" autocomplete="username" placeholder="请输入注册账号" required /></label>
              <label class="login-field"><span>安全问题</span><select v-model="resetQuestion" required><option value="" disabled>请选择注册时设置的问题</option><option v-for="question in securityQuestions" :key="question" :value="question">{{ question }}</option></select></label>
              <label class="login-field"><span>安全问题答案</span><input v-model="resetAnswer" autocomplete="off" placeholder="请输入注册时设置的答案" required /></label>
              <label class="login-field"><span>新密码</span><input v-model="resetNewPassword" type="password" autocomplete="new-password" minlength="6" placeholder="至少 6 位" required /></label>
              <label class="login-field"><span>确认新密码</span><input v-model="resetConfirmPassword" type="password" autocomplete="new-password" minlength="6" placeholder="再次输入新密码" required /></label>
              <p v-if="resetError" class="error" role="alert">{{ resetError }}</p>
              <p v-if="resetMessage" class="success" role="status">{{ resetMessage }}</p>
            </template>
            <template v-else>
            <label v-if="authMode === 'register'" class="login-field">
              <span>姓名</span>
              <input v-model="name" type="text" autocomplete="name" placeholder="请输入真实姓名" />
            </label>
            <template v-if="authMode === 'register'">
              <label class="login-field"><span>安全问题</span><select v-model="securityQuestion"><option value="" disabled>请选择安全问题</option><option v-for="question in securityQuestions" :key="question" :value="question">{{ question }}</option></select></label>
              <label class="login-field"><span>安全问题答案</span><input v-model="securityAnswer" type="text" autocomplete="off" placeholder="请牢记答案，用于找回密码" /></label>
            </template>
            <label class="login-field">
              <span>{{ authMode === 'login' ? '账号' : role === 'teacher' ? '工号' : '学号' }}</span>
              <input v-model="account" type="text" autocomplete="username" :placeholder="authMode === 'login' ? '请输入手机号、学号或工号' : role === 'teacher' ? '请输入教师工号' : '请输入师范生学号'" />
            </label>
            <label class="login-field">
              <span>密码</span>
              <input v-model="password" type="password" autocomplete="current-password" placeholder="请输入登录密码" />
            </label>
            <label v-if="authMode === 'register'" class="login-field">
              <span>确认密码</span>
              <input v-model="confirmPassword" type="password" autocomplete="new-password" placeholder="请再次输入密码" />
            </label>
            </template>
            <button class="login-submit motion-control" type="submit" :disabled="resetOpen ? resetLoading : loading">
              {{ resetOpen ? resetLoading ? '正在验证…' : '验证并重置密码' : buttonLabel }}
            </button>
          </form>

          <div v-if="authMode === 'login' && !resetOpen" class="form-row">
            <a href="#" @click.prevent="showForgotPassword">忘记密码？</a>
          </div>

          <p v-if="resetOpen" class="register">
            想起密码了？<a href="#" @click.prevent="closePasswordReset">返回登录</a>
          </p>
          <p v-else class="register">
            {{ authMode === 'login' ? '还没有账号？' : '已经有账号了？' }}
            <a href="#" @click.prevent="switchMode">{{ authMode === 'login' ? '注册' : '返回登录' }}</a>
          </p>
          <p v-if="success" class="success" role="status">{{ success }}</p>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          </div>
        </div>
      </div>
    </section>
  </main>
  <dialog class="link-film" ref="film" aria-label="临客 LINK 产品演示" @click.self="film.close()" @close="closeFilm">
    <div v-if="filmOpen">
      <button class="film-close" type="button" autofocus aria-label="关闭演示" @click="film.close()">×</button>
      <video ref="player" controls autoplay playsinline aria-label="从一次提问到课后复练" :src="filmSource">
        <track kind="captions" srclang="zh" label="简体中文" src="/assets/link-story-20261217.vtt" />
      </video>
    </div>
  </dialog>
  <a v-if="adminLoginUrl" class="landing-admin-link" :href="adminLoginUrl">管理员入口</a>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import BrandMark from '../components/BrandMark.vue'
import DepthText from '../components/DepthText.vue'
import LiquidEther from '../components/fx/LiquidEther.vue'
import { useAuthStore } from '../stores/auth'
import { api } from '../services/api'
import { authErrorMessage, validateAuthForm } from '../utils/authValidation'

gsap.registerPlugin(ScrollTrigger)
const router = useRouter()
const auth = useAuthStore()
const landing = ref(null)
const hero = ref(null)
const heroMedia = ref(null)
const loginSection = ref(null)
const loginCard = ref(null)
const activeLoginSlide = ref(0)
const loginSlides = [
  {id:'classroom',label:'模拟课堂',eyebrow:'MICROTEACHING STUDIO',title:'先和学生练一遍，再走上讲台。',description:'三个不同性格的模拟学生，陪你练习提问、回应与课堂调整。',image:'/assets/warm-studio/classroom.png',alt:'LINK 模拟课堂栏目：温暖明亮的教室场景'},
  {id:'review',label:'AI 评课',eyebrow:'EVIDENCE-BASED FEEDBACK',title:'让每一条建议，都能回到课堂证据。',description:'结合试讲评分标准与训练模型，复盘表现并找到下一步练习方向。',image:'/assets/archive-reports-scene.png',alt:'LINK 评课报告栏目：课堂报告档案场景'},
  {id:'resources',label:'课程资源',eyebrow:'COURSES & RESOURCES',title:'把教学知识，变成可以练习的技能。',description:'浏览课程、教案与教学材料，为每次试讲做好准备。',image:'/assets/warm-studio/study.png',alt:'LINK 课程与资源栏目：书架和学习笔记场景'},
  {id:'growth',label:'成长档案',eyebrow:'YOUR TEACHING JOURNEY',title:'看见每一次练习留下的成长。',description:'保存试讲与评价记录，回看过程，持续完善教学实践。',image:'/assets/growth-archive-desk-scene.webp',alt:'LINK 成长档案栏目：个人成长档案桌面场景'},
]
let loginSlideTimer = null
const loginVisible = ref(false)
const loginVideo = ref(null)
const loginBg = ref(null)
const loginHaze = ref(null)
const loginNav = ref(null)
const filmSource = '/assets/link-story-20261217.mp4'
const film = ref(null)
const filmOpen = ref(false)
const player = ref(null)
let heroSequence = 0
async function playFilm() {
  if (filmOpen.value) return
  filmOpen.value = true
  pauseLoginSlides()
  heroSequence++
  clearGreetWatch()
  // 暂停播放不会终止后台的分段下载。观影时只保留静态封面。
  for (const media of [heroGreet.value, heroHair.value, loginVideo.value]) {
    if (!media?.hasAttribute('src')) continue
    media.pause()
    media.removeAttribute('src')
    media.load()
  }
  await nextTick()
  film.value?.showModal()
  player.value?.play().catch(() => {}) // 自动播放受限时仍有原生播放键
}
function closeFilm() {
  filmOpen.value = false
  startLoginSlides()
  const greet = heroGreet.value
  if (!greet) return
  greet.src = '/assets/hero-greet.mp4'
  void startHeroSequence()
}
const heroGreet = ref(null)
const heroHair = ref(null)
const menuOpen = ref(false)
const authMode = ref('login')
const role = ref('student')
const name = ref('')
const localSite = ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)
const adminLoginUrl = import.meta.env.VITE_ADMIN_LOGIN_URL || (localSite ? 'http://127.0.0.1:5101/admin/login' : '')
const account = ref('')
const password = ref('')
const confirmPassword = ref('')
const securityQuestions = ['你的第一所学校叫什么？', '你最喜欢的老师姓什么？', '你童年居住的城市是？', '你最喜欢的书是什么？']
const securityQuestion = ref('')
const securityAnswer = ref('')
const resetOpen = ref(false)
const resetAccount = ref('')
const resetQuestion = ref('')
const resetAnswer = ref('')
const resetNewPassword = ref('')
const resetConfirmPassword = ref('')
const resetLoading = ref(false)
const resetError = ref('')
const resetMessage = ref('')
const loading = ref(false)
const error = ref('')
const success = ref('')
let media
let loginObserver
let onHeroGreetEnded = null
let hairKeepAlive = null
let greetWatchTimer = 0
let landingScrollHandler = null
let scrollTween = null
const HERO_GREET_RATE = 0.9
const HERO_HAIR_RATE = 0.48

function prepHeroVideo(video, rate) {
  if (!video) return
  video.muted = true
  video.defaultMuted = true
  video.playsInline = true
  video.playbackRate = rate
}

function whenVideoReady(video) {
  if (!video) return Promise.reject(new Error('missing video'))
  if (video.readyState >= 2) return Promise.resolve(video)
  return new Promise((resolve, reject) => {
    const onReady = () => {
      cleanup()
      resolve(video)
    }
    const onError = () => {
      cleanup()
      reject(new Error('video load failed'))
    }
    const cleanup = () => {
      video.removeEventListener('loadeddata', onReady)
      video.removeEventListener('canplay', onReady)
      video.removeEventListener('error', onError)
      video.removeEventListener('emptied', onError)
    }
    video.addEventListener('loadeddata', onReady, { once: true })
    video.addEventListener('canplay', onReady, { once: true })
    video.addEventListener('error', onError, { once: true })
    video.addEventListener('emptied', onError, { once: true })
    // Do not call video.load() here — it aborts an in-flight autoplay.
  })
}

async function playWithRetry(video, { attempts = 10, gap = 160 } = {}) {
  if (!video) return false
  for (let i = 0; i < attempts && !filmOpen.value; i += 1) {
    try {
      video.muted = true
      await video.play()
      if (!video.paused) return true
    } catch (err) {
      if (err?.name === 'NotAllowedError') return false
    }
    await new Promise((r) => window.setTimeout(r, gap))
  }
  return !video.paused
}

function clearGreetWatch() {
  if (greetWatchTimer) {
    window.clearInterval(greetWatchTimer)
    greetWatchTimer = 0
  }
}

function startHeroHairLoop() {
  const greet = heroGreet.value
  const hair = heroHair.value
  clearGreetWatch()
  if (!hair || filmOpen.value) return
  if (!hair.hasAttribute('src')) hair.src = hair.dataset.src
  prepHeroVideo(hair, HERO_HAIR_RATE)
  if (greet) {
    greet.pause()
    greet.classList.remove('is-active')
  }
  hair.classList.add('is-active')
  hair.loop = true
  try { hair.currentTime = 0 } catch {}
  void playWithRetry(hair)
}

async function startHeroSequence() {
  const greet = heroGreet.value
  const hair = heroHair.value
  if (!greet || !hair || filmOpen.value) return
  const sequence = ++heroSequence

  clearGreetWatch()
  prepHeroVideo(greet, HERO_GREET_RATE)
  prepHeroVideo(hair, HERO_HAIR_RATE)

  // Always show greet first; hair stays invisible until greet ends.
  hair.pause()
  hair.classList.remove('is-active')
  greet.classList.add('is-active')

  try {
    await whenVideoReady(greet)
  } catch {
    if (sequence === heroSequence) startHeroHairLoop()
    return
  }
  if (sequence !== heroSequence) return

  // Only rewind if greet is idle / finished — never interrupt an in-flight autoplay.
  if (greet.paused || greet.ended || greet.currentTime > 0.35) {
    try { greet.currentTime = 0 } catch {}
  }
  try { hair.currentTime = 0 } catch {}

  if (onHeroGreetEnded) greet.removeEventListener('ended', onHeroGreetEnded)
  onHeroGreetEnded = () => startHeroHairLoop()
  greet.addEventListener('ended', onHeroGreetEnded, { once: true })

  const kickGreet = () => {
    if (!greet.classList.contains('is-active') || greet.ended) return
    prepHeroVideo(greet, HERO_GREET_RATE)
    void playWithRetry(greet, { attempts: 4, gap: 120 })
  }

  // Never skip greeting early — keep retrying until it plays through.
  if (greet.paused) kickGreet()
  greetWatchTimer = window.setInterval(() => {
    if (!greet.classList.contains('is-active')) {
      clearGreetWatch()
      return
    }
    if (greet.ended) {
      clearGreetWatch()
      startHeroHairLoop()
      return
    }
    if (greet.paused) kickGreet()
  }, 700)
}

const buttonLabel = computed(() =>
  loading.value
    ? authMode.value === 'login'
      ? '正在登录...'
      : '正在创建...'
    : authMode.value === 'login'
      ? '登录'
      : '创建并登录'
)

function scrollTo(target) {
  const scroller = landing.value
  const section = target.value
  if (!scroller || !section) return
  const top = section.offsetTop
  const movingToLogin = section === loginSection.value
  scrollTween?.kill()
  scroller.classList.remove('is-programmatic-scroll')
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    scroller.scrollTo({ top, behavior: 'auto' })
    return
  }
  scroller.classList.add('is-programmatic-scroll')
  scrollTween = gsap.to(scroller, {
    scrollTop: top,
    duration: 1.05,
    ease: 'power3.inOut',
    overwrite: true,
    onComplete: () => {
      scroller.classList.remove('is-programmatic-scroll')
      scrollTween = null
      if (movingToLogin) playLoginVideo()
      else loginVideo.value?.pause()
    },
    onInterrupt: () => {
      scroller.classList.remove('is-programmatic-scroll')
      scrollTween = null
      landingScrollHandler?.()
    },
  })
}
const goLogin = () => {
  menuOpen.value = false
  playLoginVideo()
  scrollTo(loginSection)
}
const goHome = () => {
  menuOpen.value = false
  scrollTo(hero)
  void startHeroSequence()
}

function feedback(target) {
  if (!target || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  gsap.fromTo(target, { scale: 0.96 }, { scale: 1, duration: 0.32, ease: 'power3.out', overwrite: true })
}
function setLoginSlide(index){activeLoginSlide.value=(index+loginSlides.length)%loginSlides.length}
function stepLoginSlide(delta){setLoginSlide(activeLoginSlide.value+delta);startLoginSlides()}
function pauseLoginSlides(){clearInterval(loginSlideTimer);loginSlideTimer=null}
function startLoginSlides(){pauseLoginSlides();if(loginVisible.value && !filmOpen.value && document.visibilityState==='visible')loginSlideTimer=window.setInterval(()=>setLoginSlide(activeLoginSlide.value+1),4000)}
function handleLoginSlideVisibility(){if(document.visibilityState==='visible')startLoginSlides();else pauseLoginSlides()}
function toggleMenu(event) { menuOpen.value = !menuOpen.value; feedback(event.currentTarget) }
function selectRole(nextRole, event) { role.value = nextRole; feedback(event.currentTarget) }
function switchMode(event) {
  if (resetOpen.value) resetOpen.value = false
  authMode.value = authMode.value === 'login' ? 'register' : 'login'
  error.value = ''
  success.value = ''
  if (authMode.value === 'register') {
    account.value = ''
    password.value = ''
    securityQuestion.value = ''
    securityAnswer.value = ''
  }
  feedback(event?.currentTarget)
  nextTick(() => ScrollTrigger.refresh())
}

function playLoginVideo() {
  const video = loginVideo.value
  if (!video || filmOpen.value) return
  if (!loginVisible.value) {
    loginVisible.value = true
    startLoginSlides()
  }
  if (!video.hasAttribute('src')) video.src = video.dataset.src
  video.muted = true
  video.defaultMuted = true
  video.playbackRate = 0.85
  const run = video.play()
  if (run && typeof run.catch === 'function') run.catch(() => {})
}

onMounted(async () => {
  document.addEventListener('visibilitychange', handleLoginSlideVisibility)
  startLoginSlides()
  if (auth.sessionNotice) {
    error.value = auth.sessionNotice
    auth.sessionNotice = ''
  }
  await nextTick()
  if (!landing.value) return
  try {
    const video = loginVideo.value
    if (video && loginSection.value) {
      video.muted = true
      video.defaultMuted = true
      video.playsInline = true
      video.playbackRate = 0.85
      loginObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && entry.intersectionRatio > 0) playLoginVideo()
          else if (!landing.value?.classList.contains('is-programmatic-scroll')) loginVideo.value?.pause()
        })
      }, { threshold: [0, 0.01, 0.12] })
      loginObserver.observe(loginSection.value)
      let scrollAt = 0
      landingScrollHandler = () => {
        const now = performance.now()
        if (now - scrollAt < 120) return
        scrollAt = now
        if (landing.value?.classList.contains('is-programmatic-scroll')) return
        const rect = loginSection.value?.getBoundingClientRect()
        if (rect && rect.top < window.innerHeight * 0.95) playLoginVideo()
        else loginVideo.value?.pause()
      }
      landing.value.addEventListener('scroll', landingScrollHandler, { passive: true })
    }

    void startHeroSequence()

    const keepHairAlive = () => {
      const hair = heroHair.value
      const greet = heroGreet.value
      if (filmOpen.value || document.visibilityState !== 'visible') return
      if (greet?.classList.contains('is-active') && greet.paused && !greet.ended) {
        prepHeroVideo(greet, HERO_GREET_RATE)
        void playWithRetry(greet, { attempts: 3 })
      }
      if (hair?.classList.contains('is-active') && hair.paused) {
        prepHeroVideo(hair, HERO_HAIR_RATE)
        void playWithRetry(hair, { attempts: 3 })
      }
    }
    document.addEventListener('visibilitychange', keepHairAlive)
    landing.value?.addEventListener('pointerdown', keepHairAlive)
    hairKeepAlive = keepHairAlive

    media = gsap.matchMedia()
    media.add({
      all: 'all',
      mobile: '(max-width: 620px)',
      reduceMotion: '(prefers-reduced-motion: reduce)',
    }, ({ conditions }) => {
      const scope = landing.value
      if (!scope) return () => {}

      if (!conditions.reduceMotion) {
        const heroExitScale = conditions.mobile ? 0.98 : 0.965
        const cardTravel = conditions.mobile ? 24 : 44
        const intro = gsap.timeline({ defaults: { ease: 'power2.out' } })
        const nav = scope.querySelector('.hero-nav')
        const left = scope.querySelector('.hero-copy-left')
        const right = scope.querySelector('.hero-copy-right')
        const cue = scope.querySelector('.scroll-cue')
        if (nav) intro.from(nav, { autoAlpha: 0, y: -12, duration: 0.4 })
        if (left) intro.from(left, { autoAlpha: 0, x: -24, duration: 0.45 }, '-=.18')
        if (right) intro.from(right, { autoAlpha: 0, x: 24, duration: 0.45 }, '-=.35')
        if (cue) intro.from(cue, { autoAlpha: 0, y: 8, duration: 0.3 }, '-=.2')
        const transition = gsap.timeline({
          defaults: { ease: 'none' },
          scrollTrigger: {
            scroller: landing.value,
            trigger: loginSection.value,
            start: 'top 96%',
            end: 'top 4%',
            scrub: 0.35,
          },
        })
        transition
          .fromTo(scope.querySelector('.hero-foreground'),
            { autoAlpha: 1, scale: 1, yPercent: 0 },
            { autoAlpha: 0, scale: heroExitScale, yPercent: conditions.mobile ? -1 : -2, duration: 0.78 },
            0)
          .fromTo(heroMedia.value,
            { autoAlpha: 1, scale: 1 },
            { autoAlpha: 0.5, scale: 1.025, duration: 0.9 },
            0)
          .fromTo(loginBg.value,
            { autoAlpha: 0.22, scale: 1.035 },
            { autoAlpha: 1, scale: 1, duration: 1 },
            0)
          .fromTo(loginHaze.value,
            { autoAlpha: 0 },
            { autoAlpha: 1, duration: 0.72 },
            0.12)
          .fromTo(loginNav.value,
            { autoAlpha: 0, y: 16 },
            { autoAlpha: 1, y: 0, duration: 0.45 },
            0.42)
          .fromTo(loginCard.value,
            { autoAlpha: 0, scale: conditions.mobile ? 0.97 : 0.94, y: cardTravel },
            { autoAlpha: 1, scale: 1, y: 0, duration: 0.62, ease: 'power2.out' },
            0.34)
      }

      return () => {}
    }, landing.value)
    ScrollTrigger.refresh()
  } catch (err) {
    console.error('[LandingView] init failed', err)
  }
})
onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleLoginSlideVisibility)
  pauseLoginSlides()
  loginObserver?.disconnect()
  loginVideo.value?.pause()
  scrollTween?.kill()
  landing.value?.classList.remove('is-programmatic-scroll')
  if (landingScrollHandler) landing.value?.removeEventListener('scroll', landingScrollHandler)
  clearGreetWatch()
  const greet = heroGreet.value
  const hair = heroHair.value
  if (greet && onHeroGreetEnded) greet.removeEventListener('ended', onHeroGreetEnded)
  if (hairKeepAlive) {
    document.removeEventListener('visibilitychange', hairKeepAlive)
    landing.value?.removeEventListener('pointerdown', hairKeepAlive)
  }
  greet?.pause()
  hair?.pause()
  onHeroGreetEnded = null
  hairKeepAlive = null
  media?.revert()
})

async function submit(event) {
  if (loading.value) return
  feedback(event?.currentTarget)
  error.value = ''
  success.value = ''
  const formError = validateAuthForm({
    mode: authMode.value,
    name: name.value,
    account: account.value,
    password: password.value,
    confirmPassword: confirmPassword.value,
  })
  if (formError) {
    error.value = formError
    return
  }
  if (authMode.value === 'register' && (!securityQuestion.value || !securityAnswer.value.trim())) {
    error.value = '请选择安全问题并填写答案。'
    return
  }

  loading.value = true
  const isRegister = authMode.value === 'register'
  try {
    if (isRegister) {
      await auth.register({ name:name.value.trim(), account:account.value.trim(), password:password.value, role:role.value, security_question:securityQuestion.value, security_answer:securityAnswer.value.trim() })
    }
    await auth.login({ account: account.value.trim(), password: password.value, role: role.value })
    success.value = isRegister ? '账号创建成功，正在进入工作台…' : ''
    router.push('/dashboard')
  } catch (e) {
    error.value = authErrorMessage(e)
  } finally {
    loading.value = false
  }
}

function showForgotPassword() {
  error.value = ''
  resetAccount.value = account.value
  resetQuestion.value = ''
  resetAnswer.value = ''
  resetNewPassword.value = ''
  resetConfirmPassword.value = ''
  resetError.value = ''
  resetMessage.value = ''
  resetOpen.value = true
}

function closePasswordReset() {
  if (resetLoading.value) return
  resetOpen.value = false
  resetError.value = ''
  resetMessage.value = ''
}

async function resetPassword() {
  resetError.value = ''
  resetMessage.value = ''
  if (!resetQuestion.value || !resetAnswer.value.trim()) {
    resetError.value = '请选择安全问题并填写注册时设置的答案。'
    return
  }
  if (resetNewPassword.value.length < 6) {
    resetError.value = '新密码至少需要 6 位。'
    return
  }
  if (resetNewPassword.value !== resetConfirmPassword.value) {
    resetError.value = '两次输入的新密码不一致。'
    return
  }
  resetLoading.value = true
  try {
    const { data } = await api.post('/auth/reset-password', {
      account: resetAccount.value.trim(),
      security_question: resetQuestion.value,
      security_answer: resetAnswer.value.trim(),
      password: resetNewPassword.value,
    })
    resetMessage.value = data.message || '如果账号与安全问题答案匹配，密码就已重置。'
  } catch (e) {
    resetError.value = authErrorMessage(e)
  } finally {
    resetLoading.value = false
  }
}

</script>

<style scoped>
.watch-film { display:inline-flex;align-items:center;gap:8px;min-height:42px;justify-content:center;padding:0 14px;border:1px solid #fff3;border-radius:28px;font-size:14px;font-weight:600;background:#171325a8;color:#fff8ef;cursor:pointer;transition:background .22s,border-color .22s }
.watch-film:hover,.watch-film:focus-visible {border-color:#ffc38c;background:#462745}
.link-film {padding:0;background:transparent;overflow:visible;border:0;margin:auto;width:min(92vw,1360px,143vh);max-height:90dvh;color:white}
.link-film::backdrop {background:#080311e8;backdrop-filter:blur(12px)}
.link-film video {display:block;width:100%;aspect-ratio:16/9;background:#100c18;border-radius:14px;box-shadow:0 18px 85px #0009}
.film-close {position:absolute;right:4px;bottom:calc(100% + 5px);border:1px solid #fff8;background:#241932;width:36px;height:36px;border-radius:50%;font-size:24px;color:white;cursor:pointer}
@media(max-width:600px){.watch-film span{display:none}.watch-film{width:38px;padding:0;min-height:38px}.hero-nav .hero-nav-right{margin-left:0;gap:6px}}
@media(max-width:370px){
  .hero-nav { left:14px;right:14px }
  .hero-nav-left { gap:4px }
  .hero-nav :deep(.link-wordmark){width:44px}
  .hero-nav :deep(.link-seal){width:32px;height:32px}
  .hero-nav .outline {padding-inline:10px}
}
@media(max-height:450px){.link-film{width:min(90vw,130dvh)}}

.password-reset-hint{margin:0;color:#c4bac9;font-size:13px;line-height:1.6;}
.landing-admin-link {
  position: fixed;
  z-index: 12;
  right: max(12px, env(safe-area-inset-right));
  bottom: max(6px, env(safe-area-inset-bottom));
  padding: 5px 8px;
  border-radius: 4px;
  color: #ded9e3;
  background: rgb(27 23 33 / 72%);
  font: 12px/1.45 system-ui, sans-serif;
  text-decoration: none;
}
.landing-admin-link:hover, .landing-admin-link:focus-visible {
  color: white;
  text-decoration: underline;
}
@media print { .landing-admin-link { display: none; } }

.hero-foreground {
  position: absolute;
  inset: 0;
  z-index: 2;
  transform-origin: center;
}

:deep(.liquid-ether) {
  -webkit-mask-image: linear-gradient(180deg, #000 0 70%, rgba(0, 0, 0, .55) 86%, transparent 100%);
  mask-image: linear-gradient(180deg, #000 0 70%, rgba(0, 0, 0, .55) 86%, transparent 100%);
}

/* GSAP owns the card transform; a CSS transition would delay every frame. */
.login-card {
  transition: max-height .42s cubic-bezier(.16, 1, .3, 1), padding .3s ease;
}

@media (prefers-reduced-motion: reduce) {
  .login-card { transition: none; }
}
</style>
