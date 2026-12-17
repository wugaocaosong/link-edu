// Keep the studio attribute for the existing scene styles and old browser bookmarks.
export function initializeUiVersion(target = window) {
  target.document.documentElement.dataset.uiVersion = 'studio'
  try { target.localStorage.removeItem('link-ui-version') } catch { /* Storage is optional. */ }
}
