<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { subscribeMotionPreferences } from '../utils/motionPreferences.js'

// A single light follows the tablet, never the live camera or the recording canvas.
const light = ref(null)
let stop, frame, host
function reset() {
  cancelAnimationFrame(frame)
  frame = 0
  light.value?.style.removeProperty('translate')
}
function point(e) {
  if (frame || e.pointerType !== 'mouse') return
  frame = requestAnimationFrame(() => {
    frame = 0
    const bounds = host.getBoundingClientRect()
    const x = e.clientX - bounds.left - bounds.width / 2
    const y = e.clientY - bounds.top - bounds.height / 2
    light.value.style.translate = (x * .5) + 'px ' + (y * .47) + 'px'
  })
}
function detach() {
  host.removeEventListener('pointermove', point)
  host.removeEventListener('pointerleave', reset)
  reset()
}
onMounted(() => {
  host = light.value.parentElement
  stop = subscribeMotionPreferences(({ finePointer, reducedMotion, visible }) => {
    detach()
    if (finePointer && !reducedMotion && visible) {
      host.addEventListener('pointermove', point, { passive: true })
      host.addEventListener('pointerleave', reset)
    }
  })
})
onBeforeUnmount(() => { detach(); stop?.() })
</script>

<template>
  <div ref="light" class="tablet-glow" aria-hidden="true"></div>
  <svg viewBox="0 0 760 320" class="hall-flourish" aria-hidden="true" fill="none">
    <defs>
      <linearGradient id="flourish-ink">
        <stop stop-color="#ffad88" stop-opacity="0"/>
        <stop offset=".43" stop-color="#ffe6a6"/>
        <stop offset=".76" stop-color="#ffaf81"/>
        <stop offset="1" stop-color="#ffd499" stop-opacity="0"/>
      </linearGradient>
      <path id="chalk-star" d="M0-11Q1-1 9 0 1 1 0 11-1 1-9 0-1-1 0-11" fill="#ffe3a7"/>
    </defs>
    <g class="chalk-swoop" stroke="url(#flourish-ink)" stroke-linecap="round">
      <path pathLength="1" stroke-width="3.6" d="M102 250Q345 187 647 203"/>
      <path pathLength="1" stroke-width="1.6" d="M242 238Q434 203 580 212"/>
    </g>
    <g class="fireflies">
      <use href="#chalk-star" x="98" y="105"/>
      <use href="#chalk-star" x="63" y="149"/>
      <use href="#chalk-star" x="643" y="56"/>
      <use href="#chalk-star" x="674" y="172"/>
      <use href="#chalk-star" x="629" y="208"/>
      <use href="#chalk-star" x="172" y="254"/>
    </g>
    <g fill="#ffd995" opacity=".88">
      <circle v-for="i in 22" :key="i" :cx="64 + i*103 % 646" :cy="i%2 ? 70-(i*17%49) : 256+(i*23%42)" :r=".55 + i%4/3" :style="{'--dust':i}" />
    </g>
  </svg>
</template>

<style scoped>
.tablet-glow,.hall-flourish { position:absolute; pointer-events:none; grid-area:1/1; width:min(92%,1160px,141vh); overflow:visible }
.tablet-glow { width:min(55%,780px); aspect-ratio:1.65; background:radial-gradient(ellipse,#f7a6801e,#b16eac0d 44%,transparent 70%); transition:translate .6s ease-out }
.fireflies { filter:drop-shadow(0 0 6px #ffb463bc) }
.fireflies use { transform-box:fill-box; transform-origin:center }
.fireflies use:nth-child(2n) { scale:.52 }
@media(prefers-reduced-motion:no-preference) {
  html[data-link-motion=full] .chalk-swoop path { stroke-dasharray:1; animation:chalk-draw .8s .37s cubic-bezier(.25,.65,.3,1) backwards }
  html[data-link-motion=full] .chalk-swoop path + path { animation-delay:.66s }
  html[data-link-motion=full] .fireflies use { animation:chalk-light 3.3s ease-in-out infinite alternate }
  html[data-link-motion=full] .fireflies use:nth-child(2n) { animation-delay:-2.4s }
  html[data-link-motion=full] .fireflies use:nth-child(3n) { animation-delay:-4s }
  html[data-link-motion=full] .hall-flourish circle { animation:chalk-float 6s calc(var(--dust)*-.63s) ease-in-out infinite }
}
@keyframes chalk-draw {from{stroke-dashoffset:1}}
@keyframes chalk-light {0%{opacity:.34;transform:scale(.65)}55%{opacity:1;transform:scale(1.25) rotate(16deg)}100%{transform:scale(.92)}}
@keyframes chalk-float {0%,100%{opacity:0}50%{opacity:.9;transform:translate(14px,-26px)}}
</style>
