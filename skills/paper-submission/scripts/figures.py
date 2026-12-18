"""Export a method diagram and paired presentations of one success-rate table."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--csv", type=Path, default=Path(__file__).resolve().parents[1]/"assets/act.csv")
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"svg.fonttype":"none", "pdf.fonttype":42, "font.size":9,
                     "svg.hashsalt":"paper", "text.parse_math":False})
ink, blue, orange = "#183048", "#12689A", "#AD4300"

def export(fig, name):
    for ext in ("svg", "pdf", "png"):
        fig.savefig(args.out / f"{name}.{ext}", dpi=300, metadata={"Date": None} if ext=="svg" else None)
    plt.close(fig)

with args.csv.open(encoding="utf-8-sig", newline="") as f:
    rows = [(r["task"].strip(), float(r["success_percent"])) for r in csv.DictReader(f)]
if not rows or len(dict(rows)) != len(rows) or any(not k or not 0 <= v <= 100 for k,v in rows):
    raise ValueError("Provide unique nonempty tasks and rates from 0 to 100")
for revised in (False, True):
    fig, ax = plt.subplots(figsize=(6.8, 1.05 + .36*len(rows)), layout="constrained")
    if revised:
        rows.sort(key=lambda item: item[1], reverse=True)
    names, values = zip(*rows)
    bars = ax.barh(names, values, height=.56, color=blue if revised else "#919BA7")
    ax.invert_yaxis()
    ax.set_xlim(0, 112 if revised else 100)
    ax.set_xticks(range(0,101,20))
    ax.set_xlabel("Final task success (%)")
    ax.set_title("Final success by task", loc="left", weight="bold", color=ink)
    if revised:
        ax.bar_label(bars, labels=[f"{v:g}%" for v in values], padding=4, color=ink)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#DBE4EB")
    export(fig, "after" if revised else "before")

fig, ax = plt.subplots(figsize=(7,2.55))
fig.subplots_adjust(0,0,1,1)
ax.set(xlim=(0,700), ylim=(0,255))
ax.axis("off")
ax.text(20,226,"Reliability-weighted fusion",color=ink,weight="bold",fontsize=12)
ax.text(680,226,"Concept diagram",ha="right",color=ink)
def box(x,y,w,label,key=False):
    ax.add_patch(FancyBboxPatch((x,y),w,40,boxstyle="round,pad=0,rounding_size=6",
                 fc="#FFF0DC" if key else "#ECF5FA",ec=orange if key else blue))
    ax.text(x+w/2,y+20,label,ha="center",va="center",color=ink)
def edge(x,y,u,v):
    ax.annotate("",(u,v),(x,y),arrowprops=dict(arrowstyle="-|>",color=ink,lw=1.2))
box(20,152,145,"Visual features")
box(20,72,145,"Tactile features h")
box(220,10,115,"Gate g(h)",True)
box(365,72,82,"g × h",True)
box(485,112,82,"Fuse")
box(600,112,82,"Action")
edge(165,172,485,146)
edge(165,92,365,92)
edge(165,82,220,34)
edge(335,30,406,72)
edge(447,92,485,122)
edge(567,132,600,132)
export(fig,"method")
