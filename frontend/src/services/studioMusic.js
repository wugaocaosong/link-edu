import { reactive, ref, watch } from 'vue'

const storageKey = 'link.studio.music.v1'
const trackUrl = '/assets/audio/studio-theme.mp3'
const clamp = (n, low, high, fallback) => Number.isFinite(n) ? Math.min(high, Math.max(low, n)) : fallback
let saved
try { saved = JSON.parse(localStorage.getItem(storageKey)) } catch {}
export const music = reactive({
  ambient: saved?.ambient === true,
  recording: saved?.recording === true,
  volume: clamp(saved?.volume, 0, 1, .25),
  speed: clamp(saved?.speed, .5, 1.5, 1),
})
export const musicPanel = ref(false)
export const musicMessage = ref('')
let mounted = false, ambientPlayer, recordingBus

function player() {
  const audio = new Audio(trackUrl)
  audio.loop = true
  audio.preload = 'none'
  return audio
}
function play(audio) {
  if (!audio.paused) return
  audio.play().then(() => { musicMessage.value = '' }).catch(error => {
    if (error.name !== 'AbortError') musicMessage.value = error.name === 'NotAllowedError'
      ? '点击页面后播放音乐' : '音乐加载失败，请重新开启'
  })
}
function sync() {
  if (mounted && !recordingBus && music.ambient) {
    ambientPlayer ||= player()
    ambientPlayer.volume = music.volume
    ambientPlayer.playbackRate = music.speed
    play(ambientPlayer)
  } else ambientPlayer?.pause()
  if (!recordingBus) return
  const bus = recordingBus
  if (!bus.active || !music.recording) { bus.audio?.pause(); return }
  if (!bus.audio) {
    bus.audio = player()
    bus.source = bus.context.createMediaElementSource(bus.audio)
    bus.gain = bus.context.createGain()
    bus.source.connect(bus.gain)
    bus.gain.connect(bus.destination)
    bus.gain.connect(bus.context.destination)
  }
  bus.gain.gain.setTargetAtTime(music.volume, bus.context.currentTime, .025)
  bus.audio.playbackRate = music.speed
  play(bus.audio)
}
watch(music, () => {
  try { localStorage.setItem(storageKey, JSON.stringify(music)) } catch {}
  sync()
}, { flush: 'sync' })

export function mountMusic() {
  mounted = true
  sync()
  window.addEventListener('click', sync)
  return () => {
    mounted = false
    window.removeEventListener('click', sync)
    ambientPlayer?.pause()
    ambientPlayer = null
    musicPanel.value = false
  }
}
// The recorder's destination is downstream of the classroom speech/analysis stream.
export function attachRecordingMusic(context, destination) {
  const bus = { context, destination, active: true }
  recordingBus = bus
  sync()
  return {
    pause() { bus.active = false; sync() },
    resume() { bus.active = true; sync() },
    release() {
      bus.audio?.pause()
      bus.source?.disconnect()
      bus.gain?.disconnect()
      if (recordingBus === bus) { recordingBus = null; sync() }
    },
  }
}
