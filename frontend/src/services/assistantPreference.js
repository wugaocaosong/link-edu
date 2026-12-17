export const REPLY_PREFERENCE_LIMIT = 360

function keyFor(userId) {
  if (!userId) throw new Error('请先登录')
  return `link-assistant-reply-preference:${userId}`
}

export function validReplyPreference(text) {
  return typeof text === 'string' && text.length <= REPLY_PREFERENCE_LIMIT &&
    !/[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]/u.test(text)
}

export function readReplyPreference(userId) {
  try {
    const saved = localStorage.getItem(keyFor(userId))
    return validReplyPreference(saved) ? saved.trim() : ''
  } catch { return '' }
}

export function saveReplyPreference(userId, text) {
  const key = keyFor(userId)
  if (!validReplyPreference(text)) throw new Error('无效的回复偏好')
  if (text.trim()) localStorage.setItem(key, text.trim())
  else localStorage.removeItem(key)
}
