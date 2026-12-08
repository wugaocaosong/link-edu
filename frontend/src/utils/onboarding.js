export const TOUR_VERSION='2026-10-1'
export const tourKey=id=>`link_tour:${id}:${TOUR_VERSION}`
export function tourSeen(id,storage=localStorage){try{return Boolean(storage.getItem(tourKey(id)))}catch{return false}}
export function saveTour(id,status,storage=localStorage){try{storage.setItem(tourKey(id),status)}catch{/* Guide remains optional when storage is unavailable. */}}
export function startTour(){window.dispatchEvent(new Event('link:tour-start'))}
export const tourSteps=[
 {path:'/dashboard',target:'#primary-sidebar a[href="/classroom"]',title:'从一次训练开始',text:'点击左侧“演绎厅”进入模拟课堂，开始试讲练习。导览只介绍功能，不开启任何设备。'},
 {path:'/courses',target:'[data-tour="courses"]',title:'选择要练习的技能',text:'在备课桌中选择亮起的技能物件，查看课程并准备试讲。'},
 {path:'/classroom?tour=prepare',target:'[data-tour="permissions"]',title:'准备与授权',text:'这里设置课题、训练时长与设备权限。摄像头、语音和本机录像都由你主动授权。'},
 {path:'/classroom?tour=stage',target:'[data-tour="stage"]',title:'授课与学生互动',text:'这里是授课画面与学生互动区。正式开课后可点名、暂停、继续或结束课堂。'},
 {path:'/ai-review?tour=report',target:'.archive-paper-latest',title:'用证据复盘',text:'点击中间的最近一次评课报告，查看综合得分、课堂证据与改进建议。'}
]
