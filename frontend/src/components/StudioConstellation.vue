<template>
  <div aria-hidden="true" class="studio-sky">
    <svg viewBox="0 0 200 224" fill="none">
      <defs>
        <path id="link-starlight" d="M0-9Q1-1 7 0Q1 1 0 9Q-1 1-7 0Q-1-1 0-9" fill="currentColor" />
        <linearGradient id="link-skyline" x2="1" y2="1">
          <stop stop-color="currentColor" stop-opacity="0"/><stop offset=".52" stop-color="currentColor"/><stop offset="1" stop-color="currentColor" stop-opacity=".1"/>
        </linearGradient>
      </defs>
      <g stroke="url(#link-skyline)" stroke-width=".8">
        <path d="M-10 116Q44 149 112 118T214 70" opacity=".58"/>
        <path d="M-12 65C124 205 90 51 229 129" opacity=".38"/>
        <path d="M-12 149C58 62 96 203 219 138" opacity=".34"/>
        <path d="M95 176C55 115 4 145 39 85S143 98 152 37" stroke-dasharray="2 5"/>
      </g>
      <g class="studio-plane">
        <path d="M132 32 170 16 154 52 149 36Z" fill="currentColor" opacity=".93"/>
        <path d="m149 36-5 8 1-10 25-18Z" fill="#ad7398"/>
      </g>
      <g class="studio-stars">
        <g transform="translate(36 87)"><use href="#link-starlight"/></g><g transform="translate(163 91)"><use href="#link-starlight"/></g>
        <g transform="translate(106 64)"><use href="#link-starlight"/></g><g transform="translate(78 153)"><use href="#link-starlight"/></g>
        <g transform="translate(67 35)"><use href="#link-starlight"/></g><g transform="translate(143 147)"><use href="#link-starlight"/></g>
      </g>
      <g stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
        <path d="M100 185q-10-13-35-13l4 19q20-2 31 7 11-9 31-7l4-19q-25 0-35 13v12" fill="currentColor" fill-opacity=".15"/>
        <path d="m61 178 4 17q21-2 35 6 14-8 35-6l4-17M74 179q12 0 20 6m12 0q8-6 20-6" opacity=".66"/>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.studio-sky { flex:1 1 0; min-height:0; overflow:hidden; display:flex; align-items:end; justify-content:center; pointer-events:none; color:#ffdda3 }
.studio-sky svg { display:block; width:100%; max-height:100%; margin-bottom:8px }
.studio-stars { filter:drop-shadow(0 0 4px #ffc885) }
.studio-stars use { transform-origin:center; transform-box:fill-box }
.studio-stars g:nth-child(even) use { scale:.6 }
@media (prefers-reduced-motion:no-preference) {
  html[data-link-motion=full] .studio-plane { animation:sky-plane 5.8s ease-in-out infinite; transform-origin:150px 35px }
  html[data-link-motion=full] .studio-stars use { animation:sky-glint 3.5s ease-in-out infinite alternate }
  html[data-link-motion=full] .studio-stars g:nth-child(2n) use {animation-delay:-2s}
  html[data-link-motion=full] .studio-stars g:nth-child(3n) use {animation-delay:-4s}
}
@keyframes sky-plane {50%{transform:translate(-9px,9px) rotate(12deg)}}
@keyframes sky-glint {from{opacity:.35;transform:scale(.65)}to{opacity:1;transform:scale(1.14) rotate(30deg)}}
@media(max-height:610px), (max-width:900px){.studio-sky{display:none}}
</style>
