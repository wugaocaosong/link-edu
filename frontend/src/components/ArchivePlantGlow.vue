<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { musicPanel } from '../services/studioMusic.js';

const props = defineProps({
  sceneElement: { type: Object, default: null },
  completedLessons: { type: Array, default: () => [] },
  lessonsLoaded: { type: Boolean, default: false },
});
const overlay = ref(null);
const interactionOverlay = ref(null);
const overlayScale = ref(1);
const careStorageKey = 'link.archive.plant-care.v1';
const careMenuOpen = ref(false);
const careAnimation = ref('');
const careAnimationRunId = ref(0);
const careLedger = ref(readCareLedger());
const careStatus = ref('');
let resizeObserver;
let careAnimationTimer;
let careMenuCloseTimer;

function keepCareMenuOpen() {
  clearTimeout(careMenuCloseTimer);
  careMenuCloseTimer = null;
  careMenuOpen.value = true;
}

function scheduleCareMenuClose() {
  if (careMenuCloseTimer || careAnimation.value) return;
  careMenuCloseTimer = setTimeout(() => {
    careMenuCloseTimer = null;
    if (!interactionOverlay.value?.querySelector(':focus-visible')) careMenuOpen.value = false;
  }, 320);
}

function isInsidePlant(clientX, clientY) {
  const scene = props.sceneElement;
  const background = scene?.querySelector(':scope > .archive-scene-base');
  const rect = background?.getBoundingClientRect();
  if (!rect?.width || !rect?.height) return false;
  const sourceWidth = background.naturalWidth || 3344;
  const sourceHeight = background.naturalHeight || 1882;
  const fitScale = Math.max(rect.width / sourceWidth, rect.height / sourceHeight);
  const offsetX = (rect.width - sourceWidth * fitScale) / 2;
  const offsetY = (rect.height - sourceHeight * fitScale) / 2;
  const designX = ((clientX - rect.left - offsetX) / fitScale) * 1672 / sourceWidth;
  const designY = ((clientY - rect.top - offsetY) / fitScale) * 941 / sourceHeight;

  // Generous hover bounds around the plant leaves, pot, and saucer in the scene artwork.
  return designX >= -8 && designX <= 455 && designY >= -8 && designY <= 405;
}

function handleScenePointerMove(event) {
  const card = interactionOverlay.value?.querySelector('.archive-plant-care-actions');
  const cardRect = card?.getBoundingClientRect();
  const overCard = cardRect && event.clientX >= cardRect.left && event.clientX <= cardRect.right
    && event.clientY >= cardRect.top && event.clientY <= cardRect.bottom;
  if (overCard || isInsidePlant(event.clientX, event.clientY)) keepCareMenuOpen();
  else if (careMenuOpen.value) scheduleCareMenuClose();
}

function readCareLedger() {
  try {
    const value = JSON.parse(localStorage.getItem(careStorageKey) || 'null');
    if (value && typeof value === 'object' && value.used && typeof value.used === 'object') return value;
  } catch {}
  return { initialized: false, used: {} };
}

function persistCareLedger() {
  try { localStorage.setItem(careStorageKey, JSON.stringify(careLedger.value)); } catch {}
}

function lessonId(lesson) {
  const id = lesson?.session_id ?? lesson?.id;
  return id == null ? '' : String(id);
}

const pendingLessons = computed(() => props.completedLessons.filter(lesson => {
  const id = lessonId(lesson);
  return id && !careLedger.value.used[id];
}));
const caredLessonCount = computed(() => Object.values(careLedger.value.used).filter(value => value?.kind === 'water' || value?.kind === 'fertilizer').length);

watch(() => [props.lessonsLoaded, ...props.completedLessons.map(lessonId)], ([loaded, ...ids]) => {
  if (!loaded || !ids.length) return;
    const validIds = [...new Set(ids.filter(Boolean))].sort((a, b) => Number(a) - Number(b));
  if (!careLedger.value.initialized) {
    // Existing history is treated as already seen, with the latest completed lesson
    // available as the first care interaction after this feature is introduced.
    const used = { ...careLedger.value.used };
    validIds.slice(0, -1).forEach(id => { used[id] ||= { kind: 'seen' }; });
    careLedger.value = { initialized: true, used };
    persistCareLedger();
    return;
  }
}, { immediate: true });

function careForPlant(kind) {
  if (careAnimation.value) return;
  keepCareMenuOpen();
  const lesson = pendingLessons.value[0];
  if (lesson) {
    const id = lessonId(lesson);
    careLedger.value = {
      ...careLedger.value,
      used: { ...careLedger.value.used, [id]: { kind, at: Date.now() } },
    };
    persistCareLedger();
  }
  careMenuOpen.value = true;
  careAnimation.value = kind;
  careAnimationRunId.value += 1;
  clearTimeout(careAnimationTimer);
  careStatus.value = kind === 'water' ? '正在浇水…' : '正在施肥…';
  careAnimationTimer = setTimeout(() => {
    careAnimation.value = '';
    careStatus.value = (kind === 'water' ? '浇水完成' : '施肥完成') + (lesson ? ' · 已记录本节养护' : ' · 日常养护');
    if (!interactionOverlay.value?.matches(':hover')) scheduleCareMenuClose();
  }, 2400);
}

function closeCareMenuOnBlur(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) careMenuOpen.value = false;
}

function placeOverlay() {
  const scene = props.sceneElement;
  if (!scene || !overlay.value) return;
  const sceneRect = scene.getBoundingClientRect();
  const background = scene.querySelector(':scope > .archive-scene-base');
  const imageRect = background?.getBoundingClientRect();
  if (!imageRect?.width || !imageRect?.height) return;

  // Keep the source-pixel SVG exactly aligned with the centered object-fit: cover image.
  const sourceWidth = background.naturalWidth || 1672;
  const sourceHeight = background.naturalHeight || 941;
  const designWidth = 1672;
  const designHeight = 941;
  const pixelRatio = sourceWidth / designWidth;
  const imageScale = Math.max(imageRect.width / sourceWidth, imageRect.height / sourceHeight);
  const scale = imageScale * pixelRatio;
  overlay.value.style.left = `${imageRect.left - sceneRect.left + (imageRect.width - designWidth * scale) / 2}px`;
  overlay.value.style.top = `${imageRect.top - sceneRect.top + (imageRect.height - designHeight * scale) / 2}px`;
  overlay.value.style.width = `${designWidth * scale}px`;
  overlay.value.style.height = `${designHeight * scale}px`;
  if (interactionOverlay.value) {
    interactionOverlay.value.style.left = overlay.value.style.left;
    interactionOverlay.value.style.top = overlay.value.style.top;
    interactionOverlay.value.style.width = overlay.value.style.width;
    interactionOverlay.value.style.height = overlay.value.style.height;
    overlayScale.value = scale;
  }
}

onMounted(() => {
  resizeObserver = new ResizeObserver(placeOverlay);
  if (props.sceneElement) {
    resizeObserver.observe(props.sceneElement);
    props.sceneElement.addEventListener('pointermove', handleScenePointerMove);
    props.sceneElement.addEventListener('pointerleave', scheduleCareMenuClose);
  }
  placeOverlay();
});

watch(() => props.sceneElement, (scene, previous) => {
  if (previous) {
    resizeObserver?.unobserve(previous);
    previous.removeEventListener('pointermove', handleScenePointerMove);
    previous.removeEventListener('pointerleave', scheduleCareMenuClose);
  }
  if (scene) {
    resizeObserver?.observe(scene);
    scene.addEventListener('pointermove', handleScenePointerMove);
    scene.addEventListener('pointerleave', scheduleCareMenuClose);
  }
  placeOverlay();
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  props.sceneElement?.removeEventListener('pointermove', handleScenePointerMove);
  props.sceneElement?.removeEventListener('pointerleave', scheduleCareMenuClose);
  clearTimeout(careAnimationTimer);
  clearTimeout(careMenuCloseTimer);
});
</script>

<template>
  <svg ref="overlay" class="archive-plant-glow" viewBox="0 0 1672 941" role="group" aria-label="档案袋场景互动">
    <g class="speaker-hotspot" role="button" tabindex="0" aria-label="小音箱，设置背景音乐" aria-haspopup="dialog"
       @click="musicPanel=true" @keydown.enter.prevent="musicPanel=true" @keydown.space.prevent="musicPanel=true">
      <title>背景音乐</title>
      <path d="M1248 28 Q1250 23 1258 24 L1309 20 L1387 42 Q1395 45 1394 53 L1387 207 Q1387 215 1380 217 L1310 227 L1228 198 Q1220 195 1221 185 L1225 171 L1248 165 Z"/>
    </g>
    <defs>
      <filter id="archive-plant-glow-blur" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="4" />
      </filter>
    </defs>
    <!-- Trace only the visible outside edge: foliage, pot silhouette, and the saucer's exposed rim. -->
    <g class="archive-plant-contour" :class="[`is-${careAnimation}`, { 'has-grown': caredLessonCount > 0, 'is-hovered': careMenuOpen }]" aria-hidden="true">
      <g :key="`leaves-${careAnimationRunId}`" class="archive-plant-leaves">
      <path class="archive-plant-halo" filter="url(#archive-plant-glow-blur)" d="M 42,0 C 48,14 57,21 69,25 C 77,12 89,9 101,15 C 112,4 127,7 137,19 C 150,8 164,11 176,24 C 189,13 204,14 216,26 C 231,15 246,19 259,32 C 273,20 289,23 302,38 C 317,27 332,30 344,45 C 360,35 376,41 389,57 C 404,48 418,54 429,70 C 441,86 435,100 424,111 C 438,127 435,141 423,152 C 435,167 432,181 420,191 C 432,206 427,219 415,230 C 401,226 385,208 373,192 C 367,210 353,221 340,218 C 326,215 315,198 307,184 C 300,204 286,217 272,218 C 256,216 245,196 237,181 C 230,199 217,212 204,211 C 190,210 178,193 169,177 C 162,196 151,207 138,208 C 123,207 113,191 106,176 C 98,195 87,207 76,207 C 63,203 56,188 52,177 C 43,198 39,220 39,240 C 36,267 44,295 57,316 C 43,311 29,297 20,281 C 12,266 12,249 5,237 C -3,226 -1,212 9,201 C 0,192 1,180 9,169 C 0,158 1,146 11,136 C 2,126 3,112 13,102 C 4,91 6,78 18,68 C 9,58 12,46 23,39 C 16,30 18,18 31,13 C 25,6 31,0 42,0" />
      <path class="archive-plant-edge" d="M 42,0 C 48,14 57,21 69,25 C 77,12 89,9 101,15 C 112,4 127,7 137,19 C 150,8 164,11 176,24 C 189,13 204,14 216,26 C 231,15 246,19 259,32 C 273,20 289,23 302,38 C 317,27 332,30 344,45 C 360,35 376,41 389,57 C 404,48 418,54 429,70 C 441,86 435,100 424,111 C 438,127 435,141 423,152 C 435,167 432,181 420,191 C 432,206 427,219 415,230 C 401,226 385,208 373,192 C 367,210 353,221 340,218 C 326,215 315,198 307,184 C 300,204 286,217 272,218 C 256,216 245,196 237,181 C 230,199 217,212 204,211 C 190,210 178,193 169,177 C 162,196 151,207 138,208 C 123,207 113,191 106,176 C 98,195 87,207 76,207 C 63,203 56,188 52,177 C 43,198 39,220 39,240 C 36,267 44,295 57,316 C 43,311 29,297 20,281 C 12,266 12,249 5,237 C -3,226 -1,212 9,201 C 0,192 1,180 9,169 C 0,158 1,146 11,136 C 2,126 3,112 13,102 C 4,91 6,78 18,68 C 9,58 12,46 23,39 C 16,30 18,18 31,13 C 25,6 31,0 42,0" />
      </g>
      <path class="archive-plant-halo" filter="url(#archive-plant-glow-blur)" d="M 109,207 C 128,211 151,213 174,213 C 220,213 265,209 310,205 M 109,207 C 99,214 93,225 94,240 C 97,270 101,303 107,332 C 111,350 120,359 140,364 C 174,372 241,371 272,364 C 288,360 297,350 301,332 C 307,301 310,270 311,238 C 312,224 307,213 300,206" />
      <path class="archive-plant-edge" d="M 109,207 C 128,211 151,213 174,213 C 220,213 265,209 310,205 M 109,207 C 99,214 93,225 94,240 C 97,270 101,303 107,332 C 111,350 120,359 140,364 C 174,372 241,371 272,364 C 288,360 297,350 301,332 C 307,301 310,270 311,238 C 312,224 307,213 300,206" />
      <path class="archive-plant-halo" filter="url(#archive-plant-glow-blur)" d="M 111,318 C 100,326 84,332 72,342 C 63,350 67,360 80,369 C 105,385 156,389 211,388 C 267,387 318,377 340,361 C 353,352 353,344 341,338 C 331,332 319,328 312,319" />
      <path class="archive-plant-edge" d="M 111,318 C 100,326 84,332 72,342 C 63,350 67,360 80,369 C 105,385 156,389 211,388 C 267,387 318,377 340,361 C 353,352 353,344 341,338 C 331,332 319,328 312,319" />
      <g v-if="careAnimation==='water'" :key="`water-${careAnimationRunId}`" class="archive-plant-water-effects" aria-hidden="true">
        <!-- Reuse the approved archive-scene artwork; the rose faces the pot on the right. -->
        <g class="archive-watering-can-art">
          <image href="/assets/desk/archive-watering-can.png" x="75" y="81" width="190" height="124" preserveAspectRatio="none" />
        </g>
        <path class="archive-water-stream-bed" d="M248 98 C259 124 267 174 278 207"/>
        <path class="archive-water-stream" d="M248 98 C259 124 267 174 278 207"/>
        <path class="archive-water-stream archive-water-stream--fine" d="M248 98 C259 124 267 174 278 207"/>
        <circle v-for="drop in 5" :key="drop" class="archive-water-drop" :class="`drop-${drop}`" :cx="248 + drop * 5.5" :cy="98 + drop * 16" :r="3.2 + (drop % 2)" />
        <ellipse class="archive-water-ripple" cx="278" cy="210" rx="16" ry="3.8"/>
        <circle v-for="splash in 4" :key="`splash-${splash}`" class="archive-water-splash" :class="`splash-${splash}`" :cx="266 + splash * 6" cy="207" r="2.8"/>
        <circle class="archive-leaf-dew dew-one" cx="132" cy="105" r="3.3"/>
        <circle class="archive-leaf-dew dew-two" cx="275" cy="147" r="2.8"/>
        <circle class="archive-leaf-dew dew-three" cx="82" cy="190" r="2.5"/>
      </g>
      <g v-if="careAnimation==='fertilizer'" :key="`fertilizer-${careAnimationRunId}`" class="archive-plant-fertilizer-effects" aria-hidden="true">
        <g class="archive-fertilizer-bag-art">
          <image href="/assets/desk/archive-fertilizer.png" x="77" y="69" width="120" height="161" preserveAspectRatio="none" />
        </g>
        <path class="archive-fertilizer-pour" d="M184 94 C210 116 246 163 270 207"/>
        <circle v-for="i in 9" :key="i" class="archive-fertilizer-grain" :class="`grain-${i}`" cx="184" cy="94" :r="3.2 + (i % 3) * .55" :style="{ '--fert-x': `${72 + i * 2}px`, '--fert-y': `${108 + (i % 4) * 4}px`, '--fert-delay': `${0.2 + i * 0.08}s` }"/>
        <path class="archive-fertilizer-dust" d="M252 218q18-10 34 0"/>
        <path class="archive-fertilizer-spark" d="M246 202v12m-6-6h12M286 199v10m-5-5h10"/>
      </g>
      <path class="archive-plant-hit" d="M 42,0 C 47,15 56,23 69,25 C 77,13 89,10 101,15 C 112,4 126,7 137,19 C 149,8 164,11 176,24 C 188,13 203,14 216,26 C 230,15 245,18 259,32 C 272,20 288,23 302,38 C 315,27 331,30 344,45 C 359,35 375,40 389,57 C 403,48 418,54 429,69 C 441,85 435,99 424,111 C 438,126 435,140 423,152 C 435,166 432,180 420,191 C 431,205 427,219 415,230 C 402,226 387,210 373,192 C 366,210 353,220 340,218 C 326,215 315,199 307,184 C 299,204 286,217 272,218 C 256,216 245,196 237,181 C 230,199 217,212 204,211 C 190,210 178,193 169,177 C 162,196 151,207 138,208 C 123,207 113,191 106,176 C 98,195 87,207 76,207 C 64,204 57,190 52,177 C 43,198 39,220 39,240 C 36,269 45,298 57,316 C 42,311 29,297 20,281 C 12,266 13,248 5,237 C -3,226 -1,212 9,201 C 0,192 1,180 9,169 C 0,158 1,146 11,136 C 2,126 3,112 13,102 C 4,91 6,78 18,68 C 9,58 12,46 23,39 C 16,30 18,18 31,13 C 25,6 31,0 42,0 Z M 109,207 C 128,211 151,213 174,213 C 220,213 265,209 310,205 C 318,237 313,296 301,332 C 297,350 288,360 272,364 C 241,371 174,372 140,364 C 120,359 111,350 107,332 C 101,303 97,270 94,240 C 93,225 99,214 109,207 Z M 111,318 C 100,326 84,332 72,342 C 63,350 67,360 80,369 C 105,385 156,389 211,388 C 267,387 318,377 340,361 C 353,352 353,344 341,338 C 331,332 319,328 312,319 C 305,322 296,326 282,330 C 249,340 188,344 145,335 C 130,332 119,327 111,318 Z" />
    </g>
  </svg>
  <div
    ref="interactionOverlay"
    class="archive-plant-interaction"
    :style="{ '--plant-scale': overlayScale }"
    @focusout="closeCareMenuOnBlur"
  >
    <div class="archive-plant-interaction-canvas">
      <button
        type="button"
        class="archive-plant-hitbox"
        aria-label="打开盆栽照料菜单"
        :aria-expanded="careMenuOpen"
        @mouseenter="keepCareMenuOpen"
        @mouseleave="scheduleCareMenuClose"
        @focus="keepCareMenuOpen"
        @click="keepCareMenuOpen"
      >
        <span class="sr-only">盆栽照料：浇水或施肥</span>
      </button>
      <div v-if="careMenuOpen" class="archive-plant-care-actions" role="group" @keydown.esc.stop="careMenuOpen=false" aria-label="盆栽照料" @mouseenter="keepCareMenuOpen" @mouseleave="scheduleCareMenuClose">
        <button type="button" class="archive-care-bubble archive-care-bubble--water" aria-label="浇水" title="浇水" :aria-disabled="!!careAnimation" @click.stop="careForPlant('water')">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.4C9.8 6.2 5.8 10.5 5.8 14.5a6.2 6.2 0 0 0 12.4 0C18.2 10.5 14.2 6.2 12 2.4Z"/><path class="archive-care-icon-shine" d="M9 15.2c.2 1.4 1 2.2 2.3 2.6"/></svg>
          <span>浇水</span>
        </button>
        <button type="button" class="archive-care-bubble archive-care-bubble--fertilizer" aria-label="施肥" title="施肥" :aria-disabled="!!careAnimation" @click.stop="careForPlant('fertilizer')">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.6 3.7C13 3.4 7.9 4.8 6.2 9.1c-1.2 3.1.4 5.9 3.2 6.2 4.7.4 8.6-4.8 10.2-11.6Z"/><path d="M4.6 20.2c2.7-5.5 6.2-8.5 11.1-10.8"/><path class="archive-care-icon-spark" d="M5 3.5v3m-1.5-1.5h3"/></svg>
          <span>施肥</span>
        </button>
        <small v-if="careStatus" role="status">{{ careStatus }}</small>
      </div>
    </div>
  </div>
</template>

<style scoped>
.archive-plant-glow {
  position: absolute;
  /* Keep the action artwork above the report-sheet SVG and its transparent hit areas. */
  z-index: 8;
  overflow: visible;
  pointer-events: none;
}

.archive-plant-interaction {
  position: absolute;
  /* Sit above the transparent report hit-target SVG, which otherwise steals pot hover. */
  z-index: 5;
  pointer-events: none;
}

.archive-plant-interaction-canvas {
  position: absolute;
  inset: 0 auto auto 0;
  width: 1672px;
  height: 941px;
  transform: scale(var(--plant-scale, 1));
  transform-origin: top left;
}

.archive-plant-hitbox {
  position: absolute;
  left: 0;
  top: 0;
  width: 445px;
  height: 400px;
  padding: 0;
  border: 0;
  background: transparent;
  clip-path: polygon(8% 0, 95% 0, 100% 20%, 96% 48%, 83% 58%, 79% 81%, 100% 90%, 95% 97%, 75% 100%, 35% 100%, 15% 96%, 0 88%, 0 64%, 3% 46%, 0 30%);
  cursor: pointer;
  pointer-events: auto;
}

.archive-plant-hitbox:focus-visible {
  outline: 3px solid #ffd18a;
  outline-offset: -5px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

.archive-plant-halo,
.archive-plant-edge {
  fill: none;
  stroke: #ffd18a;
  stroke-linejoin: round;
  stroke-linecap: round;
  opacity: 0;
  transition: opacity 220ms ease;
  pointer-events: none;
}

.archive-plant-halo { stroke-width: 5; }
.archive-plant-edge { stroke-width: 1.5; }

.archive-plant-contour.is-hovered .archive-plant-halo { opacity: .58; }
.archive-plant-contour.is-hovered .archive-plant-edge { opacity: .9; }

.archive-plant-hit { display: none; }

.archive-plant-leaves { transform-box: view-box; transform-origin: 220px 200px; transition: filter .45s ease; }
.archive-plant-contour.has-grown .archive-plant-leaves { filter: saturate(1.18) brightness(1.04); }
.archive-plant-contour.is-growing .archive-plant-leaves { animation: archiveLeafGrow 1.2s cubic-bezier(.2,.72,.28,1.12); }
.archive-plant-contour.is-water .archive-plant-leaves { animation: archiveLeafDrink 2.6s cubic-bezier(.2,.7,.25,1); }
.archive-plant-care-actions { position:absolute;left:286px;top:86px;display:flex;gap:15px;pointer-events:none; }
.archive-care-bubble { position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;width:56px;height:56px;padding:7px;border:1px solid #f5e2bd;background:radial-gradient(circle at 34% 26%,#fff9e9f5,#e4cda8ed 76%);border-radius:50%;color:#76583d;box-shadow:0 5px 14px #21150f55,inset 0 1px 2px #fff9;cursor:pointer;pointer-events:auto;animation:archiveBubbleIn .34s cubic-bezier(.18,.8,.25,1.25) both;transition:transform .18s ease,box-shadow .18s ease; }
.archive-care-bubble--fertilizer { margin-top:54px;animation-delay:.07s; }
.archive-care-bubble:hover,.archive-care-bubble:focus-visible { transform:translateY(-4px) scale(1.08);box-shadow:0 8px 18px #21150f66,0 0 0 4px #f4d7a844,inset 0 1px 2px #fff9;outline:none; }
.archive-care-bubble svg { width:25px;height:25px;overflow:visible;fill:#6c9d90;stroke:#6c9d90;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round; }
.archive-care-bubble--fertilizer svg { fill:#a27a4f;stroke:#a27a4f; }
.archive-care-bubble svg path:nth-child(2) { fill:none;stroke:#fff8df;stroke-width:1.4; }
.archive-care-bubble span { color:#554435;font-size:10px;font-weight:700;line-height:1;white-space:nowrap; }
.archive-care-bubble--water:before,.archive-care-bubble--fertilizer:before { content:"";position:absolute;z-index:-1;right:100%;top:50%;width:9px;height:9px;border-radius:50%;background:#f5e2bdc9;box-shadow:-10px 7px 0 -2px #f5e2bda8; }
.archive-plant-water-effects,.archive-plant-fertilizer-effects { pointer-events:none; }
.archive-watering-can-art { transform-box:fill-box;transform-origin:91% 14%;animation:archiveCanTilt 2.4s cubic-bezier(.35,.05,.55,.95) both; }
.archive-watering-can-art image,.archive-fertilizer-bag-art image { display:block; }
.archive-water-stream-bed { fill:none;stroke:#64c8df;stroke-width:10;stroke-linecap:round;opacity:.56;filter:drop-shadow(0 0 4px #9be4f4); }
.archive-water-stream { fill:none;stroke:#8de3f0;stroke-width:7;stroke-linecap:round;stroke-dasharray:12 9;stroke-dashoffset:0;filter:drop-shadow(0 0 4px #9be4f4);animation:archiveWaterFlow .42s linear infinite; }
.archive-water-stream--fine { stroke:#efffff;stroke-width:2.5;stroke-dasharray:5 15;animation-duration:.32s;opacity:.95; }
.archive-water-drop { fill:#9be7f1;stroke:#e6fdff;stroke-width:1;opacity:0;filter:drop-shadow(0 0 2px #87dcec);animation:archiveWaterDrop 1s ease-in infinite; }
.drop-1 { animation-delay:.68s }.drop-2 { animation-delay:.84s }.drop-3 { animation-delay:1s }.drop-4 { animation-delay:1.16s }.drop-5 { animation-delay:1.32s }
.archive-water-ripple { fill:none;stroke:#c4f1e4;stroke-width:2.5;opacity:0;transform-box:fill-box;transform-origin:center;animation:archiveWaterRipple 1.25s 1.1s ease-out infinite; }
.archive-water-splash { fill:#c5f6ff;opacity:0;filter:drop-shadow(0 0 2px #9be7f1);animation:archiveSplash .72s 1.15s ease-out infinite; }
.splash-1 { --splash-x:-9px;--splash-y:-13px }.splash-2 { --splash-x:-4px;--splash-y:-20px }.splash-3 { --splash-x:5px;--splash-y:-16px }.splash-4 { --splash-x:11px;--splash-y:-10px }
.archive-leaf-dew { fill:#dcfff2;stroke:#8ad7c0;stroke-width:1.5;opacity:0;filter:drop-shadow(0 0 4px #9cebd6);animation:archiveDew .9s 1.25s ease-in-out infinite alternate; }
.dew-two { animation-delay:1.42s }.dew-three { animation-delay:1.58s }
.archive-fertilizer-grain { fill:#d2ad62;opacity:0;animation:archiveFertilizerFall .95s ease-in forwards; }
.archive-fertilizer-bag-art { transform-box:fill-box;transform-origin:90% 18%;animation:archiveFertilizerTip 2s cubic-bezier(.3,.1,.55,.95) both; }
.archive-fertilizer-pour { fill:none;stroke:#c9a35e;stroke-width:3;stroke-dasharray:6 7;opacity:0;animation:archiveFertilizerPour .9s .35s ease-out forwards; }
.archive-fertilizer-grain { fill:#d9b65f;stroke:#88683b;stroke-width:.7;filter:drop-shadow(0 1px 1px #44301d80);animation:archiveFertilizerFall .95s var(--fert-delay,.4s) cubic-bezier(.34,.02,.6,.98) forwards; }
.archive-fertilizer-grain:nth-of-type(3n) { fill:#91a565; }
.archive-fertilizer-dust { fill:none;stroke:#e2c784;stroke-width:2;stroke-dasharray:45;stroke-dashoffset:45;opacity:0;animation:archiveFertilizerDust .75s 1.3s ease-out forwards; }
.archive-fertilizer-spark { fill:none;stroke:#f1d27d;stroke-width:2.2;stroke-linecap:round;opacity:0;animation:archiveSparkle .75s 1.38s ease-out forwards; }
.archive-plant-contour.is-fertilizer .archive-plant-leaves { animation:archiveLeafGrow 1.45s cubic-bezier(.2,.72,.28,1.12); }
@keyframes archiveBubbleIn { from { opacity:0;transform:translateY(10px) scale(.65) } to { opacity:1;transform:translateY(0) scale(1) } }
@keyframes archiveLeafGrow { 0%{transform:scale(1)} 48%{transform:scale(1.06)} 100%{transform:scale(1.015)} }
@keyframes archiveLeafDrink { 0%,100%{transform:rotate(0) scale(1)} 25%{transform:rotate(-1deg) scale(1.025)} 70%{transform:rotate(1deg) scale(1.035)} }
@keyframes archiveCanTilt { 0%{opacity:0;transform:translate(-8px,-4px) rotate(-4deg) scale(.94)} 18%{opacity:1;transform:translate(0,0) rotate(7deg) scale(1)} 36%,72%{opacity:1;transform:translate(2px,2px) rotate(24deg) scale(1)} 88%{opacity:1;transform:translate(0,0) rotate(5deg) scale(1)} 100%{opacity:0;transform:translate(-7px,-4px) rotate(-4deg) scale(.96)} }
@keyframes archiveWaterFlow { to { stroke-dashoffset:-42; } }
@keyframes archiveWaterDrop { 0%{opacity:0;transform:translateY(-6px) scale(.65)} 22%{opacity:1} 78%{opacity:.95} 100%{opacity:0;transform:translateY(21px) scale(.92)} }
@keyframes archiveWaterRipple { 0%{opacity:0;transform:scale(.35,.6)} 20%{opacity:.95} 100%{opacity:0;transform:scale(1.75,1.5)} }
@keyframes archiveSplash { 0%{opacity:0;transform:translate(0,0) scale(.6)} 18%{opacity:1} 100%{opacity:0;transform:translate(var(--splash-x),var(--splash-y)) scale(.2)} }
@keyframes archiveDew { from{opacity:0;transform:scale(.4)} 40%{opacity:.95;transform:scale(1.2)} to{opacity:.45;transform:scale(.8)} }
@keyframes archiveFertilizerTip { 0%{opacity:0;transform:translate(-8px,-5px) rotate(0) scale(.94)} 16%{opacity:1;transform:translate(0,0) rotate(0) scale(1)} 40%,72%{opacity:1;transform:translate(2px,3px) rotate(20deg) scale(1)} 88%{opacity:1;transform:translate(0,0) rotate(-3deg) scale(1)} 100%{opacity:0;transform:translate(-7px,-4px) rotate(0) scale(.96)} }
@keyframes archiveFertilizerPour { 0%{opacity:0;stroke-dashoffset:48} 20%{opacity:.85} 100%{opacity:0;stroke-dashoffset:0} }
@keyframes archiveFertilizerFall { 0%{opacity:0;transform:translate(0,-6px) scale(.65) rotate(0)} 20%{opacity:1} 78%{opacity:1} 100%{opacity:0;transform:translate(var(--fert-x),var(--fert-y)) scale(.45) rotate(160deg)} }
@keyframes archiveFertilizerDust { 25%{opacity:.8} 100%{opacity:0;stroke-dashoffset:0} }
@keyframes archiveSparkle { 20%,80%{opacity:1} 100%{opacity:0} }

@media (prefers-reduced-motion: reduce) {
  .archive-plant-halo,
  .archive-plant-edge { transition: none; }
  .archive-care-bubble,.archive-plant-leaves { animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important; }
  /* Preserve clear, user-requested feedback when the OS asks apps to reduce motion. */
  .archive-watering-can-art { animation:none!important;opacity:1;transform:rotate(24deg) scale(1); }
  .archive-water-stream,.archive-water-stream--fine { animation:none!important;stroke-dashoffset:0;opacity:1; }
  .archive-water-drop { animation:none!important;opacity:1;transform:none; }
  .archive-water-ripple { animation:none!important;opacity:.9;transform:scale(1.2,.8); }
  .archive-water-splash { animation:none!important;opacity:.9;transform:translate(var(--splash-x),var(--splash-y)); }
  .archive-leaf-dew { animation:none!important;opacity:.9; }
  .archive-fertilizer-bag-art { animation:none!important;opacity:1;transform:rotate(20deg) scale(1); }
  .archive-fertilizer-pour { animation:none!important;opacity:.9;stroke-dashoffset:0; }
  .archive-fertilizer-grain { animation:none!important;opacity:1;transform:translate(var(--fert-x),var(--fert-y)) rotate(150deg); }
  .archive-fertilizer-dust { animation:none!important;opacity:.65;stroke-dashoffset:0; }
  .archive-fertilizer-spark { animation:none!important;opacity:1; }
}

.speaker-hotspot {pointer-events:all;cursor:pointer;outline:none;}
.speaker-hotspot path {fill:#ffe9ba12;stroke:#ffe0a7;stroke-width:2;vector-effect:non-scaling-stroke;filter:drop-shadow(0 1px 2px #493626);transition:fill .2s;}
.speaker-hotspot:is(:hover,:focus-visible) path {fill:#ffdca34a;stroke:#fff6da;stroke-width:3;}
.archive-plant-care-actions {pointer-events:auto;}
.archive-care-bubble[aria-disabled=true] {opacity:.68;cursor:wait;}
.archive-plant-care-actions small {position:absolute;top:100%;left:0;margin-top:6px;white-space:nowrap;font-size:12px;border-radius:12px;background:#392e24da;color:#fff1d9;padding:3px 8px;}
.archive-plant-water-effects,.archive-plant-fertilizer-effects {animation:care-envelope 2.4s both;}
.archive-water-stream-bed,.archive-water-stream,.archive-water-drop {animation-delay:.42s;}
@keyframes care-envelope {0%,100%{opacity:0} 14%,81%{opacity:1}}
</style>
