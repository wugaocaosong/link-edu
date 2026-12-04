"""Create a presentation-ready chart from the 2025 Ministry of Education statistics."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

FONT_PATH = Path(r"C:\Windows\Fonts\msyh.ttc")
if FONT_PATH.exists():
    font_manager.fontManager.addfont(str(FONT_PATH))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(FONT_PATH)).get_name()
plt.rcParams["axes.unicode_minus"] = False

BG = "#F4F7FB"
INK = "#17243A"
MUTED = "#65748B"
GRID = "#E7EDF5"
BLUE = "#3B82F6"
CYAN = "#16B8A6"
VIOLET = "#8B7CF6"
PALE_BLUE = "#DCEAFF"
PALE_MINT = "#D8F5EF"


def add_card(ax):
    ax.set_facecolor("white")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.tick_params(axis="both", length=0, colors=MUTED, labelsize=10, pad=8)


def add_rounded_bar(ax, x, width, height, color, label, label_y_offset):
    bar = FancyBboxPatch(
        (x - width / 2, 0), width, height,
        boxstyle="round,pad=0,rounding_size=0.12",
        linewidth=0, facecolor=color, zorder=3,
        transform=ax.transData,
    )
    ax.add_patch(bar)
    ax.text(x, height + label_y_offset, label, ha="center", va="bottom",
            color=INK, fontsize=12, fontweight="bold", zorder=4)


fig = plt.figure(figsize=(16, 9), facecolor=BG)
fig.subplots_adjust(left=0.06, right=0.96, top=0.80, bottom=0.20, wspace=0.28)
gs = fig.add_gridspec(1, 2, width_ratios=[0.92, 1.65])
ax_schools = fig.add_subplot(gs[0, 0])
ax_students = fig.add_subplot(gs[0, 1])

# Header
fig.text(0.06, 0.93, "中国教育规模与高校用户基础", color=INK,
         fontsize=27, fontweight="bold", ha="left", va="center")
fig.text(0.06, 0.875,
         "2025 年教育事业统计｜展示全国教育生态与高校覆盖面，不代表 LINK 的客户数或可服务市场",
         color=MUTED, fontsize=12, ha="left", va="center")
fig.text(0.96, 0.93, "2025", color=BLUE, fontsize=16, fontweight="bold", ha="right")

# Left card: institution counts, both converted to units of 10,000 schools.
add_card(ax_schools)
ax_schools.set_title("院校基数", loc="left", pad=20, color=INK, fontsize=17, fontweight="bold")
ax_schools.text(1.0, 1.02, "单位：万所", transform=ax_schools.transAxes,
                color=MUTED, fontsize=10, ha="right", va="bottom")
school_x = [0, 1]
school_values = [44.07, 0.3167]
school_labels = ["44.07 万所", "3167 所"]
for x, val, color, label in zip(school_x, school_values, [BLUE, CYAN], school_labels):
    add_rounded_bar(ax_schools, x, 0.48, val, color, label, 0.7 if val > 1 else 0.7)
ax_schools.set_xlim(-0.55, 1.55)
ax_schools.set_ylim(0, 51)
ax_schools.set_xticks(school_x, ["各级各类学校", "高等学校"])
ax_schools.set_yticks([0, 10, 20, 30, 40, 50])
ax_schools.set_ylabel("学校数量（万所）", color=MUTED, fontsize=10)

# Right card: student populations in 10,000-person units.
add_card(ax_students)
ax_students.set_title("在校生规模", loc="left", pad=20, color=INK, fontsize=17, fontweight="bold")
ax_students.text(1.0, 1.02, "单位：万人", transform=ax_students.transAxes,
                 color=MUTED, fontsize=10, ha="right", va="bottom")
student_x = [0, 1, 2]
student_values = [28040.43, 4872.57, 3953.96]
student_colors = [BLUE, VIOLET, CYAN]
student_labels = ["2.804 亿人", "4872.57 万人", "3953.96 万人"]
student_names = ["各级各类学历教育\n在校生", "各种形式高等教育\n在学总规模", "普通、职业本专科\n在校生"]
for x, val, color, label in zip(student_x, student_values, student_colors, student_labels):
    add_rounded_bar(ax_students, x, 0.58, val, color, label, 520)
ax_students.set_xlim(-0.6, 2.6)
ax_students.set_ylim(0, 33000)
ax_students.set_xticks(student_x, student_names)
ax_students.set_yticks([0, 5000, 10000, 15000, 20000, 25000, 30000])
ax_students.set_ylabel("在校生 / 在学规模（万人）", color=MUTED, fontsize=10)
ax_students.text(0.98, 0.90,
                 "本组口径存在包含关系，\n不可相加作为独立用户数",
                 transform=ax_students.transAxes, color="#6B4F00", fontsize=10,
                 ha="right", va="top", linespacing=1.55,
                 bbox=dict(boxstyle="round,pad=0.55", facecolor="#FFF2C6", edgecolor="none"))

# Subtle section captions
fig.text(0.06, 0.145,
         "高校为潜在机构用户的初始观察范围；高校总数不等于师范院校数或已验证客户名单。",
         color=MUTED, fontsize=10, ha="left")
fig.text(0.06, 0.105,
         "来源：教育部《2025年全国教育事业发展统计公报》（2026年发布）。全国教育统计不包括港澳台；具体指标口径以原公报为准。",
         color=MUTED, fontsize=9, ha="left")
fig.text(0.96, 0.055, "LINK · 教师教育 AI 训练平台", color=BLUE,
         fontsize=10, fontweight="bold", ha="right")

png_path = OUT / "中国教育规模与高校用户基础_2025.png"
svg_path = OUT / "中国教育规模与高校用户基础_2025.svg"
fig.savefig(png_path, dpi=220, facecolor=BG, bbox_inches="tight")
fig.savefig(svg_path, facecolor=BG, bbox_inches="tight")
print(png_path)
print(svg_path)
plt.close(fig)
