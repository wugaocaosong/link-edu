from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon
from matplotlib.font_manager import FontProperties
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


OUT = Path(__file__).resolve().parent
PPTX = OUT / 'LINK需求分析阶段-泳道图-可编辑.pptx'
PNG = OUT / 'LINK需求分析阶段-泳道图-预览.png'
W, H = 13.333, 6.65
LEFT, RIGHT, TOP, ROW_H = 1.68, 13.05, .72, 1.02
CENTERS = [2.55, 4.43, 6.31, 8.19, 10.07, 11.95]
BOX_W, BOX_H = 1.56, .66
ROW_C = [TOP + ROW_H * (i + .5) for i in range(4)]
INK, MUTED, GRID, BG = '263447', '66788A', 'D9E2EA', 'F6F8FB'
LANES = [
    ('师范生', 'EAF2FF', '4776B8'),
    ('指导教师', 'FFF3E6', 'C47C35'),
    ('需求分析人员', 'EAF7F4', '2E8A78'),
    ('LINK 产品 / 开发团队', 'F1EDFF', '7561B2'),
]
BREAKS = {
    'B1': ('C93434', '需求表述不清', '需求模糊或矛盾时，回访相关角色，\n补齐场景、术语和验收预期。'),
    'B2': ('C93434', '范围与优先级冲突', '明确本期目标与优先级；超出范围的\n内容记录为后续需求。'),
    'B3': ('C93434', '技术 / 数据风险', '评估可行性、隐私和外部依赖；\n记录风险与替代方案后再确认。'),
    'B4': ('C93434', '用户评审未通过', '按师范生与教师意见修订并重新评审；\n未确认前不冻结需求基线。'),
}
NODES = [
    (0,0,'提出核心痛点\n缺少试讲与反馈',None),(0,1,'说明使用场景\n练习 · 回看 · 复练',None),
    (0,2,'明确训练目标\n频次与反馈形式',None),(0,3,'评审原型与流程\n反馈易用性',None),(0,4,'确认需求与优先级',None),(0,5,'确认交付结果',None),
    (1,0,'提出指导需求\n过程可观察、证据可核',None),(1,1,'补充评价要求\n维度 · 证据 · 建议',None),
    (1,2,'说明复核方式\n证据与指导参与',None),(1,3,'复核报告示例\n提出专业意见',None),(1,4,'确认评价边界',None),(1,5,'确认指导参与方式',None),
    (2,0,'收集现状与问题',None),(2,1,'访谈并汇总\n不同角色的需求',None),
    (2,2,'整理角色与场景\n功能 / 非功能需求','B1'),(2,3,'组织评审\n记录冲突与风险',None),
    (2,4,'按意见修订\n补充验收标准','B4'),(2,5,'形成需求基线\n需求说明 + 验收标准',None),
    (3,1,'说明资源与约束',None),(3,2,'提出系统能力范围\n模拟训练 · 证据反馈',None),
    (3,3,'评估技术、数据\n隐私与可行性','B3'),(3,4,'明确本期范围\n确定优先级','B2'),(3,5,'移交设计与开发',None),
]
STAGES = ['需求提出','用户调研','需求分析','可行性与评审','确认与修订','需求基线']


def rgb(h): return RGBColor.from_string(h)


def text_in(shape, text, size=9, color=INK, bold=False, align=PP_ALIGN.CENTER):
    tf=shape.text_frame; tf.clear(); tf.word_wrap=True; tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    tf.margin_left=Inches(.06); tf.margin_right=Inches(.06); tf.margin_top=Inches(.025); tf.margin_bottom=Inches(.025)
    for i,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.text=line; p.alignment=align
        p.space_before=Pt(0); p.space_after=Pt(0); p.line_spacing=1.0
        p.font.name='SimHei'; p.font.size=Pt(size if i==0 else size-1); p.font.bold=bold; p.font.color.rgb=rgb(color)


def add_arrow(slide,x1,y1,x2,y2,color='95A4B3',width=.9):
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb=rgb(color); line.line.width=Pt(width)
    # Editable, compact arrowhead triangle.
    size=.11
    if abs(x2-x1)>=abs(y2-y1):
        tri=slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x2-size/2), Inches(y2-size/2), Inches(size), Inches(size))
        tri.rotation=0 if x2>=x1 else 180
    else:
        tri=slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x2-size/2), Inches(y2-size/2), Inches(size), Inches(size))
        tri.rotation=0 if y2>=y1 else 180
    tri.fill.solid(); tri.fill.fore_color.rgb=rgb(color); tri.line.fill.background()


def make_ppt():
    prs=Presentation(); prs.slide_width=Inches(W); prs.slide_height=Inches(H)
    s=prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=rgb(BG)
    for i,label in enumerate(STAGES):
        t=s.shapes.add_textbox(Inches(CENTERS[i]-.84), Inches(.30), Inches(1.68), Inches(.28))
        text_in(t,f'{i+1:02d}  {label}',10,MUTED,True)
    for i,(label,tint,accent) in enumerate(LANES):
        y=TOP+i*ROW_H
        band=s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(LEFT), Inches(y), Inches(RIGHT-LEFT), Inches(ROW_H))
        band.fill.solid(); band.fill.fore_color.rgb=rgb('FFFFFF' if i%2==0 else 'F1F5F8'); band.line.color.rgb=rgb(GRID); band.line.width=Pt(.7)
        tag=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(.25), Inches(y+.15), Inches(1.34), Inches(.72))
        tag.fill.solid(); tag.fill.fore_color.rgb=rgb(tint); tag.line.color.rgb=rgb(accent); tag.line.width=Pt(1.1)
        text_in(tag,label,10.5,accent,True)
    coords={}
    for lane,stage,label,bp in NODES:
        x=CENTERS[stage]-BOX_W/2; y=ROW_C[lane]-BOX_H/2
        edge=BREAKS[bp][0] if bp else LANES[lane][2]
        fill='FDEEEE' if bp else 'FFFFFF'
        sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(BOX_W), Inches(BOX_H))
        sh.fill.solid(); sh.fill.fore_color.rgb=rgb(fill); sh.line.color.rgb=rgb(edge); sh.line.width=Pt(1.1)
        text_in(sh,label,10.5,INK,True)
        coords[(lane,stage)]=(x,y,BOX_W,BOX_H)
        if bp:
            pill=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x+.04), Inches(y-.12), Inches(.39), Inches(.20))
            pill.fill.solid(); pill.fill.fore_color.rgb=rgb(edge); pill.line.fill.background(); text_in(pill,bp,7.5,'FFFFFF',True)
    # Role progression arrows are short and stay in the whitespace between nodes.
    for lane, stages in [(0,[0,1,2,3,4,5]),(1,[0,1,2,3,4,5]),(2,[0,1,2,3,4,5]),(3,[1,2,3,4,5])]:
        for a,b in zip(stages,stages[1:]):
            left=coords[(lane,a)]; right=coords[(lane,b)]
            add_arrow(s,left[0]+left[2]+.025,ROW_C[lane],right[0]-.025,ROW_C[lane],'A5B2BF',.75)
    # Requirements hand-offs between roles.
    links=[((0,0),(2,1)),((1,0),(2,1)),((2,1),(3,2)),((3,2),(3,3)),((2,2),(2,3)),
           ((0,3),(2,4)),((1,3),(2,4)),((3,3),(3,4)),((3,4),(2,4)),((2,4),(2,5)),((2,5),(3,5))]
    for (src,dst) in links:
        a=coords[src]; b=coords[dst]
        if src[1]==dst[1]:
            start=(a[0]+a[2]/2, a[1]+a[3] if dst[0]>src[0] else a[1])
            end=(b[0]+b[2]/2, b[1] if dst[0]>src[0] else b[1]+b[3])
        else:
            start=(a[0]+a[2] if dst[1]>src[1] else a[0], ROW_C[src[0]])
            end=(b[0] if dst[1]>src[1] else b[0]+b[2], ROW_C[dst[0]])
        add_arrow(s,*start,*end,'8798A9',.8)
    # Four distinct requirement breakpoints, with clear response paths.
    lab=s.shapes.add_textbox(Inches(.30), Inches(5.22), Inches(1.35), Inches(.30)); text_in(lab,'需求断点',11,'C93434',True,PP_ALIGN.LEFT)
    xs=[1.90,4.72,7.54,10.36]
    for i,bp in enumerate(('B1','B2','B3','B4')):
        color,head,detail=BREAKS[bp]
        card=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(xs[i]), Inches(5.08), Inches(2.70), Inches(1.10))
        card.fill.solid(); card.fill.fore_color.rgb=rgb('FFFFFF'); card.line.color.rgb=rgb(color); card.line.width=Pt(1.15)
        tf=card.text_frame; tf.clear(); tf.word_wrap=True; tf.margin_left=Inches(.12); tf.margin_right=Inches(.10); tf.margin_top=Inches(.08); tf.margin_bottom=Inches(.05)
        p=tf.paragraphs[0]; p.text=f'{bp}  {head}'; p.font.name='SimHei'; p.font.size=Pt(10); p.font.bold=True; p.font.color.rgb=rgb(color)
        p=tf.add_paragraph(); p.text=detail; p.font.name='SimHei'; p.font.size=Pt(8.5); p.font.color.rgb=rgb(INK)
    foot=s.shapes.add_textbox(Inches(.30), Inches(6.30), Inches(12.65), Inches(.20))
    text_in(foot,'需求边界：LINK 支持模拟教学练习与证据型反馈；不替代指导教师判断，也不作为教师资格认证或真实学习效果测量。',8.5,MUTED,False,PP_ALIGN.LEFT)
    prs.save(PPTX)


def make_preview():
    font=FontProperties(fname=r'C:\Windows\Fonts\simhei.ttf')
    fig=plt.figure(figsize=(16,8),dpi=150,facecolor='#'+BG); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(H,0); ax.axis('off')
    for i,label in enumerate(STAGES): ax.text(CENTERS[i],.45,f'{i+1:02d}  {label}',fontproperties=font,fontsize=10,color='#'+MUTED,fontweight='bold',ha='center',va='center')
    for i,(label,tint,accent) in enumerate(LANES):
        y=TOP+i*ROW_H; ax.add_patch(Rectangle((LEFT,y),RIGHT-LEFT,ROW_H,facecolor='#'+('FFFFFF' if i%2==0 else 'F1F5F8'),edgecolor='#'+GRID,lw=.8))
        ax.add_patch(FancyBboxPatch((.25,y+.15),1.34,.72,boxstyle='round,pad=.04,rounding_size=.08',facecolor='#'+tint,edgecolor='#'+accent,lw=1.1))
        ax.text(.92,y+.51,label,fontproperties=font,fontsize=10.5,color='#'+accent,fontweight='bold',ha='center',va='center')
    coords={}
    for lane,stage,label,bp in NODES:
        x=CENTERS[stage]-BOX_W/2; y=ROW_C[lane]-BOX_H/2; edge=BREAKS[bp][0] if bp else LANES[lane][2]
        fill='FDEEEE' if bp else 'FFFFFF'
        ax.add_patch(FancyBboxPatch((x,y),BOX_W,BOX_H,boxstyle='round,pad=.035,rounding_size=.07',facecolor='#'+fill,edgecolor='#'+edge,lw=1.05))
        ax.text(CENTERS[stage],ROW_C[lane],label,fontproperties=font,fontsize=9.4,color='#'+INK,fontweight='bold',ha='center',va='center',linespacing=1.2)
        if bp:
            ax.add_patch(FancyBboxPatch((x+.04,y-.12),.39,.20,boxstyle='round,pad=.01,rounding_size=.04',facecolor='#'+edge,edgecolor='#'+edge))
            ax.text(x+.235,y-.02,bp,fontproperties=font,fontsize=7.2,color='white',fontweight='bold',ha='center',va='center')
        coords[(lane,stage)]=(x,y,BOX_W,BOX_H)
    for lane,stages in [(0,[0,1,2,3,4,5]),(1,[0,1,2,3,4,5]),(2,[0,1,2,3,4,5]),(3,[1,2,3,4,5])]:
        for a,b in zip(stages,stages[1:]): ax.annotate('',(CENTERS[b]-BOX_W/2-.03,ROW_C[lane]),(CENTERS[a]+BOX_W/2+.03,ROW_C[lane]),arrowprops=dict(arrowstyle='-|>',color='#A5B2BF',lw=.75,mutation_scale=7))
    links=[((0,0),(2,1)),((1,0),(2,1)),((2,1),(3,2)),((3,2),(3,3)),((2,2),(2,3)),((0,3),(2,4)),((1,3),(2,4)),((3,3),(3,4)),((3,4),(2,4)),((2,4),(2,5)),((2,5),(3,5))]
    for src,dst in links:
        a=coords[src]; b=coords[dst]
        if src[1]==dst[1]: start=(CENTERS[src[1]],a[1]+a[3] if dst[0]>src[0] else a[1]); end=(CENTERS[dst[1]],b[1] if dst[0]>src[0] else b[1]+b[3])
        else: start=(a[0]+a[2] if dst[1]>src[1] else a[0],ROW_C[src[0]]); end=(b[0] if dst[1]>src[1] else b[0]+b[2],ROW_C[dst[0]])
        ax.annotate('',end,start,arrowprops=dict(arrowstyle='-|>',color='#8798A9',lw=.72,mutation_scale=7,connectionstyle='angle3,angleA=0,angleB=90'))
    ax.text(.30,5.23,'需求断点',fontproperties=font,fontsize=10.5,color='#C93434',fontweight='bold',va='center')
    for i,bp in enumerate(('B1','B2','B3','B4')):
        color,head,detail=BREAKS[bp]; x=[1.90,4.72,7.54,10.36][i]
        ax.add_patch(FancyBboxPatch((x,5.08),2.70,1.10,boxstyle='round,pad=.04,rounding_size=.07',facecolor='white',edgecolor='#'+color,lw=1.15))
        ax.text(x+.12,5.32,f'{bp}  {head}',fontproperties=font,fontsize=9.6,color='#'+color,fontweight='bold',va='center')
        ax.text(x+.12,5.78,detail,fontproperties=font,fontsize=7.9,color='#'+INK,va='center',ha='left',linespacing=1.35)
    ax.text(.30,6.40,'需求边界：LINK 支持模拟教学练习与证据型反馈；不替代指导教师判断，也不作为教师资格认证或真实学习效果测量。',fontproperties=font,fontsize=8,color='#'+MUTED,va='center')
    fig.savefig(PNG,dpi=150,facecolor=fig.get_facecolor()); plt.close(fig)


if __name__=='__main__':
    make_ppt(); make_preview()
    print(PPTX); print(PNG)
