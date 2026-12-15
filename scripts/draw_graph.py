"""Draw the story graph before (LPG) and after (KG with inferred MET edges), 16:9, slide-ready.

Reads cypher/export_full_graph.cypher (no database needed) and uses a hand-made layout:
the prince in the middle, the six small planets and their inhabitants on the right,
Earth and its characters on the left, real people at the edges.

    python scripts/draw_graph.py   ->   figures/lpg_before.png, figures/kg_after.png
"""
import re
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COLORS = {"Inhabitant": "#E9A23B", "Character": "#4C8BF5", "Planet": "#5DB85D",
          "Place": "#A8D5A2", "RealPerson": "#B07CE0"}
INFERRED = "#D7263D"

# hand-made layout on a 16 x 9 canvas
POS = {
    "The Little Prince": (8.0, 4.4),
    # six small planets on an inner arc, their inhabitants on an outer arc (filled in below)
    # home asteroid and the Rose
    "Asteroid B-612": (6.7, 7.9), "The Rose": (9.0, 7.9), "The Turkish Astronomer": (4.6, 7.9),
    # Earth and what happens there
    "Earth": (3.3, 4.6), "The Fox": (1.1, 6.6), "The Desert Flower": (2.9, 6.9),
    "The Snake": (5.1, 6.2), "The Railway Switchman": (0.9, 4.6), "The Merchant": (1.2, 2.6),
    "Rose Garden": (5.4, 5.0), "Sahara Desert": (4.0, 2.2), "The Well": (2.1, 0.8),
    "The Narrator": (5.9, 1.4),
    # real people behind the book
    "Silvia Hamilton Reinhardt": (0.9, 8.4), "Antoine de Saint-Exupery": (9.0, 0.32),
    "Consuelo de Saint-Exupery": (10.1, 8.5),
}

import math  # noqa: E402

_PLANETS = ["King", "Conceited Man", "Tippler", "Businessman", "Lamplighter", "Geographer"]
for _k, _who in enumerate(_PLANETS):
    # inhabitants on rays 37.5°, 22.5° ... -37.5° from the prince; each planet sits 7.5° above its inhabitant,
    # so the straight MET arrow from the prince to an inhabitant passes between two planets
    _ai = math.radians(37.5 - _k * 15)
    _ap = math.radians(37.5 - _k * 15 + 7.5)
    POS[f"Planet of the {_who}"] = (8.0 + 4.0 * math.cos(_ap), 4.3 + 4.0 * math.sin(_ap))
    POS[f"The {_who}"] = (8.0 + 6.3 * math.cos(_ai), 4.3 + 6.3 * math.sin(_ai))

POS = {k: (x, 0.15 + y * 0.93) if not k.startswith(("Planet of", "The King", "The Conceited", "The Tippler",
         "The Businessman", "The Lamplighter", "The Geographer")) else (x, y) for k, (x, y) in POS.items()}

SHORT_OLD = {"Planet of the ": "Planet of\nthe ", "Antoine de Saint-Exupery": "Saint-Exupéry",
         "Consuelo de Saint-Exupery": "Consuelo", "Silvia Hamilton Reinhardt": "Silvia H.\nReinhardt",
         "The Railway Switchman": "Railway\nSwitchman", "The Turkish Astronomer": "Turkish\nAstronomer",
         "The Desert Flower": "Desert\nFlower", "The Little Prince": "The Little\nPrince",
         "The Conceited Man": "Conceited\nMan", "Asteroid B-612": "Asteroid\nB-612",
         "The Businessman": "Business-\nman", "The Lamplighter": "Lamp-\nlighter", "The Geographer": "Geo-\ngrapher"}


SHORT = {"Planet of the King": "King's\nplanet", "Planet of the Conceited Man": "Conceited\nMan's\nplanet",
         "Planet of the Tippler": "Tippler's\nplanet", "Planet of the Businessman": "Business-\nman's\nplanet",
         "Planet of the Lamplighter": "Lamp-\nlighter's\nplanet", "Planet of the Geographer": "Geo-\ngrapher's\nplanet",
         "Antoine de Saint-Exupery": "Saint-\nExupéry", "Consuelo de Saint-Exupery": "Consuelo",
         "Silvia Hamilton Reinhardt": "Silvia H.\nReinhardt", "The Railway Switchman": "Railway\nSwitch-\nman",
         "The Turkish Astronomer": "Turkish\nAstro-\nnomer", "The Desert Flower": "Desert\nFlower",
         "The Little Prince": "The Little\nPrince", "The Conceited Man": "Conceited\nMan",
         "Asteroid B-612": "Asteroid\nB-612", "The Businessman": "Business-\nman", "The Lamplighter": "Lamp-\nlighter",
         "The Geographer": "Geo-\ngrapher", "Sahara Desert": "Sahara\nDesert", "Rose Garden": "Rose\nGarden"}


def short(name):
    return SHORT.get(name, name.replace("The ", ""))


def load():
    text = (ROOT / "cypher/export_full_graph.cypher").read_text()
    nodes, var = {}, {}
    for v, labels, props in re.findall(r"^CREATE \((n\d+):([\w:]+) (\{.*\})\)$", text, flags=re.M):
        if "Resource" in labels:
            continue
        name = re.search(r'name: "([^"]+)"', props).group(1)
        var[v] = name
        nodes[name] = labels.split(":")
    rels = []
    for a, t, props, b in re.findall(r"^CREATE \((n\d+)\)-\[:(\w+)( \{.*?\})?\]->\((n\d+)\)$", text, flags=re.M):
        if a in var and b in var and t != "INSTANCE_OF":
            rels.append((var[a], t, var[b], "inferred: true" in (props or "")))
    return nodes, rels


def color(labels):
    for k in ["Inhabitant", "Planet", "RealPerson", "Character", "Place"]:
        if k in labels:
            return COLORS[k]
    return "#cccccc"


def draw(nodes, rels, with_inferred, title, out):
    fig, ax = plt.subplots(figsize=(16, 9), dpi=200)
    ax.set_xlim(-0.4, 16.2)
    ax.set_ylim(-0.3, 8.66)
    ax.set_aspect("equal")
    ax.axis("off")
    R = 0.47  # node radius in data units (for arrow shrink)
    # group parallel edges so their labels are merged ("LOVES · TAMED")
    pairs = defaultdict(list)
    for a, t, b, inf in rels:
        if inf and not with_inferred:
            continue
        pairs[(a, b)].append((t, inf))
    for (a, b), items in pairs.items():
        (x1, y1), (x2, y2) = POS[a], POS[b]
        inf = any(i for _, i in items)
        rad = 0.18 if (b, a) in pairs else 0.0  # two opposite arrows between the same nodes: bow them apart
        arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16,
                              shrinkA=30, shrinkB=30, linewidth=2.6 if inf else 1.3,
                              linestyle=(0, (5, 3)) if inf else "-", connectionstyle=f"arc3,rad={rad}",
                              color=INFERRED if inf else "#8A8F99", zorder=1)
        ax.add_patch(arr)
        label = " · ".join(t for t, i in items)
        if inf or rad:
            # point on the quadratic curve used by arc3 (control point offset perpendicular to the chord)
            cx, cy = (x1 + x2) / 2 + rad * (y2 - y1), (y1 + y2) / 2 - rad * (x2 - x1)
            t = 0.42
            mx = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * cx + t ** 2 * x2
            my = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * cy + t ** 2 * y2
        else:
            f = 0.16 if "MARRIED_TO" in label else 0.5  # long edge: keep its label away from the busy centre
            mx, my = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
            length = math.hypot(x2 - x1, y2 - y1)
            if length < 1.8:  # short edge: move the label beside the arrow so the arrow stays visible
                nx, ny = -(y2 - y1) / length, (x2 - x1) / length
                if ny > 0:  # put the label below the arrow
                    nx, ny = -nx, -ny
                mx, my = mx + nx * 0.26, my + ny * 0.26
        ax.text(mx, my, label, fontsize=8.5, ha="center", va="center", zorder=3,
                color=INFERRED if inf else "#333333", fontweight="bold" if inf else "normal",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for name, labels in nodes.items():
        x, y = POS[name]
        big = name == "The Little Prince"
        ax.add_patch(plt.Circle((x, y), R * (1.35 if big else 1), color=color(labels), zorder=2, ec="white", lw=2))
        ax.text(x, y, short(name), fontsize=11 if big else 8.6, ha="center", va="center", zorder=4,
                fontweight="bold", color="white" if color(labels) not in (COLORS["Place"],) else "#1F2A44")
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=13, label=k) for k, c in COLORS.items()]
    if with_inferred:
        handles.append(plt.Line2D([], [], color=INFERRED, ls="--", lw=2.6, label="MET inferred by rule R1"))
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, -0.01), fontsize=11, frameon=False, ncol=1)
    ax.set_title(title, fontsize=18, fontweight="bold", color="#1F2A44", pad=6)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01)
    fig.savefig(out, dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    nodes, rels = load()
    missing = set(nodes) - set(POS)
    assert not missing, missing
    fig = ROOT / "figures"
    n_exp = sum(1 for r in rels if not r[3])
    draw(nodes, rels, False, f"Before: Labeled Property Graph — {len(nodes)} nodes, {n_exp} relationships",
         fig / "lpg_before.png")
    draw(nodes, rels, True, f"After: Knowledge Graph — rule R1 adds {len(rels) - n_exp} MET relationships (red)",
         fig / "kg_after.png")
    print("figures written", len(nodes), "nodes", len(rels), "relationships")
