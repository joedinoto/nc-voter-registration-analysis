from pathlib import Path
import polars as pl
import matplotlib.pyplot as plt

BASE_DIR = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data")
CUBE_PATH = BASE_DIR / "output" / "nc_cd_demographic_cube.parquet"
OUTPUT_IMG = BASE_DIR / "output_images" / "nc_cd_urban_vs_rural_age_curves.png"

COLORS = {
    "DEM": "#1f78b4",
    "REP": "#e31a1c",
    "UNA": "#636363",
    "OTHER": "#33a02c",
}

# Use normalized district numbers ("4", "12", "3", "11") to match NCSBE values
PANEL_DISTRICTS = [
    ("4", "NC-04 (Research Triangle / Urban Core)"),
    ("12", "NC-12 (Charlotte / Mecklenburg Urban)"),
    ("3", "NC-03 (Coastal Plain / Rural East)"),
    ("11", "NC-11 (Blue Ridge / Rural West)"),
]


def normalize_cd(expr: pl.Expr) -> pl.Expr:
    return (
        expr.cast(pl.Utf8)
        .str.strip_chars()
        .str.replace(r"^NC-?", "")
        .str.replace(r"^0+", "")
    )


def plot_cd_age_curves() -> None:
    OUTPUT_IMG.parent.mkdir(parents=True, exist_ok=True)

    raw_df = pl.read_parquet(CUBE_PATH).with_columns(
        normalize_cd(pl.col("cong_dist_abbrv")).alias("cd_norm"),
        pl.min_horizontal(pl.col("age"), pl.lit(95)).alias("age_capped"),
    )

    available_cds = sorted(raw_df["cd_norm"].unique().to_list())
    print("Available normalized districts in cube:", available_cds)

    df = raw_df.group_by(["cd_norm", "age_capped", "party_group"]).agg(
        pl.col("voter_count").sum()
    )

    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=300, sharex=True, sharey=True)
    fig.patch.set_facecolor("white")

    for ax, (cd_code, title) in zip(axes.flat, PANEL_DISTRICTS):
        sub = (
            df.filter(pl.col("cd_norm") == cd_code)
            .pivot(on="party_group", index="age_capped", values="voter_count")
            .fill_null(0)
            .sort("age_capped")
        )

        if sub.is_empty():
            print(f"Warning: No rows found for district '{cd_code}'")
            continue

        for col in ["DEM", "REP", "UNA", "OTHER"]:
            if col not in sub.columns:
                sub = sub.with_columns(pl.lit(0).alias(col))

        sub = sub.with_columns(
            (pl.col("DEM") + pl.col("REP") + pl.col("UNA") + pl.col("OTHER")).alias("total")
        ).with_columns(
            (pl.col("DEM") / pl.col("total") * 100).alias("pct_DEM"),
            (pl.col("REP") / pl.col("total") * 100).alias("pct_REP"),
            (pl.col("UNA") / pl.col("total") * 100).alias("pct_UNA"),
            (pl.col("OTHER") / pl.col("total") * 100).alias("pct_OTHER"),
        )

        ages = sub["age_capped"].to_numpy()
        for party in ["UNA", "DEM", "REP", "OTHER"]:
            ax.plot(
                ages,
                sub[f"pct_{party}"].to_numpy(),
                color=COLORS[party],
                linewidth=2.2,
                label=party,
            )

        ax.set_title(title, fontsize=11.5, fontweight="bold", pad=8)
        ax.set_xlim(18, 95)
        ax.set_ylim(0, 75)
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[1, 0].set_xlabel("Age (2026 Reference Year, 95 = 95+)", fontsize=10, fontweight="bold")
    axes[1, 1].set_xlabel("Age (2026 Reference Year, 95 = 95+)", fontsize=10, fontweight="bold")
    axes[0, 0].set_ylabel("Party Share (%)", fontsize=10, fontweight="bold")
    axes[1, 0].set_ylabel("Party Share (%)", fontsize=10, fontweight="bold")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.94),
        ncol=4,
        frameon=False,
        fontsize=11,
    )

    fig.suptitle(
        "Generational Party Registration Curves: Urban Core vs. Rural Congressional Districts",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    plt.savefig(OUTPUT_IMG, dpi=300)
    plt.close()
    print(f"Saved age curve comparison to: {OUTPUT_IMG}")


if __name__ == "__main__":
    plot_cd_age_curves()
