<template>
  <div class="badge-wall-page">
    <div class="badge-wall-toolbar">
      <label class="badge-search">
        <span aria-hidden="true">⌕</span>
        <input v-model="query" type="search" placeholder="搜索徽章…" aria-label="搜索徽章" />
      </label>
      <div class="badge-filters" role="tablist" aria-label="徽章分类">
        <button
          v-for="cat in categories"
          :key="cat.key"
          type="button"
          role="tab"
          :aria-selected="active === cat.key"
          :class="{ active: active === cat.key }"
          @click="active = cat.key"
        >{{ cat.label }}</button>
      </div>
      <span class="badge-count">共 {{ visible.length }} 枚徽章</span>
    </div>

    <div class="badge-board-wrap">
      <div class="badge-board" role="group" aria-label="徽章墙">
        <!-- 干净空墙底图：整面墙纸无挖空痕迹，纸片可贴到任意格子 -->
        <img class="badge-board__bg" src="/assets/badges/board-clean.jpg" alt="木质徽章墙布告栏" />
        <!-- 每张卡片是透明纸片，筛选后按可见顺序紧凑排到前 N 个格子；hover 整张浮起 -->
        <button
          v-for="item in visible"
          :key="item.id"
          type="button"
          class="badge-card"
          :class="{ 'is-active': selected?.id === item.id }"
          :style="item.style"
          :aria-label="item.earned ? `${item.name}，获得于 ${item.date}` : `${item.name}，等待获得`"
          @click="selected = item"
        >
          <img :src="item.file" :alt="item.name" draggable="false" />
        </button>
        <p v-if="!visible.length" class="badge-empty">没有找到匹配的徽章，换个分类或关键词试试。</p>
      </div>
    </div>

    <div v-if="selected" class="badge-dialog-backdrop" @click.self="selected = null">
      <div class="badge-dialog" role="dialog" aria-modal="true" :aria-label="selected.name">
        <button class="badge-dialog__close" type="button" aria-label="关闭" @click="selected = null">×</button>
        <span class="badge-dialog__art"><img :src="selected.file" :alt="selected.name" /></span>
        <div class="badge-dialog__copy">
          <h2>{{ selected.name }}</h2>
          <p class="badge-dialog__date">{{ selected.earned ? `获得于 ${selected.date}` : '等待你获得 · 继续加油' }}</p>
          <p>{{ selected.desc }}</p>
          <span class="badge-dialog__tag">{{ selected.catLabel }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const RAW = [
  { id: 1, name: '阅读达人', date: '2026.10', cat: 'study',   earned: true,  desc: '在课程资源与微格资料中持续阅读积累，形成自己的教学素材库。' },
  { id: 2, name: '优秀学员', date: '2026.09', cat: 'study',   earned: true,  desc: '课堂训练表现稳定突出，评课成绩优异，是同学们的学习榜样。' },
  { id: 3, name: '成长之星', date: '2026.08', cat: 'growth',  earned: true,  desc: '坚持训练、持续进步，在反复打磨中看见自己的成长轨迹。' },
  { id: 4, name: '思考者',   date: '',        cat: 'study',   earned: false, desc: '善于反思教学细节，能提出有深度的改进思路。继续积累即可点亮。' },
  { id: 5, name: '创意之星', date: '2026.07', cat: 'growth',  earned: true,  desc: '教学设计新颖灵动，善于用小创意点亮微格课堂。' },
  { id: 6, name: '互助之星', date: '',        cat: 'social',  earned: false, desc: '乐于分享资源与经验，积极帮助同学共同成长。完成互动贡献后即可点亮。' },
  { id: 7, name: '探索者',   date: '',        cat: 'growth',  earned: false, desc: '勇于尝试新的训练方式，不断探索教学的可能边界。开启新的训练即可点亮。' },
  { id: 8, name: '卓越学员', date: '',        cat: 'study',   earned: false, desc: '综合表现卓越，多次取得优异成绩，是微格训练的标杆。继续提升成绩即可点亮。' },
]

// 8 个贴纸格子（相对原图 1364×735 的百分比），两排各 4 个。
// 纸片是透明 PNG，放在哪个格子都自然；筛选后按可见顺序依次占用前 N 个格子。
const SLOTS = [
  { left: 16.216, top: 19.592, width: 15.370, height: 29.116 },
  { left: 32.931, top: 19.592, width: 15.370, height: 29.116 },
  { left: 51.406, top: 19.592, width: 15.370, height: 29.116 },
  { left: 69.881, top: 19.592, width: 15.370, height: 29.116 },
  { left: 16.216, top: 52.517, width: 15.370, height: 31.564 },
  { left: 32.931, top: 52.517, width: 15.370, height: 31.020 },
  { left: 51.406, top: 52.517, width: 15.370, height: 31.020 },
  { left: 69.881, top: 52.517, width: 15.370, height: 31.020 },
]

const CATEGORY_LABEL = { study: '学习成就', growth: '成长里程碑', social: '互动贡献' }
const categories = [
  { key: 'all', label: '全部' },
  { key: 'study', label: '学习成就' },
  { key: 'growth', label: '成长里程碑' },
  { key: 'social', label: '互动贡献' },
]

const active = ref('all')
const query = ref('')
const selected = ref(null)

const visible = computed(() => {
  const matched = RAW.filter((item) => {
    const catLabel = CATEGORY_LABEL[item.cat]
    return (active.value === 'all' || active.value === item.cat)
      && (!query.value.trim() || item.name.includes(query.value.trim()) || catLabel.includes(query.value.trim()))
  })
  // 按可见顺序依次占用 SLOTS 前 N 个格子：有几个就紧凑排几个，一二三四顺序排
  return matched.map((item, i) => {
    const slot = SLOTS[i]
    return {
      ...item,
      catLabel: CATEGORY_LABEL[item.cat],
      file: `/assets/badges/card-${item.id}${item.earned ? '' : '-locked'}.png`,
      style: {
        left: `${slot.left}%`, top: `${slot.top}%`, width: `${slot.width}%`, height: `${slot.height}%`,
      },
    }
  })
})
</script>

<style scoped>
.badge-wall-page{display:flex;flex-direction:column;gap:12px;height:100%;min-height:0;padding:14px 18px 16px;box-sizing:border-box;background:#2e211a}
.badge-wall-toolbar{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.badge-search{display:flex;align-items:center;gap:8px;min-width:220px;padding:8px 12px;border:1px solid rgba(255,255,255,.16);border-radius:10px;background:rgba(0,0,0,.24);color:#e8d9c8}
.badge-search input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:#f4e8d8;font:inherit}
.badge-search input::placeholder{color:#b9a692}
.badge-filters{display:flex;gap:6px;flex-wrap:wrap}
.badge-filters button{padding:7px 14px;border:1px solid rgba(255,255,255,.16);border-radius:9px;background:rgba(0,0,0,.22);color:#e6d6c4;font:inherit;cursor:pointer;transition:background .18s,color .18s}
.badge-filters button:hover{background:rgba(255,255,255,.12)}
.badge-filters button.active{background:#e9c98f;color:#39281b;border-color:#e9c98f;font-weight:600}
.badge-count{margin-left:auto;padding:7px 14px;border-radius:999px;background:#f3e6d2;color:#4b3828;font-weight:600;font-size:13px}
.badge-board-wrap{flex:1;min-height:0;display:flex;align-items:center;justify-content:center}
.badge-board{position:relative;width:100%;max-width:1364px;aspect-ratio:1364/735;max-height:100%;overflow:hidden;border-radius:8px;box-shadow:0 24px 60px rgba(0,0,0,.45)}
.badge-board__bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}

/* 透明纸片：object-fit:contain 完整放进格子；hover 整张放大 + 上浮 */
.badge-card{position:absolute;display:block;padding:0;border:0;background:transparent;cursor:pointer}
.badge-card img{position:absolute;left:0;top:0;display:block;width:100%;height:100%;object-fit:contain;user-select:none;-webkit-user-drag:none;pointer-events:none;transform-origin:center;transition:transform .24s cubic-bezier(.2,.8,.2,1)}
.badge-card:hover,.badge-card:focus-visible,.badge-card.is-active{z-index:50;outline:none}
.badge-card:hover img,.badge-card:focus-visible img,.badge-card.is-active img{transform:scale(1.08) translateY(-9px)}
.badge-empty{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);margin:0;padding:14px 22px;border-radius:10px;background:rgba(40,28,20,.86);color:#f0e2cf;font-size:14px}

/* 详情弹窗 */
.badge-dialog-backdrop{position:fixed;inset:0;z-index:50;display:grid;place-items:center;background:rgba(20,12,8,.66);backdrop-filter:blur(4px)}
.badge-dialog{position:relative;display:flex;gap:20px;align-items:center;max-width:560px;width:min(90vw,560px);padding:26px;border-radius:16px;background:linear-gradient(135deg,#fff7e8,#f0dcc0);box-shadow:0 30px 80px rgba(0,0,0,.5)}
.badge-dialog__close{position:absolute;top:10px;right:12px;width:32px;height:32px;border:0;border-radius:50%;background:rgba(0,0,0,.08);color:#5b4632;font-size:22px;line-height:1;cursor:pointer}
.badge-dialog__art{width:170px;height:190px;flex:none;border-radius:12px;display:flex;align-items:center;justify-content:center;background:radial-gradient(circle at 42% 36%,#fff5df,#e6cba4);box-shadow:inset 0 0 0 1px rgba(150,110,60,.28),0 6px 14px rgba(80,50,20,.18)}
.badge-dialog__art img{width:86%;height:86%;object-fit:contain;display:block}
.badge-dialog__copy{min-width:0;color:#3f2e20}
.badge-dialog__copy h2{margin:0 0 6px;font-size:24px}
.badge-dialog__date{margin:0 0 10px;color:#8a6b4a;font-size:13px}
.badge-dialog__copy p{line-height:1.6;font-size:14px}
.badge-dialog__tag{display:inline-block;margin-top:10px;padding:4px 12px;border-radius:999px;background:#e4c48d;font-size:12px}
@media(max-width:760px){.badge-wall-page{padding:10px}.badge-search{min-width:100%}.badge-count{margin-left:0}.badge-dialog{flex-direction:column;text-align:center}.badge-dialog__art{width:150px;height:170px}}
</style>
