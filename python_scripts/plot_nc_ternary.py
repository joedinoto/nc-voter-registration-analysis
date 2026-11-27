#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 09:54:33 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ternary (Triangle) Plot of North Carolina Voter Registration Shares
(DEM, REP, UNA) across all 100 counties using pure Matplotlib.
"""

from pathlib import Path
import matplotlib.lines as mlines
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# 1. File paths (reusing cached CSV from your first script)
output_dir = Path(
    "/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output"
)
csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")
img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")
party_csv_path = csv_dir / "nc_party_registration_by_county.csv"
output_img_path = img_dir / "nc_party_ternary_plot.png"

# 2. Load county counts and normalize DEM, REP, UNA to sum to 100%
df = pd.read_csv(party_csv_path)
df["three_party_total"] = df["DEM"] + df["REP"] + df["UNA"]
df["share_DEM"] = df["DEM"] / df["three_party_total"]
df["share_REP"] = df["REP"] / df["three_party_total"]
df["share_UNA"] = df["UNA"] / df["three_party_total"]

# 3. Ternary-to-Cartesian projection helper
# Vertices: Top = UNA (100%), Bottom-Left = DEM (100%), Bottom-Right = REP (100%)
SQRT3_2 = np.sqrt(3) / 2.0


def ternary_to_xy(dem, rep, una):
    """Convert barycentric coordinates (dem + rep + una = 1) to 2D (x, y)."""
    x = 0.5 * (2.0 * rep + una)
    y = SQRT3_2 * una
    return x, y


df["x"], df["y"] = ternary_to_xy(
    df["share_DEM"].values,
    df["share_REP"].values,
    df["share_UNA"].values,
)

# 4. Assign colors by leading group (matching your map palette)
share_cols = ["share_DEM", "share_REP", "share_UNA"]
df["leader"] = df[share_cols].idxmax(axis=1)
df["leader_share"] = df[share_cols].max(axis=1)

COLOR_LOOKUP = {
    "share_DEM": "#1f78b4",  # Blue
    "share_REP": "#e31a1c",  # Red
    "share_UNA": "#636363",  # Gray
}
df["dot_color"] = df["leader"].map(COLOR_LOOKUP)

# Scale marker area by total registered voters
min_size, max_size = 35, 520
v_min, v_max = df["total_voters"].min(), df["total_voters"].max()
df["dot_size"] = min_size + (df["total_voters"] - v_min) / (v_max - v_min) * (
    max_size - min_size
)

# 5. Build figure and draw triangle geometry
fig, ax = plt.subplots(figsize=(12, 10.5), layout="constrained")

# Outer triangle border
triangle_x = [0.0, 1.0, 0.5, 0.0]
triangle_y = [0.0, 0.0, SQRT3_2, 0.0]
ax.plot(triangle_x, triangle_y, color="#222222", linewidth=2.0, zorder=3)

# Subtle internal gridlines every 20% (0.2, 0.4, 0.6, 0.8)
for step in [0.2, 0.4, 0.6, 0.8]:
    # Constant UNA (horizontal)
    x1, y1 = ternary_to_xy(1.0 - step, 0.0, step)
    x2, y2 = ternary_to_xy(0.0, 1.0 - step, step)
    ax.plot([x1, x2], [y1, y2], color="#dddddd", linewidth=0.8, zorder=1)

    # Constant DEM (parallel to right edge)
    x1, y1 = ternary_to_xy(step, 1.0 - step, 0.0)
    x2, y2 = ternary_to_xy(step, 0.0, 1.0 - step)
    ax.plot([x1, x2], [y1, y2], color="#dddddd", linewidth=0.8, zorder=1)

    # Constant REP (parallel to left edge)
    x1, y1 = ternary_to_xy(1.0 - step, step, 0.0)
    x2, y2 = ternary_to_xy(0.0, step, 1.0 - step)
    ax.plot([x1, x2], [y1, y2], color="#dddddd", linewidth=0.8, zorder=1)

    # Edge tick labels (every 20%)
    # Left edge (UNA %)
    lx, ly = ternary_to_xy(1.0 - step, 0.0, step)
    ax.text(
        lx - 0.025,
        ly,
        f"{int(step * 100)}%",
        ha="right",
        va="center",
        fontsize=8.5,
        color="#555555",
    )
    # Right edge (REP %)
    rx, ry = ternary_to_xy(0.0, step, 1.0 - step)
    ax.text(
        rx + 0.025,
        ry,
        f"{int(step * 100)}%",
        ha="left",
        va="center",
        fontsize=8.5,
        color="#555555",
    )
    # Bottom edge (DEM %)
    bx, by = ternary_to_xy(step, 1.0 - step, 0.0)
    ax.text(
        bx,
        by - 0.025,
        f"{int(step * 100)}%",
        ha="center",
        va="top",
        fontsize=8.5,
        color="#555555",
    )

# Dashed plurality region dividers meeting at exact 33.3% center tie
cx, cy = ternary_to_xy(1 / 3, 1 / 3, 1 / 3)
for mx, my in [
    ternary_to_xy(0.5, 0.5, 0.0),  # DEM = REP tie (UNA = 0)
    ternary_to_xy(0.5, 0.0, 0.5),  # DEM = UNA tie (REP = 0)
    ternary_to_xy(0.0, 0.5, 0.5),  # REP = UNA tie (DEM = 0)
]:
    ax.plot(
        [cx, mx],
        [cy, my],
        color="#777777",
        linestyle="--",
        linewidth=1.1,
        zorder=2,
    )


# 6. Plot all 100 counties (draw smaller dots on top of large urban dots)
df_sorted = df.sort_values("total_voters", ascending=False)
ax.scatter(
    df_sorted["x"],
    df_sorted["y"],
    s=df_sorted["dot_size"],
    c=df_sorted["dot_color"],
    alpha=0.82,
    edgecolors="#111111",
    linewidths=0.7,
    zorder=4,
)

# 7. Annotate notable counties (top 6 by population + extreme corners)
notable_names = set(df.nlargest(6, "total_voters")["county_name"])
notable_names.add(df.loc[df["share_DEM"].idxmax(), "county_name"])
notable_names.add(df.loc[df["share_REP"].idxmax(), "county_name"])
notable_names.add(df.loc[df["share_UNA"].idxmax(), "county_name"])

for _, row in df[df["county_name"].isin(notable_names)].iterrows():
    ax.annotate(
        text=row["county_name"],
        xy=(row["x"], row["y"]),
        xytext=(0, 7),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
        color="#111111",
        zorder=5,
    )

# 8. Vertex & axis direction labels
ax.text(
    0.5,
    SQRT3_2 + 0.035,
    "100% Unaffiliated (UNA)",
    ha="center",
    va="bottom",
    fontsize=12,
    fontweight="bold",
    color="#444444",
)
ax.text(
    -0.02,
    -0.045,
    "100% Democratic (DEM)",
    ha="center",
    va="top",
    fontsize=12,
    fontweight="bold",
    color="#1f78b4",
)
ax.text(
    1.02,
    -0.045,
    "100% Republican (REP)",
    ha="center",
    va="top",
    fontsize=12,
    fontweight="bold",
    color="#e31a1c",
)

# 9. Legend for Leading Group and County Population Size
legend_items = [
    mlines.Line2D(
        [], [], color="#1f78b4", marker="o", linestyle="None",
        markersize=9, markeredgecolor="#111111", label="DEM Plurality / Majority"
    ),
    mlines.Line2D(
        [], [], color="#e31a1c", marker="o", linestyle="None",
        markersize=9, markeredgecolor="#111111", label="REP Plurality / Majority"
    ),
    mlines.Line2D(
        [], [], color="#636363", marker="o", linestyle="None",
        markersize=9, markeredgecolor="#111111", label="UNA Plurality / Majority"
    ),
    mlines.Line2D(
        [], [], color="#777777", linestyle="--", linewidth=1.1,
        label="Plurality Boundary (3-Way Tie Center)"
    ),
]

ax.legend(
    handles=legend_items,
    title="County Registration Profile\n(Dot size = total registered voters)",
    loc="upper right",
    frameon=True,
    facecolor="white",
    edgecolor="#cccccc",
    fontsize=9.5,
    title_fontsize=10,
)

ax.set_title(
    "North Carolina Counties: Three-Way Registration Balance (DEM vs. REP vs. UNA)",
    fontsize=14.5,
    fontweight="bold",
    pad=14,
)

ax.set_xlim(-0.14, 1.14)
ax.set_ylim(-0.10, SQRT3_2 + 0.10)
ax.set_aspect("equal")
ax.axis("off")

plt.savefig(output_img_path, dpi=300, bbox_inches="tight")
print(f"Saved ternary plot to: {output_img_path}")
plt.show()
