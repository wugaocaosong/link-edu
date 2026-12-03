<script setup>
import { ref, watch, nextTick } from 'vue'
import { music, musicPanel, musicMessage } from '../services/studioMusic.js'
const dialog = ref(null)
watch(musicPanel, async open => {
  await nextTick()
  if (open && !dialog.value?.open) dialog.value?.showModal()
  if (!open && dialog.value?.open) dialog.value.close()
})
</script>
<template>
  <dialog ref="dialog" class="music-panel" aria-labelledby="studio-music-title" @close="musicPanel=false" @click="event => { if (event.target === dialog) musicPanel=false }">
    <section>
      <header><h2 id="studio-music-title">背景音乐</h2><button aria-label="关闭音乐设置" @click="musicPanel=false">×</button></header>
      <label class="music-mode"><span>录课外播放</span><input v-model="music.ambient" type="checkbox" role="switch"></label>
      <label class="music-mode"><span>录课时播放并录入视频</span><input v-model="music.recording" type="checkbox" role="switch"></label>
      <label class="music-range"><span>音量</span><output>{{ Math.round(music.volume*100) }}%</output><input v-model.number="music.volume" aria-label="音乐音量" type="range" min="0" max="1" step=".01"></label>
      <label class="music-range"><span>播放速度</span><output>{{ music.speed }}×</output><input v-model.number="music.speed" aria-label="音乐速度" type="range" min=".5" max="1.5" step=".05"></label>
      <small v-if="musicMessage" role="status">{{ musicMessage }}</small>
    </section>
  </dialog>
</template>
<style scoped>
.music-panel { width:min(300px,calc(100vw - 32px));padding:0;border:1px solid #95836f;border-radius:18px;color:#fff0da;background:#342c30;box-shadow:0 16px 60px #21121675; }
.music-panel::backdrop { background:#261e242b; }
.music-panel section { padding:20px;display:grid;gap:16px; }
.music-panel header,.music-mode {display:flex;align-items:center;justify-content:space-between;gap:10px;}
.music-panel h2 {margin:0;font-size:18px;}
.music-panel header button {border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;}
.music-panel input {accent-color:#dfa975;cursor:pointer;}
.music-mode input {appearance:none;background:#716773;width:34px;height:20px;border-radius:15px;margin:0;padding:3px;}
.music-mode input::after {content:'';display:block;width:14px;height:14px;border-radius:100%;background:white;transition:transform .18s;}
.music-mode input:checked {background:#ae7344;}
.music-mode input:checked::after {transform:translateX(14px);}
.music-range {display:grid;grid-template-columns:1fr auto;gap:5px;}
.music-range output {font-variant-numeric:tabular-nums;color:#ffd39d;}
.music-range input {width:100%;grid-column:1/-1;}
</style>
