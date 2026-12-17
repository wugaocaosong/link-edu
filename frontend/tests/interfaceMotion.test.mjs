import test from 'node:test'
import assert from 'node:assert/strict'
import { createMotionPreferences } from '../src/utils/motionPreferences.js'
import { initializeMotion, setMotionMode, motionMode } from '../src/utils/interfaceMotion.js'
import { resetSettings } from '../src/utils/settings.js'

test('motion follows the saved setting and system changes, even with a mounted canvas', t => {
  const browser = new EventTarget()
  const media = Object.assign(new EventTarget(), { matches:false })
  const doc = Object.assign(new EventTarget(), { documentElement:{dataset:{}}, visibilityState:'visible' })
  let saved
  const store = {
    getItem:() => saved,
    setItem:(_, value) => { saved=value },
    removeItem:() => { saved=undefined },
  }
  browser.document = doc
  browser.matchMedia = () => media
  Object.assign(globalThis, { window:browser, document:doc, localStorage:store })
  t.after(() => { delete globalThis.window; delete globalThis.document; delete globalThis.localStorage })
  const dispose = initializeMotion()
  const received = []
  const off = createMotionPreferences(browser).subscribe(p => received.push(p.reducedMotion))
  assert.equal(doc.documentElement.dataset.linkMotion, 'full')
  setMotionMode('quiet')
  assert.equal(JSON.parse(saved).interfaceMotion, 'quiet')
  assert.deepEqual(received, [false, true])
  setMotionMode('invalid')
  assert.equal(JSON.parse(saved).interfaceMotion, 'quiet')
  media.matches = true
  media.dispatchEvent(new Event('change'))
  setMotionMode('full')
  assert.equal(motionMode.value, 'full')
  assert.equal(doc.documentElement.dataset.linkMotion, 'quiet')
  media.matches = false
  media.dispatchEvent(new Event('change'))
  assert.equal(doc.documentElement.dataset.linkMotion, 'full')
  assert.equal(received.at(-1), false)
  off()
  dispose()
  saved = '{"interfaceMotion":"quiet"}'
  const disposeAgain = initializeMotion()
  assert.equal(doc.documentElement.dataset.linkMotion, 'quiet')
  resetSettings()
  assert.equal(doc.documentElement.dataset.linkMotion, 'full')
  disposeAgain()
})
