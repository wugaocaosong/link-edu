<script setup>
import { ref } from 'vue'
import { judges } from '../services/assessmentTracks.js'
defineProps({presentation:String})
const selected = ref(-1)
</script>
<template>
  <section class="examiners" :class="{column:presentation==='column'}" aria-label="职前试讲评委席">
    <div class="examiner-head">评委席 <span role="status"><b :key="selected">{{selected>=0 ? judges[selected].focus : '旁听中 · 点击查看分工'}}</b></span></div>
    <div class="examiner-row">
      <button v-for="(judge,i) in judges" :key="judge.id" type="button"
        :aria-pressed="selected===i" @click="selected=selected===i?-1:i"
        :title="judge.focus" :aria-label="'评委 '+judge.id+' '+judge.name+'，关注'+judge.focus">
        <i aria-hidden="true"></i>
        <span>{{judge.name}}</span>
      </button>
    </div>
  </section>
</template>
<style scoped>
.examiners{height:100%;min-height:0;display:grid;grid-template-rows:auto minmax(0,1fr);gap:6px;color:var(--class-ink)}
.examiner-head{display:flex;align-items:center;gap:10px;min-height:22px;font-size:12px}
.examiner-head span{color:var(--class-muted);font-size:11px}
.examiner-head b{display:inline-block;font-weight:inherit}
.examiner-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;min-height:0}
.examiner-row button{display:grid;grid-template-rows:minmax(0,1fr) auto;align-items:center;justify-items:center;min-width:0;min-height:0;padding:6px 3px;border:1px solid var(--line);border-radius:14px;background:radial-gradient(ellipse at 50% 100%,#a875c124,transparent 75%);color:inherit;gap:5px;font-size:clamp(11px,1vw,15px)}
.examiner-row i{display:block;height:100%;aspect-ratio:1;background:url('/assets/characters/pixel/judges.png') 3% 50% / 300% 100% no-repeat}
.examiner-row button:nth-child(2) i{background-position:50% 50%}
.examiner-row button:nth-child(3) i{background-position:97% 50%}
.examiner-row button:is(:hover,:focus-visible,[aria-pressed=true]){background-color:#ffc17b1a;border-color:#eeb87e}
html[data-link-motion="full"] .examiners{--focus-light:#ffcd91}
html[data-link-motion="full"][data-ui-theme="academy"] .examiners{--focus-light:#6295f5}
html[data-link-motion="full"] .examiner-row button[aria-pressed=true]{
  background:radial-gradient(ellipse at 50% 68%,color-mix(in srgb,var(--focus-light) 24%,transparent),transparent 76%);
  border-color:var(--focus-light);box-shadow:inset 0 -3px var(--focus-light);
}
@media (prefers-reduced-motion:no-preference){
  html[data-link-motion="full"] .examiner-head b{animation:judge-focus .28s ease-out}
  html[data-link-motion="full"] .examiner-row button{transition:border-color .22s,box-shadow .22s,background-color .22s}
  html[data-link-motion="full"] .examiner-row i{transition:transform .3s cubic-bezier(.15,1.45,.47,1)}
  html[data-link-motion="full"] .examiner-row button:is(:hover,:focus-visible,[aria-pressed=true]) i{transform:translateY(-3px)}
}
@keyframes judge-focus{from{opacity:.28;translate:5px 0}}
@media(min-width:801px){.column .examiner-row{grid-template-columns:100%;grid-template-rows:repeat(3,minmax(0,1fr))}.column .examiner-row i{max-height:175px}}
@media(max-width:800px){.examiner-row{gap:3px}.examiner-row button{font-size:10px}.examiner-row i{max-height:24vw}.examiner-head,.examiner-head span{font-size:10px}}
</style>
