"""Regenerate the dissertation figures that changed with the move to EfficientNetB3.

Each figure is rendered at the exact pixel size of the image it replaces inside
the .docx, so the embedded display extents stay correct and nothing distorts.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon
from pathlib import Path

OUT = Path("/tmp/claude-0/-home-user-Cassava/f686a5e4-e619-50ab-9fcc-7c6c480256d7/scratchpad/newfigs")
OUT.mkdir(exist_ok=True)
DPI = 100

NAVY = "#14375e"; GREEN = "#1a6b4f"; BLUE = "#1f5f9e"; ORANGE = "#b5701f"
PURPLE = "#5b4bb5"; GREY = "#7b8794"; RED = "#b3261e"
L_BLUE = "#d6e6f7"; L_GREEN = "#d3ede0"; L_PURPLE = "#e4e0f7"
L_ORANGE = "#fbe8d2"; L_GREY = "#f0f2f5"; BG = "#f7f8fa"


def canvas(px_w, px_h, title, band=0.058):
    fig = plt.figure(figsize=(px_w / DPI, px_h / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor(BG)
    ax.add_patch(plt.Rectangle((0, 1 - band), 1, band, facecolor=NAVY))
    ax.text(0.5, 1 - band / 2, title, ha="center", va="center",
            fontsize=13, fontweight="bold", color="white")
    return fig, ax


def box(ax, x, y, w, h, title, sub=None, note=None, face=L_BLUE, edge=BLUE, ts=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                 boxstyle="round,pad=0.008,rounding_size=0.018",
                 facecolor=face, edgecolor=edge, linewidth=1.5))
    cy = y + h / 2
    n = len([t for t in (sub, note) if t])
    off = 0.011 * n
    ax.text(x + w / 2, cy + off, title, ha="center", va="center",
            fontsize=ts, fontweight="bold", color=edge)
    if sub:
        ax.text(x + w / 2, cy + off - 0.034, sub, ha="center", va="center",
                fontsize=8.4, color="#2b3742")
    if note:
        ax.text(x + w / 2, cy + off - 0.060, note, ha="center", va="center",
                fontsize=7.4, color=GREY, style="italic")


def arrow(ax, x, y0, y1, color=NAVY):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle="-|>",
                 mutation_scale=13, linewidth=1.4, color=color))


def source(ax, text):
    ax.text(0.5, 0.016, text, ha="center", va="center", fontsize=7.2, color=GREY)


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI, facecolor=BG)
    plt.close(fig)
    print("wrote", name)


# ============================================================ Figure 3.1
fig, ax = canvas(1200, 940,
    "Figure 3.1: System Architecture of the Proposed Cassava Disease Detection System")
rows = [
    (0.845, 0.072, "Mobile Image Capture",
     "Farmer photographs a cassava leaf using the React Native application", None, L_GREEN, GREEN),
    (0.720, 0.086, "Data Preprocessing",
     "Resize to 300 × 300 px   →   Normalise pixels to [0, 1]   →   Augment (training set only)",
     "Class weighting applied to address the CMD class imbalance during training", L_PURPLE, PURPLE),
    (0.565, 0.098, "Modified EfficientNetB3",
     "ImageNet-pretrained backbone with the stock 1000-class top removed",
     "≈ 12M parameters  ·  compound-scaled MBConv blocks  →  10 × 10 × 1536 feature map",
     L_ORANGE, ORANGE),
    (0.445, 0.070, "Global Average Pooling",
     "Spatial feature map collapsed to a 1536-dimensional vector", None, L_BLUE, BLUE),
    (0.315, 0.078, "Replaced Classification Head",
     "Dense (512 units, ReLU)   →   Dropout (rate = 0.5)",
     "Regularisation to prevent overfitting on the minority disease classes", L_PURPLE, PURPLE),
    (0.170, 0.082, "Disease Classification Output — Softmax (5 Classes)",
     "CMD   ·   CBSD   ·   CBB   ·   CGM   ·   Healthy",
     "Result returned to the farmer through the React Native interface", L_GREEN, GREEN),
]
for y, h, t, s, n, f, e in rows:
    box(ax, 0.10, y, 0.80, h, t, s, n, f, e, ts=11)
for i in range(len(rows) - 1):
    arrow(ax, 0.5, rows[i][0], rows[i + 1][0] + rows[i + 1][1] + 0.002)
ax.add_patch(plt.Rectangle((0.075, 0.435), 0.85, 0.238, fill=False,
             edgecolor=GREY, linewidth=1.0, linestyle=(0, (5, 4))))
ax.text(0.5, 0.683, "Modified EfficientNetB3 Deep Learning Model",
        ha="center", fontsize=9.5, fontweight="bold", color=GREY)
source(ax, "Source: Author's design (2026). Backbone architecture after Tan & Le (2019).")
save(fig, "diag_fig31.png")

# ============================================================ Figure 3.2
fig, ax = canvas(1200, 900,
    "Figure 3.2: Layer-by-Layer Architecture of the Modified EfficientNetB3 Model")
layers = [
    ("Input Layer", "300 × 300 × 3 RGB cassava leaf image, pixels in [0, 1]", "#ffffff", GREY),
    ("Rescaling Layer", "[0, 1] → [0, 255] to match the ImageNet pre-training scale", L_BLUE, BLUE),
    ("EfficientNetB3 Stem", "Conv 3×3, stride 2  +  Batch Normalisation  +  Swish", L_ORANGE, ORANGE),
    ("7 × MBConv Blocks (compound-scaled)",
     "Mobile inverted bottleneck conv with squeeze-and-excitation  ·  26 blocks total", L_ORANGE, ORANGE),
    ("Head Conv + Output Feature Map", "1×1 Conv → 10 × 10 × 1536", L_ORANGE, ORANGE),
    ("GlobalAveragePooling2D", "Spatial dimensions collapsed → 1536-dimensional vector", L_BLUE, BLUE),
    ("Dense Layer (512 units, ReLU)", "Bottleneck layer of the replaced classification head", L_PURPLE, PURPLE),
    ("Dropout (rate = 0.5)", "Regularisation against overfitting", L_PURPLE, PURPLE),
    ("Output Layer — Softmax (5 classes)", "CMD  ·  CBSD  ·  CBB  ·  CGM  ·  Healthy", L_GREEN, GREEN),
]
top, h, gap = 0.855, 0.068, 0.0245
for i, (t, s, f, e) in enumerate(layers):
    y = top - i * (h + gap)
    box(ax, 0.115, y, 0.70, h, t, s, None, f, e, ts=10)
    if i < len(layers) - 1:
        arrow(ax, 0.465, y, y - gap + 0.002)
ax.add_patch(FancyBboxPatch((0.828, 0.575), 0.145, 0.245,
             boxstyle="round,pad=0.006,rounding_size=0.015",
             facecolor="#fdf3e7", edgecolor=ORANGE, linewidth=1.1))
ax.text(0.9, 0.697, "Pre-trained\nbackbone\n\nFrozen in Phase 1\nUpper 30 %\nunfrozen in Phase 2",
        ha="center", va="center", fontsize=7.6, color=ORANGE)
ax.add_patch(FancyBboxPatch((0.828, 0.205), 0.145, 0.245,
             boxstyle="round,pad=0.006,rounding_size=0.015",
             facecolor="#f0eefb", edgecolor=PURPLE, linewidth=1.1))
ax.text(0.9, 0.327, "Replaced head\n\nRandomly\ninitialised\n\nTrained in\nboth phases",
        ha="center", va="center", fontsize=7.6, color=PURPLE)
source(ax, "Source: Author's design (2026). Backbone adapted from Tan & Le (2019) [EfficientNet].")
save(fig, "diag_fig32.png")

# ============================================================ Figure 3.3
fig, ax = canvas(1100, 960, "Figure 3.3: Workflow of Image Processing and Model Training")
steps = [
    (0.845, 0.080, "Step 1: Dataset Acquisition",
     "Kaggle Cassava Leaf Disease Classification Dataset (21,397 labelled images, 5 classes)",
     "Mwebaze et al. (2019); Makerere AI Lab / Kaggle (2020) — CC BY 4.0", L_GREEN, GREEN),
    (0.730, 0.080, "Step 2: Data Preprocessing",
     "Resize → 300 × 300 px   ·   Normalise to [0, 1]   ·   Augmentation on training set only",
     "Rotation ±40°, horizontal/vertical flip, zoom ±20%, brightness & shear", L_PURPLE, PURPLE),
    (0.615, 0.080, "Step 3: Dataset Splitting",
     "Training 70%   ·   Validation 15%   ·   Test 15%   (split before augmentation)",
     "Stratified split to preserve class proportions across all three subsets", L_GREY, GREY),
    (0.500, 0.080, "Step 4: Two-Phase Model Training",
     "Phase 1: Frozen backbone (LR = 1e-3)   →   Phase 2: Fine-tune upper 30% (LR = 1e-5)",
     "Adam optimiser · Categorical cross-entropy · Class weights · Early stopping (patience = 10)",
     L_BLUE, BLUE),
    (0.385, 0.080, "Step 5: Performance Evaluation",
     "Accuracy · Precision · Recall · F1-Score · AUC-ROC · Inference Latency",
     "Evaluated on the held-out test set (15%) · Confusion matrix for all 5 classes", L_ORANGE, ORANGE),
]
for y, h, t, s, n, f, e in steps:
    box(ax, 0.075, y, 0.85, h, t, s, n, f, e, ts=10.5)
for i in range(len(steps) - 1):
    arrow(ax, 0.5, steps[i][0], steps[i + 1][0] + steps[i + 1][1] + 0.002)
arrow(ax, 0.5, 0.385, 0.318)
ax.add_patch(Polygon([[0.5, 0.318], [0.615, 0.263], [0.5, 0.208], [0.385, 0.263]],
             closed=True, facecolor="#ffffff", edgecolor=NAVY, linewidth=1.4))
ax.text(0.5, 0.263, "Acceptable\nperformance?", ha="center", va="center",
        fontsize=8.4, fontweight="bold", color=NAVY)
ax.add_patch(FancyArrowPatch((0.385, 0.263), (0.045, 0.263), arrowstyle="-",
             linewidth=1.3, color=RED))
ax.add_patch(FancyArrowPatch((0.045, 0.263), (0.045, 0.655), arrowstyle="-",
             linewidth=1.3, color=RED))
ax.add_patch(FancyArrowPatch((0.045, 0.655), (0.073, 0.655), arrowstyle="-|>",
             mutation_scale=12, linewidth=1.3, color=RED))
ax.text(0.028, 0.455, "No\n(retune)", ha="center", va="center",
        fontsize=8, fontweight="bold", color=RED)
ax.text(0.523, 0.185, "Yes", fontsize=8.4, fontweight="bold", color=GREEN)
arrow(ax, 0.5, 0.208, 0.168, GREEN)
box(ax, 0.115, 0.082, 0.77, 0.086, "Step 6: Model Conversion & Mobile Deployment",
    "Export the trained model to TensorFlow Lite (TFLite) format",
    "Integrate the TFLite model into the React Native app (Android & iOS)", L_GREEN, GREEN, ts=10.5)
source(ax, "Source: Author's design (2026). Transfer learning approach adapted from Tan & Le (2019).")
save(fig, "diag_fig33.png")

# ============================================================ Figure 3.5
fig, ax = canvas(1150, 560, "Figure 3.5: Two-Phase Transfer Learning Training Strategy", band=0.085)
panels = [
    (0.035, "Phase 1: Feature Extraction", "Backbone weights FROZEN", BLUE, "#eaf2fb",
     [("Input Layer (300 × 300 × 3 RGB)", "#ffffff"),
      ("EfficientNetB3 — ALL LAYERS FROZEN", L_BLUE),
      ("Global Average Pooling → 1536-dim", L_BLUE),
      ("Dense (512) + Dropout (0.5)  ←  TRAINED", L_GREEN),
      ("Softmax (5 classes)  ←  TRAINED", L_GREEN)],
     "Initial LR = 1 × 10⁻³   ·   up to 25 epochs"),
    (0.525, "Phase 2: Fine-Tuning", "Upper backbone layers UNFROZEN", ORANGE, "#fdf2e6",
     [("Input Layer (300 × 300 × 3 RGB)", "#ffffff"),
      ("EfficientNetB3 lower 70% — FROZEN", L_BLUE),
      ("EfficientNetB3 upper 30% — UNFROZEN", L_ORANGE),
      ("BatchNorm statistics held FIXED", L_GREY),
      ("Classification head — continued training", L_GREEN)],
     "LR = 1 × 10⁻⁵   ·   early stopping (patience = 10)"),
]
for x0, title, sub, edge, face, items, footer in panels:
    ax.add_patch(FancyBboxPatch((x0, 0.075), 0.44, 0.79,
                 boxstyle="round,pad=0.006,rounding_size=0.02",
                 facecolor=face, edgecolor=edge, linewidth=1.8))
    ax.text(x0 + 0.22, 0.815, title, ha="center", fontsize=11, fontweight="bold", color=edge)
    ax.text(x0 + 0.22, 0.768, sub, ha="center", fontsize=8.6, fontweight="bold", color=edge)
    for i, (label, iface) in enumerate(items):
        y = 0.655 - i * 0.122
        ax.add_patch(FancyBboxPatch((x0 + 0.022, y), 0.396, 0.084,
                     boxstyle="round,pad=0.005,rounding_size=0.012",
                     facecolor=iface, edgecolor=edge, linewidth=1.0))
        ax.text(x0 + 0.22, y + 0.042, label, ha="center", va="center",
                fontsize=8.2, color="#25313d")
        if i < len(items) - 1:
            arrow(ax, x0 + 0.22, y, y - 0.038)
    ax.text(x0 + 0.22, 0.105, footer, ha="center", fontsize=7.8,
            fontweight="bold", color=edge)
ax.add_patch(FancyArrowPatch((0.478, 0.47), (0.522, 0.47), arrowstyle="-|>",
             mutation_scale=16, linewidth=2.0, color=NAVY))
ax.text(0.5, 0.515, "fine-tune", ha="center", fontsize=8, fontweight="bold", color=NAVY)
source(ax, "Source: Author's design (2026). Strategy after Yosinski et al. (2014) and Tan & Le (2019).")
save(fig, "diag_fig36.png")

# ============================================================ Figure 2.2 (replaces fusion figure)
fig, ax = canvas(1150, 580, "Figure 2.2: EfficientNet Compound Scaling", band=0.082)
ax.text(0.5, 0.845,
        "A single coefficient φ scales network depth, width and input resolution together,\n"
        "rather than one dimension in isolation.",
        ha="center", va="center", fontsize=9, color="#2b3742")
variants = [
    (0.055, "Baseline\n(B0)", 0.16, "224 × 224", "5.3M", "77.1%", L_GREY, GREY),
    (0.255, "Depth only\n(d ×)", 0.24, "224 × 224", "—", "saturates", L_BLUE, BLUE),
    (0.455, "Width only\n(w ×)", 0.20, "224 × 224", "—", "saturates", L_PURPLE, PURPLE),
    (0.655, "Resolution only\n(r ×)", 0.16, "300 × 300", "—", "saturates", L_GREEN, GREEN),
    (0.855, "Compound\n(B3)", 0.30, "300 × 300", "12.2M", "81.6%", L_ORANGE, ORANGE),
]
for x, label, height, res, params, acc, face, edge in variants:
    width = 0.055 if "Width" not in label and "Compound" not in label else 0.075
    ax.add_patch(FancyBboxPatch((x - width / 2, 0.30), width, height,
                 boxstyle="round,pad=0.004,rounding_size=0.012",
                 facecolor=face, edgecolor=edge, linewidth=1.5))
    ax.text(x, 0.30 + height + 0.045, label, ha="center", va="center",
            fontsize=8.6, fontweight="bold", color=edge)
    ax.text(x, 0.245, res, ha="center", fontsize=7.6, color="#2b3742")
    ax.text(x, 0.200, params, ha="center", fontsize=7.6, color=GREY)
    ax.text(x, 0.152, acc, ha="center", fontsize=7.8, fontweight="bold", color=edge)
ax.text(0.5, 0.098,
        "ImageNet top-1 accuracy. Scaling one dimension alone saturates quickly; scaling all three\n"
        "together is what lets B3 reach 81.6% with only 12.2M parameters.",
        ha="center", va="center", fontsize=7.8, color="#2b3742")
ax.plot([0.02, 0.98], [0.295, 0.295], color=GREY, linewidth=1.0)
source(ax, "Source: Adapted from Tan & Le (2019), EfficientNet: Rethinking Model Scaling for CNNs.")
save(fig, "diag_fig_fusion.png")

# ============================================================ Figure 4.3
fig = plt.figure(figsize=(1100 / DPI, 620 / DPI), dpi=DPI)
fig.patch.set_facecolor(BG)
ax_band = fig.add_axes([0, 0.915, 1, 0.085]); ax_band.axis("off")
ax_band.add_patch(plt.Rectangle((0, 0), 1, 1, facecolor=NAVY))
ax_band.text(0.5, 0.5, "Figure 4.3: Performance Comparison — Proposed Model vs Baseline Models (Projected)",
             ha="center", va="center", fontsize=12.5, fontweight="bold", color="white")

ax = fig.add_axes([0.085, 0.20, 0.885, 0.66])
names = ["MobileNetV2", "EfficientNetB0", "VGG-16\n(Shaik et al.)",
         "ResNet-based\n(Snigdha et al.)", "Proposed\nModified EfficientNetB3"]
values = [93.8, 95.1, 91.2, 94.6, 97.1]
colours = ["#1f5f9e", "#b5401f", "#9aa3ad", "#5b4bb5", GREEN]
bars = ax.bar(names, values, color=colours, width=0.6)
bars[-1].set_edgecolor(ORANGE); bars[-1].set_linewidth(2.2)
ax.bar_label(bars, fmt="%.1f%%", fontsize=9, fontweight="bold", padding=3)
ax.set_ylim(80, 100)
ax.set_ylabel("Test Accuracy", fontsize=9, fontweight="bold", color=NAVY)
ax.tick_params(axis="x", labelsize=7.8)
ax.tick_params(axis="y", labelsize=7.8)
ax.grid(axis="y", alpha=0.3)
ax.set_facecolor("#ffffff")
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)

ax_note = fig.add_axes([0.10, 0.075, 0.80, 0.062]); ax_note.axis("off")
ax_note.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02,rounding_size=0.08",
                  facecolor="#fdf3e0", edgecolor=ORANGE, linewidth=1.3,
                  transform=ax_note.transAxes))
ax_note.text(0.5, 0.5, "⚠  PLACEHOLDER — for illustration only; replace with actual benchmarked results",
             ha="center", va="center", fontsize=8.4, color="#8a6100")
fig.text(0.5, 0.022,
         "Source: Baseline figures adapted from cited studies (Shaik et al., 2024; Snigdha et al., 2025); "
         "the proposed model value is projected, not yet empirically measured.",
         ha="center", fontsize=7, color=GREY)
save(fig, "diag_fig43.png")
