import { unzipSync, strFromU8 } from 'fflate'

async function pdfText(data) {
  const { getDocument, GlobalWorkerOptions } = await import('pdfjs-dist/build/pdf.mjs')
  const { default: worker } = await import('pdfjs-dist/build/pdf.worker.min.mjs?url')
  GlobalWorkerOptions.workerSrc = worker
  const maps = import.meta.glob('/node_modules/pdfjs-dist/cmaps/*.bcmap', {query:'?url', import:'default'})
  class LocalMaps {
    async fetch({kind, filename}) {
      const resolve = maps['/node_modules/pdfjs-dist/cmaps/'+filename]
      if(kind !== 'cMapUrl' || !resolve) throw new Error('未找到所需字符映射，请粘贴正文。')
      const res = await fetch(await resolve())
      if (!res.ok) throw new Error('无法读取字符映射，请粘贴正文。')
      return new Uint8Array(await res.arrayBuffer())
    }
  }
  const task=getDocument({data,isEvalSupported:false,useSystemFonts:true,useWorkerFetch:false,BinaryDataFactory:LocalMaps})
  try {
    const pdf=await task.promise
    if(pdf.numPages>80) throw new Error('请选取 80 页以内的教案。')
    const pages=[]
    for(let i=1;i<=pdf.numPages;i++) {
      const page=await pdf.getPage(i)
      const content=await page.getTextContent()
      pages.push(content.items.map(t=>(t.str||'')+(t.hasEOL?'\n':'')).join(''))
    }
    return pages.join('\n')
  } finally {await task.destroy()}
}
function docxText(data) {
  const file=unzipSync(data,{filter:entry=>entry.name==='word/document.xml' && entry.originalSize<8*1024*1024})['word/document.xml']
  if(!file) throw new Error('找不到可读取的 Word 正文，请粘贴教案。')
  const xml=new DOMParser().parseFromString(strFromU8(file),'application/xml')
  return [...xml.getElementsByTagNameNS('*','p')].map(p=>[...p.getElementsByTagNameNS('*','t')].map(t=>t.textContent).join('')).join('\n')
}
export async function readPlan(file) {
  if(file.size>12*1024*1024) throw new Error('文件超过 12 MB，请粘贴关键章节。')
  const data=new Uint8Array(await file.arrayBuffer())
  let text
  if(/\.docx$/i.test(file.name)) text=docxText(data)
  else if(/\.pdf$/i.test(file.name)) text=await pdfText(data)
  else if(/\.(txt|md)$/i.test(file.name)) text=new TextDecoder().decode(data)
  else throw new Error('请选择 DOCX、文字版 PDF、TXT 或 MD 文件。')
  if(!text.trim()) throw new Error('没有读到文字。扫描件请粘贴识别后的正文。')
  return text.trim()
}
