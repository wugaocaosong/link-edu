<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import AssistantAccount from '../components/AssistantAccount.vue'
import ClassroomDialog from '../components/ClassroomDialog.vue'
import { api } from '../services/api.js'
import { yuan } from '../services/assistantUsage.js'
import { useAuthStore } from '../stores/auth.js'

const auth = useAuthStore()
const quota = ref(null), drawer = ref('')
const controller = new AbortController()
const name = computed(() => auth.user?.name || '临客')
const role = computed(() => auth.user?.role_label || (auth.user?.role === 'teacher' ? '指导教师' : '师范生'))
const plans = [
 { key: 'basic', title: '基础会员', items: ['公共资料免费', '模拟课堂免费体验', '基础证据报告与复练'] },
 { key: 'advanced', title: '进阶会员', items: ['高阶教研资源', '更多复练任务', '报告 PDF 导出', '完整多模态回溯'] },
 { key: 'premium', title: '高级会员', items: ['权益尚未公布', '原型阶段暂未开放'] },
]
const titles = { quota: '阿贝贝额度与用量', advanced: '进阶会员 · 尚未开放', premium: '高级会员 · 尚未开放', orders: '我的订单', redeem: '兑换码与优惠券' }

onMounted(() => {
 const options = { signal: controller.signal, timeout: 8000, skipBusy: true }
 api.get('/assistant/quota', options).then(({ data }) => {
  if (Number.isFinite(data?.remaining_cny)) quota.value = data
 }).catch(() => {})
})
onUnmounted(() => {
 controller.abort()
})
</script>

<template>
 <div class="membership-page">
  <div class="membership-desk">
   <h1 id="membership-title">会员中心</h1>
   <section class="membership-identity" aria-label="当前学习账户">
    <div class="membership-avatar" aria-hidden="true">{{ name.slice(0, 1) }}</div>
    <div class="membership-identity__body">
     <div class="membership-identity__name"><strong>{{ name }} · {{ role }}</strong><span>✦ 基础会员</span></div>
    </div>
    <span class="membership-identity__validity">基础版 · 免费开放</span>
   </section>

   <div class="membership-main-grid">
   <section class="membership-book" aria-labelledby="membership-book-title">
    <div class="membership-book__cover">
     <div class="membership-book__heading">
      <img class="membership-laurel" src="/assets/membership/laurel.png" alt="">
      <div>
       <h2 id="membership-book-title">基础会员</h2>
       <p>当前套餐</p>
      </div>
     </div>
     <div class="membership-book__footer">
      <ul class="membership-book__facts">
       <li><span aria-hidden="true">◈</span> 阿贝贝体验额度 <strong>{{ quota ? (quota.unlimited?'不限':yuan(quota.remaining_cny)) : '—' }}</strong></li>
       <li><span aria-hidden="true">▣</span> 公共资料免费下载</li>
       <li><span aria-hidden="true">▤</span> 模拟课堂免费体验</li>
       <li><span aria-hidden="true">✦</span> 基础证据报告与复练</li>
      </ul>
      <button class="membership-gold" type="button" @click="drawer='advanced'">查看进阶权益</button>
     </div>
    </div>
   </section>

   <section class="membership-tiers" aria-label="会员套餐对比">
    <article v-for="plan in plans" :key="plan.key" class="membership-tier" :class="'membership-tier--'+plan.key">
     <span v-if="plan.key==='basic'" class="membership-tier__current">当前套餐</span>
     <h2>{{ plan.title }}</h2>
     <ul><li v-for="item in plan.items" :key="item">{{ item }}</li></ul>
     <button v-if="plan.key!=='basic'" class="membership-gold" type="button" @click="drawer=plan.key">未开放 · 查看</button>
    </article>
   </section>

   <section class="membership-records" aria-labelledby="membership-records-title">
    <h2 id="membership-records-title">会员记录</h2>
    <div class="membership-shortcuts">
     <button type="button" @click="drawer='quota'">
      <span class="membership-record-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 6h16v13H4zM4 9h16M8 15h3m4-2h1m-1 3h1" /></svg></span>
      <span class="membership-record-label"><strong>阿贝贝额度与用量</strong><small>{{ quota ? (quota.unlimited?'demo 内测账号 · 单人额度不限':'剩余 ' + yuan(quota.remaining_cny)) : '查看体验金和使用明细' }}</small></span>
      <b aria-hidden="true">›</b>
     </button>
     <button type="button" @click="drawer='orders'">
      <span class="membership-record-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6m-6 4h6" /></svg></span>
      <span class="membership-record-label"><strong>我的订单</strong><small>查看订单记录</small></span>
      <b aria-hidden="true">›</b>
     </button>
     <button type="button" @click="drawer='redeem'">
      <span class="membership-record-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM13 8v2m0 2v1m0 2v1" /></svg></span>
      <span class="membership-record-label"><strong>兑换码与优惠券</strong><small>暂未开放</small></span>
      <b aria-hidden="true">›</b>
     </button>
    </div>
   </section>
   </div>

  </div>

  <ClassroomDialog :model-value="!!drawer" :title="titles[drawer] || '会员中心'" @update:model-value="value => { if (!value) drawer='' }">
   <template v-if="drawer==='quota'"><AssistantAccount :key="auth.user?.id" /></template>
   <template v-else-if="drawer==='advanced'">
    <p>进阶会员暂未开放，不收费。高阶教研资源、报告 PDF 导出及完整多模态回溯仅作权益预览。</p>
    <button type="button" class="membership-gold" @click="drawer='quota'">查看额度与用量</button>
   </template>
   <template v-else-if="drawer==='orders'">
    <p>免费体验阶段没有付费订单。模型调用记录可以在「额度与用量」查看。</p>
    <button type="button" class="membership-gold" @click="drawer='quota'">查看额度与用量</button>
   </template>
   <p v-else-if="drawer==='premium'">高级会员为预留展示位，当前不开放购买，也没有已生效的权益。</p>
   <p v-else>兑换功能暂未开放。注册赠送的虚拟体验金不可充值或提现。</p>
  </ClassroomDialog>
 </div>
</template>

<style scoped>
.membership-page {
 --member-surface:#fff1da; --member-ink:#382319; --member-muted:#665043;
 --member-accent:#784324; --member-tint:#f2d7ab; --member-line:#c79d76;
 height:100%; min-height:0; color:#fff6ea; overflow:auto;
 background:#b99c71 url('/assets/membership/academy-desk.webp') center / cover no-repeat;
}
.membership-desk { box-sizing:border-box; width:100%; margin:0 auto; padding:clamp(68px,8vh,88px) clamp(18px,4.6vw,80px) 36px; }
.membership-page h1,.membership-book h2,.membership-tier h2 { font-family:"Songti SC","STSong","SimSun",serif; }
.membership-page h1 { margin:0 0 12px; color:#43281c; font-size:clamp(22px,2vw,33px); line-height:1.1; }
.membership-identity {
 position:relative; display:flex; align-items:flex-start; gap:clamp(12px,1.5vw,26px); padding:clamp(14px,1.55vw,26px) clamp(17px,2.05vw,38px);
 color:#3d251b; background:#f4dfc4 url('/assets/membership/parchment.png') center / cover;
 border:2px solid #f7e7cf; border-radius:16px; box-shadow:0 4px 5px #472c2070,inset 0 0 14px #aa724544;
}
.membership-identity:after { content:""; position:absolute; inset:7px; border:1px dashed #bd91686e; border-radius:10px; pointer-events:none; }
.membership-avatar { display:grid; place-items:center; flex:none; width:clamp(51px,5.05vw,92px); aspect-ratio:1; border:3px solid #fff1db; border-radius:50%; color:#fff; background:#875dab; font:700 clamp(25px,2.8vw,47px)/1 "Songti SC","SimSun",serif; box-shadow:0 3px 6px #4a294e65; }
.membership-identity__body { flex:1; min-width:0; }
.membership-identity__validity { align-self:flex-end; color:#5c3c29; font-size:13px; white-space:nowrap; }
.membership-identity__name { display:flex; flex-wrap:wrap; align-items:center; gap:8px 13px; }
.membership-identity__name strong { font:700 clamp(18px,1.55vw,29px)/1.3 "Songti SC","SimSun",serif; }
.membership-identity__name span { padding:1px 7px; border:1px solid #b6966f; color:#60391f; background:#f0d7b0; border-radius:99px; font-size:11px; }
.membership-identity p { margin:5px 0 11px; font-size:clamp(13px,1.1vw,19px); }
.membership-main-grid { display:grid; grid-template-columns:minmax(0,.95fr) minmax(0,1.05fr); gap:clamp(14px,2vw,32px); margin-top:clamp(18px,2.1vw,34px); }
.membership-book { min-width:0; }
.membership-book__cover { box-sizing:border-box; position:relative; display:flex; flex-direction:column; height:100%; padding:clamp(17px,2.15vw,38px); border:3px solid #914e30; border-radius:23px; background:#8c4a2f url('/assets/membership/leather.png') center / cover; box-shadow:inset 0 0 18px #39150a82,0 6px 12px #6e37145a; }
.membership-book__cover:after { content:""; position:absolute; inset:7px; border:1px dashed #e1a976a3; border-radius:10px 16px 12px; pointer-events:none; }
.membership-book__heading { display:flex; align-items:center; gap:12px; }
.membership-book__heading p { margin:5px 0 0; color:#fae4c9; font-size:14px; }
.membership-book h2 { margin:0; color:#ffdc95; font-size:clamp(25px,2.6vw,43px); line-height:1.1; text-shadow:0 2px 5px #452213; }
.membership-laurel { width:clamp(36px,4.5vw,65px); mix-blend-mode:screen; mask-image:radial-gradient(ellipse 60% 61%,black 58%,transparent 99%); opacity:.9; }
.membership-book__footer { position:relative; display:flex; flex-wrap:wrap; align-items:flex-end; justify-content:space-between; gap:10px; margin-top:15px; padding-top:13px; border-top:1px solid #f1bf8677; }
.membership-book__facts { display:grid; gap:7px; list-style:none; margin:0; padding:0; color:#fff0db; font-size:clamp(13px,1.16vw,19px); }
.membership-book__facts li span { display:inline-block; width:1.25em; color:#ffd99a; }
.membership-book__facts strong { color:#ffe2a9; }
.membership-gold { flex:none; min-height:34px; padding:4px 12px; border:1px solid #855122; border-radius:999px; background:linear-gradient(#f6dfad,#dfb578); color:#45270f; font-size:13px; font-weight:700; box-shadow:inset 0 0 0 1px #ffd892a0,0 2px 4px #42271365; cursor:pointer; }
.membership-tiers { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:clamp(8px,1vw,16px); }
.membership-tier,.membership-records { position:relative; min-width:0; color:#472c20; border:1px solid #fff2db; background:#f8e8d1 url('/assets/membership/parchment.png') center / cover; box-shadow:0 4px 8px #77503160; border-radius:14px; padding:clamp(12px,1.45vw,23px); }
.membership-tier { display:flex; flex-direction:column; gap:10px; }
.membership-tier--basic { border:3px solid #b47843; }
.membership-tier--basic h2 { color:#834a27; }
.membership-tier--premium { background:linear-gradient(135deg,#e9dfed,#dcd0e1); border-color:#f5eafa; }
.membership-tier__current { position:absolute; top:0; right:0; background:#9b5c32; color:#fff4df; border-radius:0 9px 0 10px; font-size:11px; padding:2px 6px; }
.membership-tier h2,.membership-records h2 { margin:0; font:700 clamp(18px,1.7vw,29px)/1.25 "Songti SC","SimSun",serif; }
.membership-tier h2 { margin-top:7px; padding-bottom:8px; border-bottom:1px dashed #a7866c60; }
.membership-tier ul { padding-inline-start:1.1em; margin:0; display:grid; gap:7px; font-size:clamp(12px,1vw,16px); }
.membership-tier li::marker { color:#a38168; }
.membership-tier button { align-self:flex-end; margin-top:auto; font-size:12px; padding-inline:8px; }
.membership-records { grid-column:1/-1; padding:clamp(16px,2vw,32px); border:2px solid #fff0d3; border-radius:20px; }
.membership-records h2 { margin-bottom:11px; }
.membership-shortcuts { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr)); }
.membership-shortcuts button { display:grid; grid-template-columns:auto minmax(0,1fr) auto; align-items:center; gap:12px; min-height:58px; padding:8px; border:0; border-radius:8px; color:#412b1f; background:transparent; text-align:left; font:inherit; cursor:pointer; }

.membership-shortcuts button:hover { background:#e3bb8850; }
.membership-record-icon { display:grid; place-items:center; width:34px; aspect-ratio:1; border:1px solid #b88c635e; border-radius:8px; color:#89552f; background:#eed2aa; }
.membership-record-icon svg { width:19px; fill:none; stroke:currentColor; stroke-width:1.55; stroke-linecap:round; stroke-linejoin:round; }
.membership-record-label { display:grid; gap:2px; line-height:1.3; }
.membership-record-label strong { font-size:14px; }
.membership-record-label small { color:#6b503d; font-size:12px; }
.membership-shortcuts b { color:#89552f; font-size:20px; }
.membership-page :is(a,button):focus-visible { outline:3px solid #ffdc91; outline-offset:4px; }
.membership-shortcuts button:focus-visible { outline-color:#89552f; outline-offset:0; }
@media(max-width:1050px) { .membership-main-grid{grid-template-columns:minmax(0,1fr)} }

@media(max-width:600px) { .membership-desk{padding-inline:15px}.membership-identity__validity{display:none}.membership-book__footer{align-items:center}.membership-tier h2{font-size:15px} }
@media(pointer:coarse) { .membership-gold,.membership-shortcuts button{min-height:44px} }
</style>
