from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn

OUT = r'E:\codex\link-edu-latest\docs\竞品分析\LINK国内竞品分析-单页.pptx'
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])

BG, INK, MUTED = 'F7F0E5', '332A2B', '766A61'
RUST, GRID, WHITE, PLUM, LINKROW, SOFT = 'A9502D', 'DCCDB8', 'FFFCF7', '382C3B', 'F4E5D1', 'F1E9DE'
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = RGBColor.from_string(BG)

def fill(cell, color):
    cell.fill.solid()
    cell.fill.fore_color.rgb = RGBColor.from_string(color)

def border(cell, color=GRID, width='6500'):
    tc_pr = cell._tc.get_or_add_tcPr()
    for edge in ('lnL', 'lnR', 'lnT', 'lnB'):
        tag = qn('a:' + edge)
        el = tc_pr.find(tag)
        if el is None:
            el = OxmlElement('a:' + edge)
            tc_pr.append(el)
        el.set('w', width)
        sf = OxmlElement('a:solidFill')
        c = OxmlElement('a:srgbClr')
        c.set('val', color)
        sf.append(c)
        el.append(sf)
        dash = OxmlElement('a:prstDash')
        dash.set('val', 'solid')
        el.append(dash)

def textbox(x, y, w, h, text, size, color=INK, bold=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0)
    tf.margin_top = tf.margin_bottom = Inches(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.space_before = p.space_after = Pt(0)
    run = p.add_run()
    run.text = text
    run.font.name = 'Microsoft YaHei'
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    run._r.get_or_add_rPr().set(qn('a:ea'), 'Microsoft YaHei')
    return shape

textbox(.62, .34, 12.0, .52, 'LINK 国内竞品分析', 30, INK, True)
textbox(.64, .92, 12.0, .34, '国内相关产品沿两条路径布局：AI 课堂诊断与师范生模拟实训', 14, MUTED)
rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.64), Inches(1.34), Inches(.66), Inches(.045))
rule.fill.solid()
rule.fill.fore_color.rgb = RGBColor.from_string(RUST)
rule.line.fill.background()

headers = ['产品', '核心能力', '体验门槛', '对 LINK 的对标观察']
rows = [
    ['小橘师范', '沉浸式微格训练舱；动态数字学生互动；动作、语言与教学内容多模态诊断', '高校平台与实训空间为主；公开资料未见个人自助试用入口', '最接近的模拟实训标杆，强在沉浸体验与多模态采集'],
    ['课镜智教', 'AI 课堂观察与诊断报告；官网展示分钟级课堂片段分析', '官网有登录与免费注册入口；实际可用范围以注册后为准', '可对照证据时间点、报告可读性与建议表达'],
    ['可可智慧教育', '多种课堂观察模型；支持人工评课及 AI / 人工结果对比', '登录需组织编号和平台账号；通常要由学校或平台开通', '可对照多框架评课、模板管理与教研协作'],
    ['EduClaw 授课评测', '面向课后总结、课堂监管与磨课验收的教师授课评测', '可申请 1 小时体验；需独立 UL 账号凭证，你的账号信息尚未收到', '可对照机构工作流与标准化测评，体验链路仍需补齐'],
    ['LINK（本项目）', 'AI 模拟课堂练习；课堂录像与时间点证据回看；LINK 量规反馈', '当前项目体验环境', '机会在于把模拟练习、证据回看和下一步反馈串成线上闭环'],
]
urls = {
    '小橘师范': 'https://ein.ynnu.edu.cn/info/1026/2061.htm',
    '课镜智教': 'https://www.haoxuefa.com/',
    '可可智慧教育': 'https://cloud.cocorobo.cn/help/docs/%E8%AF%BE%E5%A0%82%E8%A7%82%E5%AF%9F.html',
    'EduClaw 授课评测': 'https://www.educlawai.com/products/teacher-lesson-evaluation',
}

table = slide.shapes.add_table(6, 4, Inches(.62), Inches(1.52), Inches(12.08), Inches(4.52)).table
for i, width in enumerate([1.72, 4.02, 2.82, 3.52]):
    table.columns[i].width = Inches(width)
for i, height in enumerate([.43, .82, .78, .82, .82, .85]):
    table.rows[i].height = Inches(height)

for ci, title in enumerate(headers):
    cell = table.cell(0, ci)
    cell.text = ''
    fill(cell, PLUM)
    border(cell, PLUM, '5000')
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left, cell.margin_right = Inches(.15), Inches(.12)
    p = cell.text_frame.paragraphs[0]
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = title
    run.font.name = 'Microsoft YaHei'
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = RGBColor.from_string('FFFFFF')
    run._r.get_or_add_rPr().set(qn('a:ea'), 'Microsoft YaHei')

for ri, row in enumerate(rows, start=1):
    for ci, text in enumerate(row):
        cell = table.cell(ri, ci)
        cell.text = ''
        fill(cell, LINKROW if ri == 5 else (WHITE if ri % 2 else SOFT))
        border(cell)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left, cell.margin_right = Inches(.15), Inches(.12)
        cell.margin_top, cell.margin_bottom = Inches(.045), Inches(.03)
        p = cell.text_frame.paragraphs[0]
        p.space_before = p.space_after = Pt(0)
        p.line_spacing = 1.08
        run = p.add_run()
        run.text = text
        run.font.name = 'Microsoft YaHei'
        run.font.size = Pt(14 if ci == 0 else 12.5)
        run.font.bold = ci == 0 or (ri == 5 and ci == 3)
        run.font.color.rgb = RGBColor.from_string(RUST if ci == 0 and ri == 5 else INK)
        run._r.get_or_add_rPr().set(qn('a:ea'), 'Microsoft YaHei')
        if ci == 0 and text in urls:
            run.hyperlink.address = urls[text]

band = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(.62), Inches(6.22), Inches(12.08), Inches(.68))
band.fill.solid()
band.fill.fore_color.rgb = RGBColor.from_string(PLUM)
band.line.fill.background()
textbox(.84, 6.30, 1.55, .48, 'LINK 的机会', 13, 'F0BC7C', True)
textbox(2.35, 6.27, 10.05, .54, '让师范生在线反复练习，并把课堂行为、时间点证据与可执行反馈放在同一条流程里。', 15, 'FFFFFF', True)

foot = slide.shapes.add_textbox(Inches(.64), Inches(7.04), Inches(12.0), Inches(.25))
tf = foot.text_frame
tf.clear()
tf.word_wrap = False
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
p = tf.paragraphs[0]
p.space_after = Pt(0)
sources = [
    ('来源：', None),
    ('小橘师范', urls['小橘师范']),
    ('  ·  课镜智教', urls['课镜智教']),
    ('  ·  可可智慧教育', urls['可可智慧教育']),
    ('  ·  EduClaw', urls['EduClaw 授课评测']),
    ('  |  产品能力与体验入口按公开页面整理，2026.12', None),
]
for label, url in sources:
    run = p.add_run()
    run.text = label
    run.font.name = 'Microsoft YaHei'
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    run._r.get_or_add_rPr().set(qn('a:ea'), 'Microsoft YaHei')
    if url:
        run.hyperlink.address = url

prs.core_properties.title = 'LINK 国内竞品分析'
prs.core_properties.subject = 'AI 微格教学与课堂评课产品对比'
prs.core_properties.author = 'LINK'
prs.save(OUT)
print(OUT)
