<script setup>
import SceneLink from './SceneLink.vue'
import { computed, ref, useId, onMounted } from 'vue'
import { DESK_SKILLS } from '../services/courseDesk.js'
const destinations = [
  { edge: 'up', label: '标签墙', to: '/dashboard' },
  { edge: 'left', label: '档案袋', to: '/ai-review' },
  { edge: 'right', label: '小书架', to: '/resources' },
  { edge: 'down', label: '演绎厅', to: '/classroom' },
]
const props = defineProps({ selected: String, available: { type: Array, default: () => [] } })
const emit = defineEmits(['select'])
const root = ref(null)
onMounted(() => {
  const tablet = new Image()
  tablet.src = '/assets/desk/hall-tablet.webp'
})
const hovered = ref(null), failed = ref(false), uid = useId().replace(/[^a-z0-9]/gi,'')
const enabled = id => props.available.includes(id)
const guideSkillId = computed(() => DESK_SKILLS.filter(skill => enabled(skill.id)).sort((a,b) => (a.x-50)**2+(a.y-50)**2-(b.x-50)**2-(b.y-50)**2)[0]?.id)
const illuminated = computed(() => hovered.value || props.selected)
const select = id => { if (enabled(id)) { root.value.querySelector('[data-skill="'+id+'"]').focus(); emit('select', id) } }
function move(event, index) {
  if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return
  event.preventDefault()
  const buttons = [...event.currentTarget.parentElement.querySelectorAll('button:not(:disabled)')]
  const i = buttons.indexOf(event.currentTarget)
  const next = event.key === 'Home' ? 0 : event.key === 'End' ? buttons.length - 1 : (i + (['ArrowLeft','ArrowUp'].includes(event.key) ? -1 : 1) + buttons.length) % buttons.length
  buttons[next]?.focus()
}
</script>
<template>
  <div ref="root" class="course-desk" :class="{'course-desk--fallback': failed}" data-testid="course-desk">
    <div class="course-desk__stage">
    <img class="course-desk__texture" src="/assets/desk/prep-desk.png" width="1672" height="941" alt="铺有教案本、黑板、投影仪和教学文具的备课桌" fetchpriority="high" @error="failed = true" />
    <div v-if="!failed" class="desk-daylight" aria-hidden="true">
      <div class="desk-rays"></div>
      <div class="desk-lens" :class="{show: hovered==='专项03'}"></div>
      <i v-for="n in 13" :key="n" :style="{
        left:(32 + (n * 29) % 65) + '%', top:((n * 17) % 75 + 8) + '%',
        animationDelay: (-n * 1.9) + 's', animationDuration: (7 + n % 5) + 's'
      }"></i>
      <svg viewBox="0 0 1000 563" preserveAspectRatio="none" fill="none">
        <path class="desk-glint" d="M756 406 Q764 378 789 376 Q797 376 799 382" stroke="#fff6d6" stroke-width="2.2" pathLength="1"/>
        <path class="desk-glint ink" d="M509 279 Q541 264 559 279T606 282" stroke="#98552e" stroke-width="1.4" pathLength="1"/>
        <path v-if="hovered==='专项02'" class="chalk-stroke" stroke="#fff1d9" stroke-width="1.5" pathLength="1" d="m265 129 10 -11 8 6 8 -23 13 21 10 -9 9 10"/>
        <g v-if="hovered==='专项07'" class="ring" stroke="#fff2c0" stroke-linecap="round" stroke-width="2">
          <path d="M744 392q-7 9 -3 19m-4-24q-10 12-5 27M814 392q7 9 3 19m4-24q10 12 5 27"/>
        </g>
      </svg>
    </div>
    <svg v-if="!failed" class="course-desk__objects" viewBox="0 0 1000 563" preserveAspectRatio="none" aria-hidden="true">
      <defs><filter :id="`${uid}-glow`"><feGaussianBlur stdDeviation="2" /></filter>
        <clipPath v-for="skill in DESK_SKILLS" :id="`${uid}-${skill.id}`" :key="skill.id"><polygon :points="skill.points" /></clipPath>
      </defs>
      <g v-for="skill in DESK_SKILLS" :key="skill.id" :data-tour-object="skill.id===guideSkillId?'true':undefined" :class="{ 'is-lit': illuminated === skill.id && enabled(skill.id), 'is-disabled': !enabled(skill.id) }">
        <image class="desk-object-light" href="/assets/desk/prep-desk.png" width="1000" height="563" :clip-path="`url(#${uid}-${skill.id})`" />
        <polygon class="desk-object-halo" :points="skill.points" pathLength="100" :filter="`url(#${uid}-glow)`" />
        <polygon class="desk-object-edge" :points="skill.points" />
        <polygon class="desk-object-hit" :points="skill.points" @pointerenter="hovered = enabled(skill.id) ? skill.id : null" @pointerleave="hovered = null" @click="select(skill.id)" />
      </g>
    </svg>
    <div class="course-desk__labels" role="group" aria-label="选择教学技能">
      <button v-for="(skill,i) in DESK_SKILLS" :key="skill.id" :data-skill="skill.id" :data-tour="skill.id===guideSkillId?'courses':undefined" type="button" :style="{'--x':`${skill.x}%`, '--y':`${skill.y}%`}" :class="{'is-selected': selected === skill.id, 'is-lit': illuminated === skill.id && enabled(skill.id)}" :disabled="!enabled(skill.id)" :aria-pressed="selected === skill.id" :aria-label="`${skill.label} · ${skill.object}${enabled(skill.id) ? '' : '（暂无匹配课程）'}`" @focus="hovered = skill.id" @blur="hovered = null" @pointerenter="hovered = skill.id" @pointerleave="hovered = null" @keydown="move($event, i)" @click="select(skill.id)">{{ skill.label }}</button>
    </div>
    </div>
    <nav class="desk-directions" aria-label="办公桌方向导航">
      <SceneLink v-for="dest in destinations" :key="dest.edge" :class="dest.edge" :to="dest.to" :direction="dest.edge" :aria-label="dest.label">
        <img src="/assets/desk/wood-arrow.webp" alt="" />
      </SceneLink>
    </nav>
  </div>
</template>
<style scoped>
.desk-directions { position:absolute; inset:0; z-index:2; pointer-events:none; }
.desk-directions a { position:absolute; display:grid; place-items:center; width:clamp(52px,5vw,80px); height:clamp(52px,5vw,80px); pointer-events:auto; color:#392412; }
.desk-directions img { position:absolute; width:100%; transform:rotate(var(--angle,0deg)); filter:drop-shadow(0 3px 3px #29170880); transition:scale .18s; }
.desk-directions span { position:relative; font-size:clamp(11px,.85vw,14px); font-weight:800; }
.desk-directions a:hover img,.desk-directions a:focus-visible img { scale:1.08; }
.desk-directions .left { left:4px; top:50%; translate:0 -50%; }
.desk-directions .right { right:4px; top:50%; translate:0 -50%; --angle:180deg; }
.desk-directions .up,.desk-directions .down { left:50%; translate:-50% 0; }
.desk-directions .up { top:2px; --angle:90deg; }
.desk-directions .down { bottom:2px; --angle:-90deg; }
@media(max-width:700px){.desk-directions { bottom:auto; aspect-ratio:1672/941; }}

.course-desk { position:relative; isolation:isolate; width:100%; height:100%; overflow:hidden; background:#3b2c2a; }
.course-desk::before { content:""; position:absolute; inset:-20px; background:linear-gradient(#24182744,#24182744),url("/assets/desk/prep-desk.png") center/cover; filter:blur(18px); }
.course-desk__stage { position:absolute; inset:0; }
.course-desk__labels button { white-space:nowrap; }
.course-desk__texture,.course-desk__objects { position:absolute; inset:0; width:100%; height:100%; object-fit:fill; }
.course-desk__objects { pointer-events:none; }
.desk-object-light { opacity:0; filter:brightness(1.22) saturate(1.08); transition:opacity .22s; }
.desk-object-edge,.desk-object-halo { fill:none; stroke:#ffd18a; stroke-width:1.5; stroke-linejoin:round; opacity:0; transition:opacity .22s; }
.desk-object-halo { stroke-width:5; }
.desk-object-hit { fill:transparent; pointer-events:all; cursor:pointer; }
.is-disabled .desk-object-hit { pointer-events:none; }
.is-lit .desk-object-light { opacity:.7; }
.is-lit .desk-object-edge,.is-lit .desk-object-halo { opacity:1; }
.course-desk__labels { position:absolute; inset:0; pointer-events:none; }
.course-desk__labels button { position:absolute; left:var(--x); top:var(--y); transform:translate(-50%,-50%); pointer-events:auto; border:0; color:#fff4df; background:#261b2bce; border-radius:20px; padding:7px 14px; font-size:clamp(12px,1.3vw,18px); font-weight:650; min-height:36px; box-shadow:0 2px 12px #1d12132b; transition:transform .22s cubic-bezier(.2,.8,.2,1),background .22s; }
.course-desk__labels button:hover,.course-desk__labels button:focus-visible { background:#f8c07f; color:#34213e; transform:translate(-50%,calc(-50% - 3px)); }
.course-desk__labels button:focus-visible { outline:3px solid white; outline-offset:3px; }
.course-desk__labels button.is-selected { background:#f6bd7e; color:#302033; }
.course-desk__labels button:disabled { opacity:.42; cursor:default; }
.course-desk--fallback { min-height:240px; aspect-ratio:auto; }
.course-desk--fallback .course-desk__texture { display:none; }
.course-desk--fallback .course-desk__labels { position:relative; display:flex; flex-wrap:wrap; gap:12px; padding:30px; }
.course-desk--fallback .course-desk__labels button { position:static; transform:none; }
@media(prefers-reduced-motion:reduce) { .course-desk * { transition:none!important; } }
/* The beams and glints follow the same 1000 × 563 coordinates as the hit polygons. */
.desk-daylight {display:none;pointer-events:none;position:absolute;inset:0;overflow:hidden}
.desk-daylight svg {width:100%;height:100%;position:absolute;inset:0}
@media(min-width:701px) {
  .course-desk .course-desk__labels button[data-skill="专项04"] {top:max(10%,78px)}
}
@media(min-width:701px) and (prefers-reduced-motion:no-preference) {
  [data-link-motion=full] .desk-daylight {display:block}
  .desk-rays {
    position:absolute;inset:0 -5% 16% 28%;mix-blend-mode:screen;
    background:linear-gradient(124deg,transparent 30%,#ffedb71c 37%,transparent 46%,#ffeaaf31 52%,transparent 62%);
    mask-image:linear-gradient(transparent,#000 22%,#000 52%,transparent);
    animation:sunlight 10s ease-in-out infinite alternate;
  }
  .desk-lens {position:absolute;left:48.8%;top:18%;width:14%;height:12%;background:radial-gradient(ellipse at 0 52%,#fffbe6cd,#fff4cd47 35%,transparent 70%);transform-origin:left center;animation:lens 6s infinite alternate ease-in-out}
  .desk-lens.show {width:25%;opacity:1;animation:none}
  .desk-daylight i {position:absolute;display:block;width:3px;height:3px;border-radius:50%;box-shadow:0 0 4px #ffe6a8;background:#fff5d6;animation:mote 10s linear infinite}
  .desk-daylight i:nth-of-type(odd) {width:2px;height:2px}
  .desk-glint {stroke-dasharray:.18 1.25;animation:catch-light 8s ease-in-out infinite}
  .desk-glint.ink {stroke-dasharray:1;animation:write-ink 12s infinite}
  .chalk-stroke {stroke-dasharray:1;animation:write-ink 2s ease-out both}
  .ring {transform-origin:78% 71%;animation:bell-note .65s ease-out 2 both}
}
@keyframes sunlight {from{opacity:.38;transform:translateX(-4%)}to{opacity:.95;transform:translateX(3%)}}
@keyframes lens {from{opacity:.3;transform:scaleX(.68)}to{opacity:.9;transform:scaleX(1.16)}}
@keyframes mote {0%,100%{opacity:0}25%,75%{opacity:.8}50%{transform:translate(10px,-18px);opacity:.45}100%{transform:translate(-12px,-43px)}}
@keyframes catch-light {0%,60%{opacity:0;stroke-dashoffset:.2}68%{opacity:1}79%,100%{opacity:0;stroke-dashoffset:-1}}
@keyframes write-ink {0%{stroke-dashoffset:1;opacity:0}12%,42%{stroke-dashoffset:0;opacity:.65}65%,100%{opacity:0}}
@keyframes bell-note {from{opacity:.95;transform:scale(.96)}to{opacity:0;transform:scale(1.21)}}
</style>
