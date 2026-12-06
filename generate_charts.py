from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


EXCLUDE_TITLE_CONTAINS = [
    "junior lab automation",
    "junior laboratory automation",
    "associate, data science",
]

# "Excel" and "MS Office" are already merged into "Excel / MS Office" for charts.
HIDE_SKILLS = {"Excel", "MS Office"}

OUT = Path("charts")
OUT.mkdir(exist_ok=True)

COLOR_MAIN = "#2F5D8A"
COLOR_ENTRY = "#D9822B"
COLOR_OTHER = "#8FA9C4"


def load() -> pd.DataFrame:
    df = pd.read_csv("jobs_clean.csv")
    df["skills"] = df["skills"].fillna("").map(lambda s: [x for x in s.split("; ") if x])
    title = df["title"].fillna("").str.lower()
    drop = pd.Series(False, index=df.index)
    for frag in EXCLUDE_TITLE_CONTAINS:
        drop |= title.str.contains(frag, regex=False)
    print(f"Excluded {int(drop.sum())} postings by title; {int((~drop).sum())} remain.")
    df = df[~drop].copy()
    df["skills"] = df["skills"].map(lambda l: [s for s in l if s not in HIDE_SKILLS])
    return df


def skill_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Rows = postings, columns = skills (True/False)."""
    all_skills = sorted({s for l in df["skills"] for s in l})
    m = pd.DataFrame({s: df["skills"].map(lambda l, s=s: s in l) for s in all_skills})
    m.index = df.index
    return m


def chart_overall(df, m):
    n = len(df)
    pct = (m.sum() / n * 100).sort_values(ascending=False).head(12)[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(pct.index, pct.values, color=COLOR_MAIN)
    for y, v in enumerate(pct.values):
        ax.text(v + 0.8, y, f"{v:.0f}%", va="center", fontsize=9)
    ax.set_xlim(0, max(pct.values) + 10)
    ax.set_xlabel("% of postings that mention it")
    ax.set_title(f"What Kuwait employers ask for most (n = {n} postings)", fontsize=12, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Source: Google for Jobs via JSearch API, Dec 2026. Keyword matching, so figures are approximate.",
             fontsize=7, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "1_top_skills_overall.png", dpi=200)
    plt.close(fig)


def chart_heatmap(df, m):
    families = (df["role_family"].value_counts().loc[lambda s: s.index != "Other"]).index.tolist()
    top_skills = (m.sum().sort_values(ascending=False).head(12)).index.tolist()

    pct = np.zeros((len(families), len(top_skills)))
    cnt = np.zeros_like(pct, dtype=int)
    sizes = []
    for i, fam in enumerate(families):
        sub = m[df["role_family"] == fam]
        sizes.append(len(sub))
        for j, sk in enumerate(top_skills):
            cnt[i, j] = int(sub[sk].sum())
            pct[i, j] = cnt[i, j] / len(sub) * 100

    fig, ax = plt.subplots(figsize=(10, 4.8))
    im = ax.imshow(pct, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(top_skills)))
    ax.set_xticklabels(top_skills, rotation=40, ha="right", fontsize=9)
    ax.set_yticks(range(len(families)))
    ax.set_yticklabels([f"{f} (n={s})" for f, s in zip(families, sizes)], fontsize=9)
    for i in range(len(families)):
        for j in range(len(top_skills)):
            c = "white" if pct[i, j] > 55 else "black"
            ax.text(j, i, str(cnt[i, j]), ha="center", va="center", fontsize=8, color=c)
    ax.set_title("Skills by role family (cell = number of postings; colour = % of that family)",
                 fontsize=11, loc="left")
    fig.colorbar(im, ax=ax, label="% of family postings", shrink=0.8)
    fig.text(0.01, 0.01, "Small groups (n < 15) are noisy: one posting moves the colour a lot.",
             fontsize=7, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "2_skills_by_role_heatmap.png", dpi=200)
    plt.close(fig)


def chart_entry(df, m):
    is_entry = df["experience_level"] == "Entry (0-1 yrs)"
    n_e, n_o = int(is_entry.sum()), int((~is_entry).sum())
    pe = m[is_entry].sum() / max(n_e, 1) * 100
    po = m[~is_entry].sum() / max(n_o, 1) * 100
    order = pe.sort_values(ascending=False).head(10).index[::-1]

    y = np.arange(len(order))
    h = 0.38
    fig, ax = plt.subplots(figsize=(8.5, 6))
    ax.barh(y + h / 2, pe[order].values, height=h, color=COLOR_ENTRY, label=f"Entry-level postings (n={n_e})")
    ax.barh(y - h / 2, po[order].values, height=h, color=COLOR_OTHER, label=f"All other postings (n={n_o})")
    ax.set_yticks(y)
    ax.set_yticklabels(order)
    ax.set_xlabel("% of postings that mention it")
    ax.set_title("Entry-level vs. other postings", fontsize=12, loc="left")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01,
             f"Entry level = 0-1 years or fresh-graduate wording. Only {n_e} postings, so treat gaps under ~10 points as noise.",
             fontsize=7, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "3_entry_level_vs_other.png", dpi=200)
    plt.close(fig)


def experience_counts(df):
    tab = pd.crosstab(df["role_family"], df["experience_level"])
    tab["n_postings"] = tab.sum(axis=1)
    tab.to_csv("experience_counts_by_family.csv", encoding="utf-8-sig")
    print("\nExperience level by role family (counts):")
    print(tab.to_string())


def main():
    df = load()
    m = skill_matrix(df)
    chart_overall(df, m)
    chart_heatmap(df, m)
    chart_entry(df, m)
    experience_counts(df)
    print(f"\nCharts saved in: {OUT.resolve()}")


if __name__ == "__main__":
    main()