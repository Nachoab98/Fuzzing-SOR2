#!/usr/bin/env python3
"""Render the B0/M1 architecture figure used by the final report."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "experiment" / "comparison" / "architecture_b0_m1.png"


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(15, 6.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    palette = {
        "seed": "#e8eef5", "b0": "#e6f2f8", "m1": "#fff1df",
        "target": "#e7f3e7", "log": "#f1edf8", "edge": "#31566b",
    }

    def box(x, y, w, h, label, color, fontsize=9.0, weight="normal"):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.012",
            linewidth=1.4, edgecolor=palette["edge"], facecolor=color,
        )
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
                fontsize=fontsize, fontweight=weight, wrap=True, color="#172a35")

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13,
            linewidth=1.35, color=palette["edge"], shrinkA=1, shrinkB=2,
        ))

    box(0.015, 0.42, 0.12, 0.16, "Corpus de\nsemillas de\nprueba", palette["seed"], 9, "bold")

    ax.text(0.17, 0.91, "B0 · ejecución directa", ha="left", va="center",
            fontsize=11, fontweight="bold", color="#245d75")
    b0_y, b0_h = 0.68, 0.17
    box(0.19, b0_y, 0.17, b0_h, "Radamsa\nuna mutación", palette["b0"])
    box(0.49, b0_y, 0.19, b0_h, "Ejecutar objetivo\ninsert_asan + ASan", palette["target"], 8.7)
    box(0.80, b0_y, 0.18, b0_h, "Clasificar y\nregistrar resultado", palette["log"], 8.7)
    arrow(0.135, 0.51, 0.19, b0_y + b0_h / 2)
    arrow(0.36, b0_y + b0_h / 2, 0.49, b0_y + b0_h / 2)
    arrow(0.68, b0_y + b0_h / 2, 0.80, b0_y + b0_h / 2)

    ax.text(0.17, 0.51, "M1 · priorización supervisada", ha="left", va="center",
            fontsize=11, fontweight="bold", color="#9b5b00")
    m1_y, m1_h = 0.22, 0.17
    m1_boxes = [
        (0.17, 0.125, "Radamsa\nlotes ≤200*"),
        (0.315, 0.125, "Extraer\n13 características"),
        (0.46, 0.125, "Random Forest\nscore ASan"),
        (0.605, 0.14, "Ordenar y elegir\ntop 50 %"),
        (0.765, 0.115, "Objetivo\ninsert_asan"),
        (0.90, 0.09, "ASan +\nregistro"),
    ]
    for x, w, label in m1_boxes:
        color = palette["target"] if "Objetivo" in label else palette["log"] if "registro" in label else palette["m1"]
        box(x, m1_y, w, m1_h, label, color, 8.1)
    arrow(0.135, 0.47, 0.17, m1_y + m1_h / 2)
    for left, right in zip(m1_boxes, m1_boxes[1:]):
        arrow(left[0] + left[1], m1_y + m1_h / 2, right[0], m1_y + m1_h / 2)

    ax.text(0.17, 0.095,
            "*Temporal: lotes de hasta 200. Por ejecuciones: 2.000 candidatos y 1.000 seleccionados.",
            ha="left", va="center", fontsize=8.2, color="#394e59")
    ax.text(0.17, 0.035,
            "El reloj de 30 s empieza al inicio de cada estrategia; generación, selección, ejecución y registro cuentan en el límite.",
            ha="left", va="center", fontsize=8.2, color="#394e59")
    fig.savefig(OUTPUT, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(OUTPUT)


if __name__ == "__main__":
    main()
