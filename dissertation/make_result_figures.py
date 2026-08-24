"""Regenerate the dissertation figures that now have real data behind them.

Rendered at the exact pixel size of the image each replaces, so the embedded
display extents in the .docx stay correct.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

RESULTS = json.loads(Path("/home/user/Cassava/model/results/run_2026-08-17.json").read_text())
OUT = Path("/tmp/claude-0/-home-user-Cassava/f686a5e4-e619-50ab-9fcc-7c6c480256d7/scratchpad/newfigs")
DPI = 100
NAVY = "#14375e"; GREY = "#7b8794"; BG = "#f7f8fa"

LABEL = {
    "CBB": "Cassava Bacterial\nBlight (CBB)",
    "CBSD": "Cassava Brown Streak\nDisease (CBSD)",
    "CGM": "Cassava Green\nMottle (CGM)",
    "CMD": "Cassava Mosaic\nDisease (CMD)",
    "Healthy": "Healthy",
}


def banner(fig, title, band=0.075):
    ax = fig.add_axes([0, 1 - band, 1, band]); ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, facecolor=NAVY))
    ax.text(0.5, 0.5, title, ha="center", va="center",
            fontsize=12.5, fontweight="bold", color="white")


# ------------------------------------------------- Figure 3.4 distribution
counts = RESULTS["dataset"]["counts"]
total = sum(counts.values())
order = sorted(counts, key=counts.get, reverse=True)

fig = plt.figure(figsize=(980 / DPI, 580 / DPI), dpi=DPI)
fig.patch.set_facecolor(BG)
banner(fig, "Figure 3.4: Class Distribution of the Cassava Leaf Disease Classification Dataset")
ax = fig.add_axes([0.11, 0.235, 0.85, 0.635])

colours = ["#a5352a", "#2f7d4f", "#2f6ea8", "#5b4bb5", "#b5701f"]
bars = ax.bar([o for o in order], [counts[o] for o in order], color=colours, width=0.62)
for bar, code in zip(bars, order):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2, height + total * 0.012,
            f"{counts[code]:,}\n({counts[code] / total:.1%})",
            ha="center", va="bottom", fontsize=8.5, fontweight="bold",
            color=bar.get_facecolor())

ax.set_xticks(range(len(order)))
# Two-line labels keep the long disease names from colliding.
ax.set_xticklabels([LABEL[o] for o in order], fontsize=7.4)
ax.set_ylabel("Number of Images", fontsize=9)
ax.set_ylim(0, max(counts.values()) * 1.22)
ax.grid(axis="y", alpha=0.3)
ax.set_facecolor("#ffffff")
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
ax.tick_params(labelsize=8)

fig.text(0.5, 0.035,
         f"Source: Kaggle Cassava Leaf Disease Classification Dataset "
         f"(Mwebaze et al., 2019). {total:,} images. Licensed CC BY 4.0.",
         ha="center", fontsize=7, color=GREY)
fig.savefig(OUT / "diag_fig35.png", dpi=DPI, facecolor=BG)
plt.close(fig)
print("wrote diag_fig35.png (Figure 3.4)")


# ------------------------------------------------ Figure 4.2 confusion
cm = RESULTS["confusion_matrix"]
codes = cm["order"]
matrix = np.array(cm["matrix"], dtype=float)
normalised = matrix / matrix.sum(axis=1, keepdims=True)

fig = plt.figure(figsize=(950 / DPI, 820 / DPI), dpi=DPI)
fig.patch.set_facecolor(BG)
banner(fig, "Figure 4.2: Confusion Matrix on the Test Set", band=0.062)
ax = fig.add_axes([0.26, 0.255, 0.60, 0.625])

image = ax.imshow(normalised, cmap="Blues", vmin=0, vmax=1)
ax.set_xticks(range(len(codes)))
ax.set_xticklabels([LABEL[c] for c in codes], fontsize=7.2, rotation=35, ha="right")
ax.set_yticks(range(len(codes)))
ax.set_yticklabels([LABEL[c] for c in codes], fontsize=7.2)
ax.set_xlabel("Predicted label", fontsize=9)
ax.set_ylabel("True label", fontsize=9)

for row in range(len(codes)):
    for col in range(len(codes)):
        ax.text(col, row, f"{int(matrix[row, col])}\n{normalised[row, col]:.0%}",
                ha="center", va="center", fontsize=7.6,
                color="white" if normalised[row, col] > 0.5 else "#25313d")

bar = fig.add_axes([0.885, 0.255, 0.022, 0.625])
fig.colorbar(image, cax=bar).set_label("Proportion of true class", fontsize=8)
bar.tick_params(labelsize=7)

fig.text(0.5, 0.048,
         f"Keras model, {int(matrix.sum()):,} held-out test images. "
         f"Overall accuracy {np.trace(matrix) / matrix.sum():.2%}. "
         "Diagonal cells are correct classifications.",
         ha="center", fontsize=7.4, color=GREY)
fig.text(0.5, 0.016, "Source: Author's experiment (2026).",
         ha="center", fontsize=7, color=GREY)
fig.savefig(OUT / "diag_fig42.png", dpi=DPI, facecolor=BG)
plt.close(fig)
print("wrote diag_fig42.png (Figure 4.2)")
