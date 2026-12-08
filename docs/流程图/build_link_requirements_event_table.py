from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


OUT = Path(__file__).resolve().parent
PPTX = OUT / 'LINK需求分析阶段-事件表-可编辑.pptx'
PNG = OUT / 'LINK需求分析阶段-事件表-预览.png'
W, H = 13.333, 7.5
BG, INK, MUTED, GRID = 'F6F8FB', '263447', '66788A', 'D9E2EA'
RED, RED_BG = 'C93434', 'FDEEEE'
HEADERS = ['编号', '触发角色', '触发事件 / 条件', '系统响应', '输出 / 结果', '关联断点']
ROWS = [
    ['E01', '师范生', '提出核心痛点\n说明试讲、练习与回看场景', '记录问题与使用场景\n补充训练目标和反馈需求', '形成师范生\n需求记录', 'B1 需求表述不清'],
    ['E02', '指导教师', '提出指导需求\n说明观察、核验与反馈方式', '整理评价维度与证据要求\n明确复核方式及参与边界', '形成教师\n需求记录', 'B1 需求表述不清'],
    ['E03', '需求分析人员', '收集汇总师范生\n与指导教师的需求', '区分角色与场景\n整理功能、非功能需求及验收标准', '形成需求清单', 'B1 需求表述不清'],
    ['E04', 'LINK 产品 /\n开发团队', '接收需求清单\n开展技术、数据、隐私评估', '评估可行性、外部依赖与风险\n提出替代方案', '形成可行性\n与风险评估', 'B3 技术 / 数据风险'],
    ['E05', '需求分析人员', '发现需求超出本期范围\n或优先级存在冲突', '组织相关角色确认目标、范围与优先级\n记录延期需求', '形成确认后的\n本期范围', 'B2 范围与优先级冲突'],
    ['E06', '师范生、\n指导教师', '评审原型、流程及需求说明\n提出修改意见', '汇总意见并修订需求\n补充验收标准，未通过则再次评审', '形成评审通过\n的需求稿', 'B4 用户评审未通过'],
    ['E07', '需求分析人员', '相关角色确认需求与优先级\n评审通过', '固化需求范围、说明与验收标准\n建立版本记录', '形成需求基线\n并移交设计开发', '—'],
]
COL_WIDTHS = [0.72, 1.66, 2.75, 3.63, 2.17, 2.05]


def color(code):
    return RGBColor.from_string(code)


def set_cell(cell, text, *, size=13, bold=False, fg=INK, bg='FFFFFF', align=PP_ALIGN.CENTER):
    cell.fill.solid()
    cell.fill.fore_color.rgb = color(bg)
    cell.margin_left = Inches(.09)
    cell.margin_right = Inches(.09)
    cell.margin_top = Inches(.06)
    cell.margin_bottom = Inches(.06)
    tf = cell.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for idx, line in enumerate(text.split('\n')):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        p.font.name = 'SimHei'
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color(fg)


def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)

    table_shape = slide.shapes.add_table(len(ROWS) + 1, len(HEADERS), Inches(.28), Inches(.36), Inches(12.77), Inches(6.76))
    table = table_shape.table
    table.autofit = False
    for idx, width in enumerate(COL_WIDTHS):
        table.columns[idx].width = Inches(width)
    table.rows[0].height = Inches(.62)
    for r in range(1, len(ROWS) + 1):
        table.rows[r].height = Inches(.877)
    for c, header in enumerate(HEADERS):
        set_cell(table.cell(0, c), header, size=15, bold=True, fg='FFFFFF', bg='34485E')
    for r, row in enumerate(ROWS, 1):
        for c, value in enumerate(row):
            is_break = c == 5 and value != '—'
            bg = RED_BG if is_break else ('F1F5F8' if r % 2 == 0 else 'FFFFFF')
            fg = RED if is_break else INK
            size = 13.5 if c in (2, 3) else 13
            set_cell(table.cell(r, c), value, size=size, bold=(c == 0 or is_break), fg=fg, bg=bg)
    # Explicit editable cell borders in a restrained gray; red breakpoints remain the visual accent.
    for row in table.rows:
        for cell in row.cells:
            tc_pr = cell._tc.get_or_add_tcPr()
            for edge in ('a:lnL', 'a:lnR', 'a:lnT', 'a:lnB'):
                from pptx.oxml.xmlchemy import OxmlElement
                line = OxmlElement(edge)
                line.set('w', '9000')
                solid = OxmlElement('a:solidFill')
                rgb = OxmlElement('a:srgbClr')
                rgb.set('val', GRID)
                solid.append(rgb)
                line.append(solid)
                dash = OxmlElement('a:prstDash')
                dash.set('val', 'solid')
                line.append(dash)
                tc_pr.append(line)
    prs.save(PPTX)


def build_preview():
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC']
    fp = FontProperties(family='SimHei')
    fig, ax = plt.subplots(figsize=(16, 9), dpi=180)
    fig.patch.set_facecolor('#' + BG)
    ax.set_facecolor('#' + BG)
    ax.axis('off')
    widths = [v / sum(COL_WIDTHS) for v in COL_WIDTHS]
    tbl = ax.table(cellText=ROWS, colLabels=HEADERS, colWidths=widths,
                   cellLoc='center', bbox=[.02, .035, .96, .93], loc='center')
    tbl.auto_set_font_size(False)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor('#' + GRID)
        cell.set_linewidth(.8)
        cell.PAD = .035
        txt = cell.get_text()
        txt.set_fontproperties(fp)
        txt.set_va('center')
        txt.set_ha('center')
        if r == 0:
            cell.set_facecolor('#34485E')
            txt.set_color('white')
            txt.set_fontsize(12)
            txt.set_weight('bold')
        else:
            is_break = c == 5 and ROWS[r - 1][c] != '—'
            cell.set_facecolor('#' + (RED_BG if is_break else ('F1F5F8' if r % 2 == 0 else 'FFFFFF')))
            txt.set_color('#' + (RED if is_break else INK))
            txt.set_fontsize(10.5 if c in (2, 3) else 10)
            if c == 0 or is_break:
                txt.set_weight('bold')
    for row_idx in range(1, len(ROWS) + 1):
        for col_idx in range(len(HEADERS)):
            tbl[(row_idx, col_idx)].set_height(.118)
    for col_idx in range(len(HEADERS)):
        tbl[(0, col_idx)].set_height(.09)
    plt.savefig(PNG, facecolor=fig.get_facecolor(), bbox_inches='tight', pad_inches=.08)
    plt.close(fig)


if __name__ == '__main__':
    build_ppt()
    build_preview()
    print(PPTX)
