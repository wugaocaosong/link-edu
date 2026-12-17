<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useReducedMotion } from '../utils/useReducedMotion.js'

const props = defineProps({ action: { type: String, required: true }, background: String })
const emit = defineEmits(['finish'])
const watering = props.action === 'water'
const reduced = useReducedMotion()
const elapsed = ref(0)
const clamped = x => Math.max(0, Math.min(1, x))
const smooth = x => clamped(x) ** 2 * (3 - 2 * clamped(x))

// The tool turns around its mouth. The last particles leave before it lifts.
const opacity = computed(() => smooth(elapsed.value / 240) * smooth((1990 - elapsed.value) / 320))
const tilt = computed(() => smooth((elapsed.value - 80) / 420) * smooth((1830 - elapsed.value) / 440))
const angle = computed(() => -(watering ? 54 : 63) * tilt.value)
const sway = computed(() => {
  const t = Math.max(0, elapsed.value - 700)
  return reduced.value ? 0 : Math.sin(t * .009) * 4 * Math.exp(-t / 580) * smooth((2140 - elapsed.value) / 300)
})
const drops = Array.from({ length: watering ? 36 : 17 }, (_, i) => ({
  start: 465 + i * (watering ? 26 : 55),
  duration: 310 + (i % 5) * 16,
  landing: 191 + i * 13 % 40,
  size: watering ? 1.4 + i % 3 * .42 : 2.5 + i % 3 * .55,
  i,
}))

// Ballistic flight in artwork coordinates followed by a short, damped bounce on the soil.
const particles = computed(() => drops.map(drop => {
  const progress = (elapsed.value - drop.start) / drop.duration
  const t = clamped(progress)
  const bounce = clamped((progress - 1) * 2.4)
  const drift = drop.i % 2 ? -1 : 1
  return {
    ...drop,
    x: 278 + (drop.landing - 278) * t + drift * bounce * 10,
    y: 115 + 14 * t + 78 * t * t - 4 * bounce * (1 - bounce) * (watering ? 14 : 6),
    opacity: smooth(t * 6) * (1 - bounce ** 2),
  }
}).filter(drop => drop.opacity > 0))

let frame, timer
function stop() {
  cancelAnimationFrame(frame)
  clearTimeout(timer)
}
function play() {
  stop()
  if (reduced.value) {
    elapsed.value = 1090
    timer = setTimeout(() => emit('finish'), 540)
    return
  }
  const start = performance.now()
  function draw(now) {
    elapsed.value = now - start
    if (elapsed.value >= 2140) emit('finish')
    else frame = requestAnimationFrame(draw)
  }
  frame = requestAnimationFrame(draw)
}
onMounted(play)
watch(reduced, play)
onBeforeUnmount(stop)
</script>

<template>
  <svg class="plant-pour" viewBox="0 0 460 394" aria-hidden="true">
    <defs>
      <clipPath id="plant-leaf-left">
        <path d="M105 153 Q104 119 153 123 Q207 141 152 232 Q137 199 105 153Z"/>
      </clipPath>
      <clipPath id="plant-leaf-right">
        <path d="M231 151 Q240 136 268 159 Q280 187 263 227 Q219 193 231 151Z"/>
      </clipPath>
      <!-- Tight silhouettes hide the matte between the spout, handle and jar. -->
      <clipPath id="plant-can">
        <path clip-rule="evenodd" d="M36 160 C51 57 138 9 218 83 C224 20 482 10 513 80 L511 101 L535 253 L684 168 Q704 60 755 62 C855 52 932 288 753 219 L567 451 Q581 541 556 545 Q265 627 173 501 L169 463 Q75 436 34 220Z M202 137 C145 47 36 159 111 290 Q141 350 183 364Z"/>
      </clipPath>
      <clipPath id="plant-bag">
        <path d="M70 120 L190 29 L317 44 L411 34 L515 102 L488 195 L472 237 L506 338 L516 464 L509 503 L549 690 L493 710 L127 767 L28 691 L64 454 L59 371 L100 225Z"/>
      </clipPath>
      <radialGradient id="soil-grain" cx=".3" cy=".25" r=".75">
        <stop stop-color="#ffdfa2"/><stop offset=".65" stop-color="#b67537"/><stop offset="1" stop-color="#58351b"/>
      </radialGradient>
    </defs>
    <g v-for="(side, i) in ['left','right']" :key="side"
       :transform="i ? `rotate(${sway} 234 138)` : `rotate(${-sway} 135 124)`">
      <image :href="background" width="1672" height="941" :clip-path="`url(#plant-leaf-${side})`"
        :opacity="smooth((elapsed - 680) / 200) * smooth((2140 - elapsed) / 240)"
        :style="{filter: 'brightness(1.16) saturate(1.12)'}"/>
    </g>
    <g :opacity="opacity" :transform="`translate(278 115) rotate(${angle})`">
      <g v-if="watering" transform="scale(-.19 .19) translate(-798 -148)" class="plant-tool">
        <image href="/assets/desk/archive-watering-can.png" width="905" height="590" clip-path="url(#plant-can)"/>
      </g>
      <g v-else transform="scale(-.17 .17) translate(-499 -135)" class="plant-tool">
        <image href="/assets/desk/archive-fertilizer.png" width="577" height="775" clip-path="url(#plant-bag)"/>
      </g>
    </g>
    <g v-if="watering" :opacity="smooth((elapsed - 500) / 300) * smooth((1700 - elapsed) / 340)">
      <path d="M278 115 Q227 123 208 207 M285 113 Q239 135 228 204 M272 112 Q222 118 193 205"
            fill="none" stroke="#d6f6fa" stroke-linecap="round" stroke-width="1.7" opacity=".58"/>
      <ellipse cx="211" cy="208" :rx="19 + sway" ry="3" fill="#a8e1e648" stroke="#d6fff997" stroke-width="1.1"/>
    </g>
    <circle v-for="drop in particles" :key="drop.i" :cx="drop.x" :cy="drop.y" :r="drop.size"
            :fill="watering ? '#91e1ee' : 'url(#soil-grain)'" :stroke="watering ? '#ebffff' : '#71462c'"
            stroke-width=".65" :opacity="drop.opacity"/>
    <g v-if="watering" :opacity="smooth((elapsed - 785) / 300) * smooth((2140 - elapsed) / 340)">
      <circle v-for="(pt,i) in [[159,190],[149,181],[259,206],[271,176]]" :key="i" :cx="pt[0]" :cy="pt[1]+sway"
        :r="i%2 ? 1.9 : 3.4" fill="#a7ffeb9c" stroke="#e2fffbb5" stroke-width="1"/>
    </g>
  </svg>
</template>

<style scoped>
.plant-pour { position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible }
.plant-tool { filter:drop-shadow(2px 16px 15px #2d150f59) }
</style>
