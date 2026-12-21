"""Draw the full Knowledge Graph (story + real world + Wikidata) as one picture.
    python final/scripts/draw_full_graph.py   -> final/report/full_graph.png
Colours: class of the node. Red dashed = inferred (rules R1-R3), green dotted = from Wikidata.
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

FINAL = Path(__file__).resolve().parents[1]
COLOURS = {"Inhabitant": "#E9A23B", "Animal": "#6C9BD2", "Flower": "#E78AC3", "Character": "#4A7BD0",
           "Asteroid": "#3E9E5A", "Planet": "#5DB36F", "EarthPlace": "#A8D5A2", "Drawing": "#B8A58C",
           "Artifact": "#9C8D7A", "NaturalFeature": "#C6B89E", "RealPerson": "#9B6FD1", "RealPlace": "#C9B3E8",
           "Work": "#5E5E8A", "Organization": "#7F7F9F"}

with GraphDatabase.driver(os.environ["NEO4J_URI"], auth=(os.environ.get("NEO4J_USER", "neo4j"),
                                                          os.environ["NEO4J_PASSWORD"])) as d:
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    nodes, _, _ = d.execute_query("MATCH (n) WHERE NOT n:Resource OPTIONAL MATCH (n)-[:INSTANCE_OF]->(c) "
                                  "RETURN n.name AS name, c.label AS cls", database_=db)
    rels, _, _ = d.execute_query("MATCH (a)-[r]->(b) WHERE NOT a:Resource AND NOT b:Resource AND type(r) <> 'INSTANCE_OF' "
                                 "RETURN a.name AS a, b.name AS b, coalesce(r.inferred, false) AS inf, r.source AS src",
                                 database_=db)
G = nx.Graph()
for n in nodes:
    G.add_node(n["name"], cls=n["cls"])
for r in rels:
    G.add_edge(r["a"], r["b"])
pos = nx.kamada_kawai_layout(G)
fig = plt.figure(figsize=(20, 11.25), dpi=170)
ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
for r in rels:
    (x1, y1), (x2, y2) = pos[r["a"]], pos[r["b"]]
    style = dict(color="#D7263D", lw=2.2, ls=(0, (4, 3))) if r["inf"] else \
        dict(color="#2E9E55", lw=1.8, ls=(0, (1, 2))) if r["src"] == "wikidata" else dict(color="#B8BCC6", lw=1.0)
    ax.plot([x1, x2], [y1, y2], zorder=1, **style)
for n in nodes:
    x, y = pos[n["name"]]
    ax.scatter([x], [y], s=520, color=COLOURS.get(n["cls"], "#999"), zorder=2, edgecolors="white", linewidths=1.5)
    ax.text(x, y - 0.035, n["name"].replace("The ", "").replace("Planet of the ", "Planet: "), fontsize=8.2,
            ha="center", va="top", zorder=3, color="#1F2A44")
handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=11, label=k) for k, c in COLOURS.items()]
handles += [plt.Line2D([], [], color="#D7263D", lw=2.2, ls=(0, (4, 3)), label="inferred (R1-R3)"),
            plt.Line2D([], [], color="#2E9E55", lw=1.8, ls=(0, (1, 2)), label="from Wikidata")]
ax.legend(handles=handles, loc="lower left", fontsize=10, frameon=False, ncol=2)
out = FINAL / "report" / "full_graph.png"
fig.savefig(out); print(out, len(nodes), "nodes", len(rels), "relationships")
