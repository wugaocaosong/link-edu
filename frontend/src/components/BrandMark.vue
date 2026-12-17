<script setup>
defineProps({ homeLink: Boolean })
</script>
<template>
  <component :is="homeLink ? 'router-link' : 'div'" :to="homeLink ? '/dashboard' : undefined"
    class="brand link-signature" :aria-label="homeLink ? '临客 LINK，返回标签墙' : '临客 LINK'">
    <img class="link-seal" src="/assets/link-seal.svg" width="46" height="46" alt="" draggable="false" />
    <svg class="link-wordmark" viewBox="0 0 84 60" fill="currentColor" aria-hidden="true">
      <title>临客 LINK</title>
      <g transform="translate(2 0) skewX(-4)">
        <path d="M1 7 5 5v25l-4 2zm8-4 5-2v35l-5 2zM21 1h5l-2 5h16l-2 4H22l-3 5h-5zM26 12l4-1 4 5-5 1z"/>
        <path fill-rule="evenodd" d="M17 18h23v19h-5v-1H21v1h-4zm4 4v10h5V22zm9 0v10h5V22z"/>
        <path d="M59 1h6l2 4h15v8l-5 2V9H51v5h-5V5h15z"/>
        <path d="M57 10h6l-2 2h15l-1 3q-3 4-7 6l15 3-3 4q-10-2-17-5-6 3-18 5l-2-4 15-3-5-3-5 3-3-3q8-4 12-8Zm0 6 6 3 6-3z" fill-rule="evenodd"/>
        <path d="M51 26h24v12h-5v-1H56v1h-5zm5 4v3h14v-3z" fill-rule="evenodd"/>
      </g>
      <g class="link-type" transform="translate(3 44) skewX(-12)">
        <path d="M0 0h5v11h13l-3 4H0zM22 0h5v15h-5zM33 0h5l11 9V0h5v15h-5L38 6v9h-5zM60 0h5v6l9-6h7L70 7l11 8h-8L65 9v6h-5z"/>
      </g>
    </svg>
    <span class="sr-only">临客 LINK</span>
  </component>
</template>

<style scoped>
.link-signature.brand { display:inline-flex;align-items:center;gap:9px;line-height:1; color:#fff5e1;text-decoration:none;user-select:none }
.link-signature .link-seal {width:46px;height:46px;flex:none;display:block}
.link-signature .link-wordmark {width:62px;height:auto;flex:none;display:block}
.link-type {color:#ffc690}
:global([data-ui-theme=academy] .sidebar .link-type) {color:#c9e5ff}
@media (max-width:900px) {
  .sidebar .link-wordmark {display:none}
  .sidebar .link-seal {width:36px;height:36px}
}
@media(prefers-reduced-motion:no-preference) {
  [data-link-motion=full] a.link-signature:is(:hover,:focus-visible) .link-seal {animation:book-tip .48s var(--link-settle)}
  [data-link-motion=full] a.link-signature:is(:hover,:focus-visible) .link-type {animation:reveal-type .42s var(--link-settle)}
}
@keyframes book-tip {40% {transform:rotate(-8deg) translateY(-2px)}}
@keyframes reveal-type {from {clip-path:inset(0 100% 0 0)}to {clip-path:inset(0)}}
</style>
