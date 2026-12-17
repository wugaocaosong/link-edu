<script setup>
import { SCENE_OPTIONS } from "../data/libraryFacets";

defineProps({
  columns: { type: Array, required: true },
  opened: { type: String, default: "" },
});
defineEmits(["open"]);

// 目录按固定主题编号，筛选或搜索后保留原卷号。
const stamps = {
  topic: "M3 7Q10 5 16 10Q22 5 29 7V25Q22 23 16 28Q10 23 3 25Z M16 10V28 M7 12L12 13 M7 16L12 17 M20 13L25 12 M20 17L25 16",
  review: "M10 10a6 6 0 0 1 12 0v5a6 6 0 0 1-12 0Z M6 14v1a10 10 0 0 0 20 0v-1 M16 25V29 M11 29H21 M10 11H14 M10 15H14 M18 11H22 M18 15H22",
  case: "M3 5H29V23H3Z M13 10L21 14L13 18Z M16 23V28 M9 28H23 M7 23L4 27 M25 23L28 27",
  official: "M6 27H3V4H25V10 M7 9H20 M7 14H14 M7 19H11 M14 19a7 7 0 1 0 14 0a7 7 0 1 0-14 0 M18 19L20 21L24 17 M17 25V30L21 28L25 30V25",
};
</script>

<template>
  <section class="shelf-folders" :class="{ 'is-open': opened }" aria-label="按主题分组">
    <button v-for="column in columns.filter(group => group.items.length)" :key="column.scene"
      type="button" class="shelf-folder" :class="{ 'is-pulled': opened === column.scene }"
      :data-tone="column.tone" :style="{ '--order': SCENE_OPTIONS.indexOf(column.scene) }"
      :aria-label="`打开${column.scene}档案袋，${column.items.length}份资料`"
      @click="$emit('open', column.scene, $event.currentTarget)">
      <span class="sleeve">
        <span class="sleeve-file" aria-hidden="true"><i></i></span>
        <span class="sleeve-cover">
          <span class="sleeve-label">
            <span class="sleeve-stamp" aria-hidden="true">
              <svg viewBox="0 0 32 32" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" fill="none"><path :d="stamps[column.tone]" /></svg>
            </span>
            <strong>{{ column.scene }}</strong>
            <small>{{ column.items.length }} 份资料</small>
          </span>
          <span class="sleeve-ribbon" aria-hidden="true">{{ String(SCENE_OPTIONS.indexOf(column.scene) + 1).padStart(2, "0") }}</span>
        </span>
        <span class="sleeve-flap" aria-hidden="true"></span>
        <span class="sleeve-latch" aria-hidden="true"></span>
      </span>
    </button>
  </section>
</template>

<style scoped>
.shelf-folders {
  position: absolute;
  inset: 0;
  display: flex;
  gap: clamp(10px, 2.2cqw, 34px);
  align-items: center;
  justify-content: center;
  padding-bottom: 3%;
}
.shelf-folder {
  --leather: #82543a;
  --tint: #a27248;
  --slant: -5deg;
  display: block;
  width: min(20cqw, 52cqh, 282px);
  aspect-ratio: 0.74;
  flex: none;
  padding: 0;
  position: relative;
  border: 0;
  border-radius: 5%;
  color: #462d22;
  background: transparent;
  cursor: pointer;
  container-type: inline-size;
  perspective: 1050px;
  -webkit-tap-highlight-color: transparent;
}
.shelf-folder[data-tone="review"] { --leather: #375951; --tint: #5e7969; --slant: 2deg; }
.shelf-folder[data-tone="case"] { --leather: #7c3941; --tint: #945758; --slant: -2deg; }
.shelf-folder[data-tone="official"] { --leather: #384860; --tint: #586581; --slant: 4deg; }
.shelf-folder:focus-visible { outline: 3px solid #fff3c4; outline-offset: 8px; }
.sleeve {
  display: block;
  position: absolute;
  inset: 0;
  transform: rotateZ(var(--slant)) rotateX(11deg);
  transform-origin: bottom;
  border-radius: 5% 5% 4% 4%;
  background: var(--leather);
  box-shadow: inset 0 0 0 1px #d9b8928c, inset 0 0 14px #2f1f15bf,
              0 2px 0 #4c2917, 0 5px 0 #281810, 1px 12px 12px #31180488, 8px 24px 28px #28110463;
}
.sleeve-file {
  position: absolute;
  inset: 2% 4% 10% 4%;
  background: #ebdbba;
  border-radius: 3%;
  rotate: -3deg;
  box-shadow: 0 -2px 0 #fff4ce, 3px -3px 1px #c1a987;
}
.sleeve-file i {
  position: absolute;
  inset: 0;
  background: repeating-linear-gradient(0deg,transparent 0 12px,#96705266 12px 13px) 50% 13% / 85% 85% no-repeat, #ffefd2;
  box-shadow: 0 -1px 2px #6c463550;
  rotate: 5deg;
  border-radius: 3%;
}
.sleeve-cover, .sleeve-flap {
  position: absolute;
  inset: 4% 0 0;
  border-radius: 4%;
  background:
    linear-gradient(130deg, #fff9de45, transparent 34%, #19101242 78%, #27130f45),
    url('/assets/desk/props/envelope.webp') center 77% / 190% 720%,
    var(--tint);
  background-blend-mode: normal, soft-light, normal;
  box-shadow: inset 1px 1px 2px #ffebbea8, inset 0 0 5px #3518019c, inset 0 -3px 6px #28140680;
  transform-origin: bottom;
}
.sleeve-cover::before, .sleeve-flap::after {
  content: "";
  position: absolute;
  inset: 2% 3%;
  border: 1px dashed #efdaaa87;
  border-radius: 4%;
  box-shadow: 0 0 0 1px #25120b26;
}
.sleeve-flap {
  inset: 0 0 auto;
  height: 18%;
  border-radius: 5cqw 5cqw 17cqw 17cqw;
  box-shadow: inset 0 1px 2px #ffedbcba, inset 0 -2px 4px #321907aa, 0 2px 1px #2816049c, 0 5px 9px #2f120733;
  transform-origin: top;
}
.sleeve-flap::after {
  inset: 11% 3%;
  border-radius: 3cqw 3cqw 14cqw 14cqw;
}
.sleeve-latch, .sleeve-latch::before, .sleeve-latch::after {
  position: absolute;
  left: 50%;
  width: 11cqw;
  aspect-ratio: 1;
  border-radius: 50%;
  translate: -50% 0;
  background: radial-gradient(circle at 50% 50%, #482209 0 10%, #ffe199 12%, #8e4b17 21%, transparent 23%),
              linear-gradient(125deg,#783d16, #ffdb89 35%, #ad6d32 60%, #f8d37a);
  box-shadow: inset 0 0 0 1px #ffedb1bf, 0 1px 1px #311905, 0 2px 4px #2e1607b8;
}
.sleeve-latch { top: 9%; }
.sleeve-latch::before { content: ""; top: 162%; }
.sleeve-latch::after {
  content: "";
  top: 57%;
  width: 55%;
  height: 153%;
  border-radius: 0;
  background: linear-gradient(69deg, transparent 43%, #4f2b17 44%, #fce3ad 50%, transparent 56%),
              linear-gradient(-69deg,transparent 43%, #64311e 44%, #fff0be 51%, transparent 56%);
  box-shadow: none;
}
.sleeve-label {
  position: absolute;
  inset: 32% 9% 19%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 4.5cqw;
  background: linear-gradient(115deg,#fff8e9,#f8e6c6 64%,#ddc19a);
  border: 1px solid #5e3820;
  outline: 1px solid #a27a54;
  outline-offset: -5px;
  box-shadow: 0 2px 3px #33211680, 0 0 0 3px #39231947;
  border-radius: 3px;
}
.sleeve-label strong { font-size: 9.6cqw; line-height: 1.3; font-weight: 800; color: #372419; white-space: nowrap; }
.sleeve-label small { font-weight: 600; font-size: clamp(11px,6.6cqw,19px); line-height: 1; color: #684934; }
.sleeve-stamp {
  width: 20cqw;
  aspect-ratio: 1;
  display: grid;
  place-items: center;
  border-radius: 50%;
  border: 1px solid;
  outline: 1px solid;
  outline-offset: 2px;
  color: var(--leather);
}
.sleeve-stamp svg { width: 68%; }
.sleeve-ribbon {
  position: absolute;
  bottom: -5%;
  right: 14%;
  padding-top: 3%;
  width: 16%;
  height: 17%;
  color: #432707;
  background: linear-gradient(90deg,#d69f4c,#fff3b1 18%,#eab162 76%,#b57933);
  clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 79%, 0 100%);
  font: bold 8cqw/1.4 Georgia,serif;
  text-align: center;
}
@media (max-width: 900px) and (orientation: portrait), (max-width: 600px) {
  .shelf-folders { flex-wrap: wrap; align-content: center; gap: min(4cqw,4cqh); padding: 0 4%; }
  .shelf-folder { width: min(39cqw, 32cqh, 236px); }
}
.shelf-folders.is-open .shelf-folder { opacity: 0; pointer-events: none; }
</style>

<style>
@media (prefers-reduced-motion: no-preference) {
  html[data-link-motion="full"] .shelf-folders {
    & .shelf-folder {
      animation: shelf-file-in .4s cubic-bezier(.2,.7,.35,1) calc(55ms * var(--order)) backwards;
      transition: opacity .22s;
    }
    &.is-open .shelf-folder { transition-delay: .12s; }
    & :is(.sleeve,.sleeve-file,.sleeve-cover,.sleeve-flap,.sleeve-latch) {
      transition: transform .35s cubic-bezier(.2,.76,.3,1), opacity .2s;
    }
    & .shelf-folder:is(:hover,:focus-visible,.is-pulled) .sleeve { transform: translateY(-3%) rotateX(0); }
    & .shelf-folder:is(:hover,:focus-visible) .sleeve-file { transform: translateY(-10%) rotate(-1deg); }
    & .shelf-folder:is(:hover,:focus-visible) .sleeve-flap { transform: rotateX(34deg); }
    & .shelf-folder.is-pulled .sleeve-cover { transform: perspective(650px) rotateX(-20deg); }
    & .shelf-folder.is-pulled .sleeve-file { transform: translateY(-19%); }
    & .shelf-folder.is-pulled .sleeve-flap { transform: rotateX(130deg); }
    & .shelf-folder.is-pulled .sleeve-latch { opacity: 0; }
  }
}
@keyframes shelf-file-in {
  from { opacity: 0; transform: translateY(14px) rotate(3deg); }
}
</style>
