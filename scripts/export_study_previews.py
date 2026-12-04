"""Render the approved private round-one views. Does not issue or modify study reports."""
import argparse
import csv
import html
import json
import os
from pathlib import Path
import shutil
import sys
from urllib.parse import quote

from playwright.sync_api import sync_playwright

BACKEND = Path(__file__).resolve().parents[1] / 'backend'
sys.path.insert(0, str(BACKEND))
from flask import Flask
from services.study_delivery import GROUPS, render_view

STYLE = """body{margin:0;background:#eae5da;color:#282334;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}
main,header{max-width:1120px;margin:auto}header{box-sizing:border-box;padding:18px 4%;background:#fffaf2}
video{display:block;width:100%;max-height:55vh;background:#18151b}
a{color:#67446d}table{border-collapse:collapse;width:100%;background:#fffaf2}td,th{padding:.5em;border-bottom:1px solid #dfd5cc}
@media print{body{background:white}header{display:none}@page{size:A4;margin:15mm}}"""
BEHAVIOR = """
const video=document.querySelector('video'),paper=document.querySelector('.rmtr-paper');
let stop=null;
paper.addEventListener('click',e=>{
 const b=e.target.closest('button[data-seek]');if(!b)return;
 b.closest('article')?.querySelector('.annotation')?.setAttribute('open','');
 if(b.dataset.label)paper.querySelector('output').textContent=b.dataset.label;
 if(b.dataset.first){
  const rows=[...paper.querySelectorAll('[data-turn]')];
  rows.forEach(r=>r.classList.toggle('chosen',+r.dataset.turn>=+b.dataset.first&&+r.dataset.turn<=+b.dataset.last));
  const first=rows.find(r=>r.classList.contains('chosen'));if(first)first.parentElement.scrollTop=first.offsetTop-first.parentElement.offsetTop;
 }
 if(!b.dataset.seek){paper.querySelector('output').textContent+=' · 缺少可靠的录像定位';return}
 stop=b.dataset.end?Number(b.dataset.end)/1000:null;
 video.currentTime=Number(b.dataset.seek)/1000;video.play().catch(()=>{});
});
video.addEventListener('timeupdate',()=>{if(stop!==null&&video.currentTime>=stop){video.pause();stop=null}});
document.addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true));
"""

def page(title, body):
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+STYLE+'</style>'+body+'</html>'


def export(folder, blind):
    app = Flask('private-study-print', template_folder=str(BACKEND/'templates'))
    with next(blind.glob('*对照.csv')).open(encoding='utf-8-sig') as stream:
        media = {r['研究号']: blind/'评分员甲'/'media'/(r['盲片号']+'.webm') for r in csv.DictReader(stream)}
    for name in ('录像','PDF'):
        (folder/name).mkdir(exist_ok=True)
    index = []
    with app.app_context(), sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        tab = browser.new_page()
        for pid in sorted(code for codes in GROUPS.values() for code in codes):
            data = json.loads((folder/'工作底稿'/(pid+'-view.json')).read_text('utf8'))
            view, info = data['view'], data['info']
            assert pid == info['id'] and pid in GROUPS[view['group']]
            dest = folder/'录像'/(pid+'.webm')
            if not dest.exists():
                try:
                    os.link(media[pid],dest)
                except OSError:
                    shutil.copyfile(media[pid],dest)
            title = pid+' · '+view['group']+'组 · 首轮研究预览'
            paper = render_view(view,title=title,notice=info['source'],duration_ms=info['duration'])
            doc = page(title, '<header><a href="index.html">全部预览</a> · <a href="PDF/'+pid+'.pdf">查看 PDF</a>'
                       '<video controls playsinline preload="metadata" src="录像/'+pid+'.webm"></video></header><main>'+paper+
                       '</main><script>'+BEHAVIOR+'</script>')
            target=folder/(pid+'.html')
            target.write_text(doc,'utf8')
            tab.goto(target.as_uri())
            tab.locator('details').evaluate_all("items=>items.forEach(item=>item.open=true)")
            tab.pdf(path=str(folder/'PDF'/(pid+'.pdf')),format='A4',print_background=True,prefer_css_page_size=True)
            index.append(info)
        browser.close()
    with (folder/'核查索引.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['编号','分组','话轮/转写段','说话人待核','可定位诊断','可评分项','AI总分/5','逐字稿与动作来源','首轮归档状态','输入SHA256'])
        for i in index:
            writer.writerow([i[k] for k in ('id','group','turn_count','uncertain','anchors','scored','study_total','source','status','input_digest')])
    rows=''.join(f'<tr><td><a href="{i["id"]}.html">{i["id"]}</a></td><td>{i["group"]}</td><td>{i["turn_count"]}</td><td>{i["scored"]}/12</td><td>{i["anchors"]}</td><td><a href="PDF/{i["id"]}.pdf">PDF</a></td></tr>' for i in index)
    (folder/'index.html').write_text(page('首轮研究预览','<main><h1>首轮实验评课 · 研究预览</h1>'
        '<p>按论文三组回溯制作，未向参与者发放。<a href="'+quote('核查索引.csv')+'">核查索引</a></p>'
        '<table><tr><th>研究编号</th><th>组别</th><th>转写段</th><th>可评项目</th><th>可定位诊断</th><th>打印版</th></tr>'+rows+'</table></main>'),'utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('blind',type=Path)
    args=parser.parse_args()
    export(args.folder.resolve(),args.blind.resolve())
