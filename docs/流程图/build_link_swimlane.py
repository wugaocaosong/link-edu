from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
from matplotlib.font_manager import FontProperties
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
PPTX = OUT / 'LINK核心业务泳道图-可编辑.pptx'
PNG = OUT / 'LINK核心业务泳道图-预览.png'

W, H = 13.333, 7.5
LEFT, RIGHT = 1.60, 13.05
TOP, ROW_H = 1.55, 1.09
CENTERS = [2.55, 4.43, 6.31, 8.19, 10.07, 11.95]
BOX_W, BOX_H = 1.55, 0.54
ROW_C = [TOP + ROW_H * (i + .5) for i in range(4)]

NAVY = '24364B'
INK = '263447'
MUTED = '66788A'
GRID = 'D9E2EA'
BG = 'F6F8FB'
LANES = [
    ('师范生', 'EAF2FF', '4776B8'),
    ('LINK 平台', 'EAF7F4', '2E8A78'),
    ('AI 服务', 'F1EDFF', '7561B2'),
    ('指导教师', 'FFF3E6', 'C47C35'),
]
BREAKS = {
    'B1': ('E9A23B', '设备 / 授权断点', '麦克风或服务不可用：说明缺项，允许检查授权后重试。'),
    'B2': ('DE6262', '语音 / AI 交互断点', '转写或虚拟学生回应失败：保留错误状态，支持重试或文字输入。'),
    'B3': ('D78732', '证据不足断点', '未达到报告条件：说明缺失证据，不补造分数，保留课堂记录。'),
    'B4': ('8A67C7', '报告生成断点', 'AI 报告生成失败：保留事件与生成状态，提供重新评课入口。'),
}

NODES = [
    # lane, stage, label, breakpoint id
    (0, 0, '登录 / 注册\n进入训练平台', None),
    (0, 1, '选择课程\n确认教学目标', None),
    (0, 2, '查看课堂情境\n确认设备与授权', None),
    (0, 3, '开始模拟授课\n提问 · 讲解 · 反馈', None),
    (0, 4, '查看报告与证据\n决定下一步', None),
    (0, 5, '选择练习任务\n进入关联复练', None),
    (1, 0, '账号与权限\n校验课程入口', None),
    (1, 1, '检查麦克风 / 服务\n确认授权状态', 'B1'),
    (1, 2, '创建课堂会话\n计时并记录事件', None),
    (1, 3, '保存时间戳事件\n支持课堂回看', None),
    (1, 4, '核对报告条件\n管理生成状态', 'B3'),
    (1, 5, '归档报告与任务\n关联复练课堂', None),
    (2, 2, '语音转写\n形成课堂文本', None),
    (2, 3, '生成虚拟学生回应\n语音 / 状态反馈', 'B2'),
    (2, 4, '分析课堂证据\n生成评课与建议', 'B4'),
    (2, 5, '匹配针对性练习\n形成练习候选', None),
    (3, 4, '复核报告证据\n补充专业意见', None),
    (3, 5, '给出指导建议\n确认后续练习方向', None),
]


def rgb(hex_value):
    return RGBColor.from_string(hex_value)


def add_text(shape, text, size, color=INK, bold=False, align=PP_ALIGN.CENTER):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(.07)
    tf.margin_right = Inches(.07)
    tf.margin_top = Inches(.035)
    tf.margin_bottom = Inches(.035)
    for i, line in enumerate(text.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.font.name = 'Microsoft YaHei'
        p.font.size = Pt(size if i == 0 else size - 1)
        p.font.bold = bold if i == 0 else False
        p.font.color.rgb = rgb(color)


def add_box(slide, x, y, w, h, text, fill, border, font_size=10, bold=True, radius=True):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.line.color.rgb = rgb(border)
    sh.line.width = Pt(1.1)
    add_text(sh, text, font_size, INK, bold)
    return sh


def add_line(slide, x1, y1, x2, y2, color='8C9BAB', width=1.1, arrow=True, dashed=False):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    if dashed:
        line.line.dash_style = 2
    if arrow:
        # Small editable triangle used as an arrowhead.
        size = .09
        if abs(x2 - x1) >= abs(y2 - y1):
            shape = MSO_SHAPE.CHEVRON
            tx = x2 - size / 2 if x2 > x1 else x2 - size / 2
            ty = y2 - size / 2
            tri = slide.shapes.add_shape(shape, Inches(tx), Inches(ty), Inches(size), Inches(size))
            tri.rotation = 0 if x2 > x1 else 180
        else:
            shape = MSO_SHAPE.DOWN_ARROW
            tx = x2 - size / 2
            ty = y2 - size / 2 if y2 > y1 else y2 - size / 2
            tri = slide.shapes.add_shape(shape, Inches(tx), Inches(ty), Inches(size), Inches(size))
            tri.rotation = 0 if y2 > y1 else 180
        tri.fill.solid()
        tri.fill.fore_color.rgb = rgb(color)
        tri.line.fill.background()


def ppt():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)

    title = slide.shapes.add_textbox(Inches(.55), Inches(.22), Inches(12.2), Inches(.38))
    add_text(title, 'LINK 模拟课堂训练与反馈闭环｜业务泳道图', 22, NAVY, True, PP_ALIGN.LEFT)
    subtitle = slide.shapes.add_textbox(Inches(.57), Inches(.70), Inches(12.2), Inches(.24))
    add_text(subtitle, '基于需求分析：从课程选择、模拟授课到证据评课、指导复练；断点均标出恢复路径', 10, MUTED, False, PP_ALIGN.LEFT)

    stages = ['进入与选课', '课前准备', '课堂启动', '互动与记录', '评课与复核', '练习与复练']
    for i, label in enumerate(stages):
        hdr = slide.shapes.add_textbox(Inches(CENTERS[i] - .82), Inches(1.12), Inches(1.64), Inches(.26))
        add_text(hdr, f'{i+1:02d}  {label}', 9, MUTED, True)

    # Swimlanes and labels.
    for i, (label, tint, accent) in enumerate(LANES):
        y = TOP + i * ROW_H
        band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(LEFT), Inches(y), Inches(RIGHT-LEFT), Inches(ROW_H))
        band.fill.solid(); band.fill.fore_color.rgb = rgb('FFFFFF' if i % 2 == 0 else 'F1F5F8')
        band.line.color.rgb = rgb(GRID); band.line.width = Pt(.7)
        tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(.42), Inches(y+.18), Inches(1.03), Inches(.69))
        tag.fill.solid(); tag.fill.fore_color.rgb = rgb(tint)
        tag.line.color.rgb = rgb(accent); tag.line.width = Pt(1.2)
        add_text(tag, label, 11, accent, True)

    # Node map used both by connectors and preview.
    coords = {}
    for lane, stage, label, bp in NODES:
        cx, cy = CENTERS[stage], ROW_C[lane]
        x, y = cx - BOX_W/2, cy - BOX_H/2
        _, _, accent = LANES[lane]
        fill = 'FFFFFF'
        border = accent
        if bp:
            color = BREAKS[bp][0]
            border = color
            fill = {'B1':'FFF8E9','B2':'FFF0EF','B3':'FFF5E9','B4':'F6F1FF'}[bp]
        sh = add_box(slide, x, y, BOX_W, BOX_H, label, fill, border, 9, True)
        coords[(lane, stage)] = (x, y, BOX_W, BOX_H)
        if bp:
            pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x+.04), Inches(y-.12), Inches(.32), Inches(.19))
            pill.fill.solid(); pill.fill.fore_color.rgb = rgb(BREAKS[bp][0])
            pill.line.fill.background()
            add_text(pill, bp, 7, 'FFFFFF', True)

    # Same-lane progression, then explicit hand-offs between roles/services.
    for lane, stages_in_lane in [(0, range(6)), (1, range(6)), (2, range(2,6)), (3, range(4,6))]:
        for st in list(stages_in_lane)[:-1]:
            a = coords[(lane, st)]; b = coords[(lane, st+1)]
            add_line(slide, a[0]+a[2]+.02, ROW_C[lane], b[0]-.02, ROW_C[lane], 'A5B2BF', .8)

    # Cross-lane hand-offs. Kept orthogonal/simple and behind visually distinct nodes.
    handoffs = [
        ((0,0),(1,0),'8C9BAB'), ((0,2),(1,1),'8C9BAB'),
        ((1,1),(1,2),'2E8A78'), ((1,2),(0,3),'8C9BAB'), ((1,2),(2,2),'7561B2'),
        ((2,2),(2,3),'7561B2'), ((2,3),(1,3),'7561B2'),
        ((1,3),(1,4),'2E8A78'), ((1,4),(2,4),'8C9BAB'), ((2,4),(1,4),'7561B2'),
        ((1,4),(0,4),'8C9BAB'), ((3,4),(3,5),'C47C35'),
        ((0,5),(1,5),'8C9BAB'), ((1,5),(2,5),'8C9BAB'),
    ]
    for (src, dst, color) in handoffs:
        a, b = coords[src], coords[dst]
        if src[1] == dst[1]:
            start_y = a[1] + a[3] if dst[0] > src[0] else a[1]
            end_y = b[1] if dst[0] > src[0] else b[1] + b[3]
            add_line(slide, CENTERS[src[1]], start_y, CENTERS[dst[1]], end_y, color, .85)
        else:
            sx = a[0]+a[2] if dst[1] > src[1] else a[0]
            ex = b[0] if dst[1] > src[1] else b[0]+b[2]
            add_line(slide, sx, ROW_C[src[0]], ex, ROW_C[dst[0]], color, .75)

    # Optional instructor guidance returns to the trainee around the outer edge.
    edge_x = 12.86
    add_line(slide, CENTERS[5]+BOX_W/2, ROW_C[3], edge_x, ROW_C[3], 'C47C35', .9, arrow=False)
    add_line(slide, edge_x, ROW_C[3], edge_x, ROW_C[0], 'C47C35', .9, arrow=False)
    add_line(slide, edge_x, ROW_C[0], CENTERS[5]+BOX_W/2+.02, ROW_C[0], 'C47C35', .9, arrow=True)

    # Breakpoint handling strip.
    strip_y = 6.05
    label = slide.shapes.add_textbox(Inches(.45), Inches(strip_y+.04), Inches(1.45), Inches(.28))
    add_text(label, '断点与恢复路径', 10, NAVY, True, PP_ALIGN.LEFT)
    card_xs = [1.92, 4.75, 7.58, 10.41]
    card_w = 2.67
    for idx, bp in enumerate(('B1','B2','B3','B4')):
        color, title_text, detail = BREAKS[bp]
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(card_xs[idx]), Inches(strip_y), Inches(card_w), Inches(1.03))
        card.fill.solid(); card.fill.fore_color.rgb = rgb('FFFFFF')
        card.line.color.rgb = rgb(color); card.line.width = Pt(1.2)
        tf = card.text_frame; tf.clear(); tf.word_wrap = True
        tf.margin_left = Inches(.13); tf.margin_right = Inches(.11); tf.margin_top = Inches(.08); tf.margin_bottom = Inches(.05)
        p = tf.paragraphs[0]; p.text = f'{bp}  {title_text}'; p.font.name = 'Microsoft YaHei'; p.font.size = Pt(9); p.font.bold = True; p.font.color.rgb = rgb(color)
        p2 = tf.add_paragraph(); p2.text = detail; p2.font.name = 'Microsoft YaHei'; p2.font.size = Pt(7.3); p2.font.color.rgb = rgb(INK)
    foot = slide.shapes.add_textbox(Inches(.47), Inches(7.18), Inches(12.25), Inches(.18))
    add_text(foot, '说明：指导教师复核为可选环节；课堂记录可回看。AI 结论须能回到有效证据，证据不足时不生成虚构评分。', 8, MUTED, False, PP_ALIGN.LEFT)
    prs.save(PPTX)


def preview():
    font = FontProperties(fname=r'C:\Windows\Fonts\msyh.ttc')
    fig = plt.figure(figsize=(16, 9), dpi=150, facecolor='#'+BG)
    ax = fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(H,0); ax.axis('off')
    ax.text(.55,.48,'LINK 模拟课堂训练与反馈闭环｜业务泳道图',fontproperties=font,fontsize=19,fontweight='bold',color='#'+NAVY,va='center')
    ax.text(.57,.83,'基于需求分析：从课程选择、模拟授课到证据评课、指导复练；断点均标出恢复路径',fontproperties=font,fontsize=9,color='#'+MUTED,va='center')
    stages = ['进入与选课','课前准备','课堂启动','互动与记录','评课与复核','练习与复练']
    for i,label in enumerate(stages):
        ax.text(CENTERS[i],1.27,f'{i+1:02d}  {label}',fontproperties=font,fontsize=8.5,color='#'+MUTED,ha='center',va='center')
    for i,(label,tint,accent) in enumerate(LANES):
        y=TOP+i*ROW_H
        ax.add_patch(Rectangle((LEFT,y),RIGHT-LEFT,ROW_H,facecolor='#'+('FFFFFF' if i%2==0 else 'F1F5F8'),edgecolor='#'+GRID,lw=.8))
        ax.add_patch(FancyBboxPatch((.42,y+.18),1.03,.69,boxstyle='round,pad=.04,rounding_size=.08',facecolor='#'+tint,edgecolor='#'+accent,lw=1.1))
        ax.text(.935,y+.525,label,fontproperties=font,fontsize=10,color='#'+accent,fontweight='bold',ha='center',va='center')
    cdict={}
    for lane,stage,text,bp in NODES:
        x=CENTERS[stage]-BOX_W/2; y=ROW_C[lane]-BOX_H/2
        accent=LANES[lane][2]; col=BREAKS[bp][0] if bp else accent
        fill={'B1':'FFF8E9','B2':'FFF0EF','B3':'FFF5E9','B4':'F6F1FF'}.get(bp,'FFFFFF')
        ax.add_patch(FancyBboxPatch((x,y),BOX_W,BOX_H,boxstyle='round,pad=.035,rounding_size=.075',facecolor='#'+fill,edgecolor='#'+col,lw=1.1))
        ax.text(CENTERS[stage],ROW_C[lane],text,fontproperties=font,fontsize=7.4,color='#'+INK,ha='center',va='center',linespacing=1.35)
        if bp:
            ax.add_patch(FancyBboxPatch((x+.04,y-.12),.32,.19,boxstyle='round,pad=.01,rounding_size=.04',facecolor='#'+col,edgecolor='none'))
            ax.text(x+.2,y-.025,bp,fontproperties=font,fontsize=6.2,color='white',fontweight='bold',ha='center',va='center')
        cdict[(lane,stage)]=(x,y,BOX_W,BOX_H)
    # Lane arrows
    for lane, stages_in_lane in [(0,range(6)),(1,range(6)),(2,range(2,6)),(3,range(4,6))]:
        seq=list(stages_in_lane)
        for st in seq[:-1]:
            ax.annotate('',(CENTERS[st+1]-BOX_W/2-.04,ROW_C[lane]),(CENTERS[st]+BOX_W/2+.04,ROW_C[lane]),arrowprops=dict(arrowstyle='-|>',color='#A5B2BF',lw=.8,mutation_scale=8))
    for (src,dst,color) in [(x[0],x[1],x[2]) for x in handoffs]:
        a,b=cdict[src],cdict[dst]
        if src[1]==dst[1]:
            sy=a[1]+a[3] if dst[0]>src[0] else a[1]
            ey=b[1] if dst[0]>src[0] else b[1]+b[3]
            ax.annotate('',(CENTERS[dst[1]],ey),(CENTERS[src[1]],sy),arrowprops=dict(arrowstyle='-|>',color='#'+color,lw=.7,mutation_scale=7,connectionstyle='arc3,rad=0'))
        else:
            sx=a[0]+a[2] if dst[1]>src[1] else a[0]
            ex=b[0] if dst[1]>src[1] else b[0]+b[2]
            ax.annotate('',(ex,ROW_C[dst[0]]),(sx,ROW_C[src[0]]),arrowprops=dict(arrowstyle='-|>',color='#'+color,lw=.65,mutation_scale=7,connectionstyle='angle3,angleA=0,angleB=90'))
    edge_x=12.86
    ax.plot([CENTERS[5]+BOX_W/2,edge_x],[ROW_C[3],ROW_C[3]],color='#C47C35',lw=.8)
    ax.plot([edge_x,edge_x],[ROW_C[3],ROW_C[0]],color='#C47C35',lw=.8)
    ax.annotate('',(CENTERS[5]+BOX_W/2+.02,ROW_C[0]),(edge_x,ROW_C[0]),arrowprops=dict(arrowstyle='-|>',color='#C47C35',lw=.8,mutation_scale=7))
    ax.text(.45,6.17,'断点与恢复路径',fontproperties=font,fontsize=9.2,color='#'+NAVY,fontweight='bold',va='center')
    for idx,bp in enumerate(('B1','B2','B3','B4')):
        color,title_text,detail=BREAKS[bp]; x=[1.92,4.75,7.58,10.41][idx]
        ax.add_patch(FancyBboxPatch((x,6.05),2.67,1.03,boxstyle='round,pad=.04,rounding_size=.07',facecolor='white',edgecolor='#'+color,lw=1.1))
        ax.text(x+.12,6.24,f'{bp}  {title_text}',fontproperties=font,fontsize=8.1,color='#'+color,fontweight='bold',va='center')
        ax.text(x+.12,6.62,detail,fontproperties=font,fontsize=6.6,color='#'+INK,va='center',wrap=True)
    ax.text(.47,7.27,'说明：指导教师复核为可选环节；课堂记录可回看。AI 结论须能回到有效证据，证据不足时不生成虚构评分。',fontproperties=font,fontsize=7.2,color='#'+MUTED,va='center')
    fig.savefig(PNG,dpi=150,facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == '__main__':
    # Keep connector drawing data available to the preview routine.
    handoffs = [
        ((0,0),(1,0),'8C9BAB'), ((0,2),(1,1),'8C9BAB'),
        ((1,1),(1,2),'2E8A78'), ((1,2),(0,3),'8C9BAB'), ((1,2),(2,2),'7561B2'),
        ((2,2),(2,3),'7561B2'), ((2,3),(1,3),'7561B2'),
        ((1,3),(1,4),'2E8A78'), ((1,4),(2,4),'8C9BAB'), ((2,4),(1,4),'7561B2'),
        ((1,4),(0,4),'8C9BAB'), ((3,4),(3,5),'C47C35'),
        ((0,5),(1,5),'8C9BAB'), ((1,5),(2,5),'8C9BAB'),
    ]
    ppt()
    preview()
    print(PPTX)
    print(PNG)
