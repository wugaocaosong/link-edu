import { ref, readonly } from 'vue'
import { loadSettings, saveSettings } from './settings.js'

export const MOTION_OPTIONS = [
  { id: 'full', name: '丰富动效' },
  { id: 'quiet', name: '轻简动效' },
]
const choice = ref('full')
export const motionMode = readonly(choice)
export const systemReduced = ref(false)

function syncMotion() {
  const mode = systemReduced.value ? 'quiet' : choice.value
  if (document.documentElement.dataset.linkMotion === mode) return
  document.documentElement.dataset.linkMotion = mode
  window.dispatchEvent(new Event('link:motion-change'))
}

export function setMotionMode(mode) {
  if (!MOTION_OPTIONS.some(option => option.id === mode)) return
  saveSettings({ interfaceMotion:mode })
}

export function initializeMotion() {
  const media = window.matchMedia('(prefers-reduced-motion: reduce)')
  const applyPreference = () => {
    choice.value = loadSettings().interfaceMotion === 'quiet' ? 'quiet' : 'full'
    systemReduced.value = media.matches
    syncMotion()
  }
  applyPreference()
  const storage = event => { if (event.key === 'link_settings' || event.key === null) applyPreference() }
  window.addEventListener('storage', storage)
  window.addEventListener('link-settings', applyPreference)
  media.addEventListener('change', applyPreference)
  return () => {
    window.removeEventListener('storage', storage)
    window.removeEventListener('link-settings', applyPreference)
    media.removeEventListener('change', applyPreference)
  }
}
