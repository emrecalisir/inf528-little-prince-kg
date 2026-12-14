"""Draw the story graph before (LPG) and after (KG with inferred MET edges).

    python scripts/draw_graph.py   ->   figures/lpg_before.png, figures/kg_after.png
"""
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COLORS = {"Inhabitant": "#E9A23B", "Character": "#4C8BF5", "Planet": "#7BC67B",
          "Place": "#A8D5A2", "RealPerson": "#C792EA"}


def short(name: str) -> str:
    return (name.replace("Planet of the ", "Planet:\n").replace("The ", "")
            .replace("Antoine de Saint-Exupery", "Saint-Exupery")
            .replace("Consuelo de Saint-Exupery", "Consuelo")
            .replace("Silvia Hamilton Reinhardt", "S. Reinhardt"))


def load():
    d = GraphDatabase.driver(os.environ["NEO4J_URI"],
                             auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    nodes, _, _ = d.execute_query("MATCH (n) WHERE NOT n:Resource RETURN n.name AS name, labels(n) AS labels")
    rels, _, _ = d.execute_query(
        "MATCH (a)-[r]->(b) WHERE NOT a:Resource AND NOT b:Resource AND type(r) <> 'INSTANCE_OF' "
        "RETURN a.name AS a, type(r) AS t, b.name AS b, coalesce(r.inferred, false) AS inferred")
    d.close()
    return nodes, rels


def color(labels):
    for k in ["Inhabitant", "Planet", "RealPerson", "Character", "Place"]:
        if k in labels:
            return COLORS[k]
    return "#cccccc"


def draw(nodes, rels, with_inferred: bool, title: str, out: Path, pos):
    g = nx.MultiDiGraph()
    for n in nodes:
        g.add_node(n["name"], c=color(n["labels"]))
    shown = [r for r in rels if with_inferred or not r["inferred"]]
    for r in shown:
        g.add_edge(r["a"], r["b"], t=r["t"], inferred=r["inferred"])
    plt.figure(figsize=(16, 11))
    nx.draw_networkx_nodes(g, pos, node_color=[g.nodes[n]["c"] for n in g], node_size=1500, alpha=0.95)
    nx.draw_networkx_labels(g, pos, labels={n: short(n) for n in g}, font_size=7.5)
    explicit = [(a, b) for a, b, d in g.edges(data=True) if not d["inferred"]]
    inferred = [(a, b) for a, b, d in g.edges(data=True) if d["inferred"]]
    nx.draw_networkx_edges(g, pos, edgelist=explicit, edge_color="#777777", arrows=True, arrowsize=12,
                           node_size=1500, width=1.1)
    if inferred:
        nx.draw_networkx_edges(g, pos, edgelist=inferred, edge_color="#D7263D", style="dashed", width=2.2,
                               arrows=True, arrowsize=14, node_size=1500)
    elabels = {}
    for a, b, d in g.edges(data=True):
        elabels[(a, b)] = d["t"] + (" (inferred)" if d["inferred"] else "")
    nx.draw_networkx_edge_labels(g, pos, edge_labels=elabels, font_size=6.5,
                                 font_color="#333333", label_pos=0.5, rotate=False)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=11, label=k) for k, c in COLORS.items()]
    if with_inferred:
        handles.append(plt.Line2D([], [], color="#D7263D", ls="--", lw=2.2, label="MET inferred by rule R1"))
    plt.legend(handles=handles, loc="lower left", fontsize=10, frameon=False)
    plt.title(title, fontsize=15)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()


if __name__ == "__main__":
    nodes, rels = load()
    fig = ROOT / "figures"
    fig.mkdir(exist_ok=True)
    n_exp = sum(1 for r in rels if not r["inferred"])
    full = nx.Graph()
    full.add_nodes_from(n["name"] for n in nodes)
    full.add_edges_from((r["a"], r["b"]) for r in rels)
    pos = nx.spring_layout(full, seed=7, k=0.9, iterations=300)  # same positions in both figures
    draw(nodes, rels, False, f"Labeled Property Graph: {len(nodes)} nodes, {n_exp} relationships",
         fig / "lpg_before.png", pos)
    draw(nodes, rels, True, f"Knowledge Graph after rule R1: +{len(rels) - n_exp} inferred MET relationships",
         fig / "kg_after.png", pos)
    print("figures written")
