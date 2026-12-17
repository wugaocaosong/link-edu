// Local reading only. Limit Office extraction to slide/document paragraphs.
export async function readMaterial(file) {
  if (file.size > 25 * 1024 ** 2) throw new Error('单个辅助材料请控制在 25 MB 以内。')
  const ext = file.name.split('.').pop().toLowerCase()
  const mime = { png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', webp:'image/webp', pdf:'application/pdf' }[ext]
  if (typeof mime === 'string') {
    const url = URL.createObjectURL(new Blob([file],{type:mime}))
    return { kind:ext === 'pdf' ? 'pdf' : 'image', url }
  }
  if (file.size > 8 * 1024 ** 2) throw new Error('文字材料请控制在 8 MB 以内。')
  if (['txt','md'].includes(ext)) return {kind:'text',text:(await file.text()).slice(0,50000)}
  if (!['docx','pptx'].includes(ext)) throw new Error('可打开 PDF、DOCX、PPTX、纯文本或常用图片。')
  const { unzipSync, strFromU8 } = await import('fflate')
  let bytes = 0
  const docs = unzipSync(new Uint8Array(await file.arrayBuffer()),{filter({name,originalSize}) {
    if (!/^(word\/document|ppt\/slides\/slide\d+)\.xml$/.test(name)) return false
    bytes += originalSize
    if (bytes > 8*1024**2) throw new Error('材料正文过长，请将文件导出为 PDF。')
    return true
  }})
  const lines = []
  for (const key of Object.keys(docs).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))) {
    const doc = new DOMParser().parseFromString(strFromU8(docs[key]),'application/xml')
    if (key.startsWith('ppt/')) lines.push('第 '+key.match(/\d+/)[0]+' 页')
    for (const p of doc.getElementsByTagNameNS('*','p')) {
      const text = Array.from(p.getElementsByTagNameNS('*','t'),t=>t.textContent).join('')
      if (text) lines.push(text)
    }
  }
  if (!lines.length) throw new Error('未读取到文字，请导出为 PDF 或图片后再核对。')
  return {kind:'text',text:lines.join('\n').slice(0,50000)}
}
