import re
import argparse
import html

import pandas as pd

# ---------------------------------------------------------------- role families
# Order matters: the first match wins.
FAMILIES = [
    ("Data Entry / Admin", r"data entry|typist|clerk"),
    ("Data & Business Analysis",
     r"data (analyst|analytics|scien|engineer)|business analyst|\bba\b|\bbi\b|business intelligence|"
     r"insights?|financial analyst|operations analyst|analytics|\banalyst\b"),
    ("Account Management",
     r"account(s)? manager|key account|account executive|relationship manager|"
     r"client (services?|relations?|manager)|account officer|relationship (officer|executive)|"
     r"customer relationship"),
    ("Customer Support & Success",
     r"customer (support|service|success|care|experience)|client support|call cent(er|re)|"
     r"contact cent(er|re)|help ?desk|technical support|support (specialist|agent|engineer|officer)|"
     r"client success|it support|desktop support"),
    ("Business Development & Sales",
     r"business develop|\bsales\b|bd executive|lead generation|partnership"),
]


def role_family(title: str) -> str:
    t = (title or "").lower()
    for name, pattern in FAMILIES:
        if re.search(pattern, t):
            return name
    return "Other"


# ---------------------------------------------------------------- skills
# name -> (category, regex). Matching is case-insensitive; Arabic variants included.
SKILLS = {
    # tools
    "Excel": ("Tool", r"\bexcel\b|spreadsheets?|اكسل|إكسل|إكسيل"),
    "SQL": ("Tool", r"\bsql\b|mysql|postgres|t-sql"),
    "Python": ("Tool", r"\bpython\b"),
    "R": ("Tool", r"\brstudio\b|\bR programming\b|\bR language\b|\bin R\b"),
    "Power BI": ("Tool", r"power\s?-?bi"),
    "Tableau": ("Tool", r"\btableau\b"),
    "Looker / Data Studio": ("Tool", r"looker|data studio"),
    "CRM": ("Tool", r"\bcrm\b|salesforce|hubspot|zoho|odoo|dynamics 365"),
    "ERP / SAP": ("Tool", r"\bsap\b|\berp\b|oracle"),
    "MS Office": ("Tool", r"ms office|microsoft office|word|powerpoint|office 365"),
    "Excel / MS Office": ("Tool", r"\bexcel\b|spreadsheets?|اكسل|إكسل|إكسيل|ms office|microsoft office|word|powerpoint|office 365"),
    "Google Workspace": ("Tool", r"google (workspace|sheets|docs)|g suite"),
    "Social / Digital Marketing": ("Tool", r"social media|digital marketing|seo\b|google ads|meta ads"),
    # languages
    "Arabic": ("Language", r"\barabic\b|العربية|اللغة العربية|عربي"),
    "English": ("Language", r"\benglish\b|الانجليزية|الإنجليزية|الانكليزية"),
    # skills
    "Communication": ("Skill", r"communicat|تواصل"),
    "Negotiation": ("Skill", r"negotiat|تفاوض"),
    "Presentation": ("Skill", r"presentation|presenting|عروض تقديمية"),
    "Reporting / Dashboards": ("Skill", r"report(ing|s)\b|dashboard|kpi"),
    "Analytical thinking": ("Skill", r"data analy|analytical|analysis|تحليل"),
    "Problem Solving": ("Skill", r"problem[- ]solving|troubleshoot"),
    "Customer Service": ("Skill", r"customer (service|support|satisfaction|relations)|خدمة العملاء|خدمة عملاء"),
    "Sales / Targets": ("Skill", r"\bsales\b|sales targets?|quota|revenue|مبيعات"),
    "Lead Generation / Prospecting": ("Skill", r"lead generation|prospect|cold call|new clients|new business"),
    "Relationship Management": ("Skill", r"relationship|client retention|account management|إدارة الحسابات"),
    "Teamwork": ("Skill", r"team ?work|team player|collaborat|cross-functional"),
    "Time Management": ("Skill", r"time management|prioriti|multi-?task|deadline"),
    "Project Management": ("Skill", r"project management|\bpmp\b|agile|scrum"),
}
SKILL_RE = {k: re.compile(v[1], re.IGNORECASE) for k, v in SKILLS.items()}


def extract_skills(text: str) -> list:
    return [name for name, rx in SKILL_RE.items() if rx.search(text)]


# ---------------------------------------------------------------- experience
RANGE_RE = re.compile(r"(\d{1,2})\s*(?:-|–|to|إلى)\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?|سنوات|سنة)", re.I)
SINGLE_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)(?:['’]?s)?\s*(?:of\s*)?(?:relevant\s*|proven\s*|work\s*)?(?:experience|exp)?", re.I)
FRESH_RE = re.compile(r"fresh(?:er)?s?\s*graduates?|fresh grad|entry[- ]level|no experience|"
                      r"recent graduates?|graduates? (?:are )?welcome|حديثي التخرج|بدون خبرة", re.I)


def min_years(text: str):
    """Smallest years-of-experience number mentioned, or None."""
    nums = []
    for a, b in RANGE_RE.findall(text):
        nums.append(int(a))
    for m in SINGLE_RE.findall(text):
        pass
    # single mentions: only count the ones that sit near 'experience'
    for m in re.finditer(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", text, re.I):
        window = text[max(0, m.start() - 60): m.end() + 60].lower()
        if "experience" in window or "exp" in window or "خبرة" in window:
            nums.append(int(m.group(1)))
    nums = [n for n in nums if 0 <= n <= 25]
    return min(nums) if nums else None


SENIOR_TITLE_RE = re.compile(r"\bsenior\b|\bsr\b|\blead\b|\bhead\b|\bdirector\b|\bprincipal\b|\bchief\b|\bvp\b", re.I)
JUNIOR_TITLE_RE = re.compile(r"\bintern\b|internship|\bjunior\b|\bassociate\b|trainee", re.I)


def experience_level(title: str, text: str):
    """Returns (min_years, level, reason). Entry = 0-1 yrs or explicit fresh-grad wording."""
    yrs = min_years(text)
    t = title or ""
    fresh = bool(FRESH_RE.search(text))
    junior_title = bool(JUNIOR_TITLE_RE.search(t))

    # 1) a senior title always wins over a stray "1 year" mention in the text
    if SENIOR_TITLE_RE.search(t):
        return yrs, "Senior (6+ yrs)", "senior title"

    # 2) explicit entry-level wording / junior-type title (unless 2+ years are required)
    if fresh or junior_title:
        why = "fresh-grad wording" if fresh else "junior-type title"
        if fresh and junior_title:
            why = "fresh-grad wording + junior-type title"
        if yrs is None or yrs <= 1:
            return yrs, "Entry (0-1 yrs)", why
        if yrs == 2:
            return yrs, "Junior (2 yrs)", why + " but 2 yrs required"

    # 3) years of experience stated in the text (smallest number found)
    if yrs is not None:
        if yrs <= 1:
            return yrs, "Entry (0-1 yrs)", f"{yrs} yrs stated"
        if yrs == 2:
            return yrs, "Junior (2 yrs)", "2 yrs stated"
        if yrs <= 5:
            return yrs, "Mid (3-5 yrs)", f"{yrs} yrs stated"
        return yrs, "Senior (6+ yrs)", f"{yrs} yrs stated"

    return None, "Not stated", "no years or entry wording found"


# ---------------------------------------------------------------- cleaning
def clean_text(s: str) -> str:
    s = html.unescape(str(s))
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def norm_title(s: str) -> str:
    s = re.sub(r"[^a-z0-9\u0600-\u06FF ]", " ", str(s).lower())
    return re.sub(r"\s+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="kuwait_jobs_raw.csv")
    args = ap.parse_args()

    df = pd.read_csv(args.input)
    n0 = len(df)

    df["description"] = df["description"].fillna("").map(clean_text)
    df["title_norm"] = df["title"].map(norm_title)
    df["employer_norm"] = df["employer"].fillna("").map(norm_title)

    # drop duplicates (same title + employer after normalising) and empty descriptions
    df = df.drop_duplicates(subset=["title_norm", "employer_norm"])
    df = df[df["description"].str.len() >= 150].copy()
    n1 = len(df)

    df["role_family"] = df["title"].map(role_family)
    df["skills"] = df["description"].map(extract_skills)

    exp = [experience_level(t, d) for t, d in zip(df["title"], df["description"])]
    df["min_years_exp"] = [e[0] for e in exp]
    df["experience_level"] = [e[1] for e in exp]
    df["experience_reason"] = [e[2] for e in exp]

    arabic_chars = df["description"].str.count(r"[\u0600-\u06FF]")
    df["arabic_description"] = (arabic_chars / df["description"].str.len().clip(lower=1)) > 0.3

    # ---------- outputs
    out = df.drop(columns=["title_norm", "employer_norm"]).copy()
    out["skills"] = out["skills"].map(lambda l: "; ".join(l))
    out.to_csv("jobs_clean.csv", index=False, encoding="utf-8-sig")

    # long format for counting skills
    long = df[["role_family", "skills"]].explode("skills").dropna()
    total = len(df)

    overall = (long["skills"].value_counts() / total * 100).round(1).rename("pct_of_postings")
    overall = overall.rename_axis("skill").reset_index()
    overall["category"] = overall["skill"].map(lambda s: SKILLS[s][0])
    overall.to_csv("skills_overall.csv", index=False, encoding="utf-8-sig")

    # per-family tables: leave out "Other" (too small / mixed); flag small groups
    main_df = df[df["role_family"] != "Other"]
    fam_sizes = main_df["role_family"].value_counts()
    long_f = main_df[["role_family", "skills"]].explode("skills").dropna()
    by_fam = (long_f.groupby(["role_family", "skills"]).size()
              .rename("postings").reset_index())
    by_fam["family_size"] = by_fam["role_family"].map(fam_sizes)
    by_fam["pct_of_family"] = (by_fam["postings"] / by_fam["family_size"] * 100).round(1)
    by_fam["small_sample"] = by_fam["family_size"] < 15
    by_fam = by_fam.rename(columns={"skills": "skill"}).sort_values(
        ["role_family", "pct_of_family"], ascending=[True, False])
    by_fam.to_csv("skills_by_family.csv", index=False, encoding="utf-8-sig")

    exp_tab = pd.crosstab(main_df["role_family"], main_df["experience_level"])
    exp_pct = (exp_tab.div(exp_tab.sum(axis=1), axis=0) * 100).round(1)
    exp_pct["n_postings"] = exp_tab.sum(axis=1)
    exp_pct.to_csv("experience_by_family.csv", encoding="utf-8-sig")

    # entry-level view: what do entry-level postings ask for vs. the rest?
    is_entry = df["experience_level"] == "Entry (0-1 yrs)"
    entry, rest = df[is_entry], df[~is_entry]

    def pct(sub):
        l = sub[["skills"]].explode("skills").dropna()
        return (l["skills"].value_counts() / max(len(sub), 1) * 100).round(1)

    entry_tab = pd.DataFrame({"entry_pct": pct(entry), "other_pct": pct(rest)}).fillna(0)
    entry_tab["difference"] = (entry_tab["entry_pct"] - entry_tab["other_pct"]).round(1)
    entry_tab["category"] = entry_tab.index.map(lambda s: SKILLS[s][0])
    entry_tab = entry_tab.sort_values("entry_pct", ascending=False).rename_axis("skill").reset_index()
    entry_tab.insert(1, "n_entry_postings", len(entry))
    entry_tab.to_csv("skills_entry_level.csv", index=False, encoding="utf-8-sig")

    # ---------- printout
    print(f"Rows in: {n0} | after de-dup and dropping empty descriptions: {n1}")
    print("\nPostings per role family:")
    print(fam_sizes.to_string())
    print("\nTop 15 skills overall (% of postings):")
    print(overall.head(15).to_string(index=False))
    print("\nExperience level by role family (% of postings):")
    print(exp_pct.to_string())
    print(f"\nEntry-level postings (0-1 yrs or fresh-grad wording): {len(entry)} of {total}")
    print("Top 12 skills in entry-level postings (% of entry-level postings):")
    print(entry_tab.head(12)[["skill", "entry_pct", "other_pct", "difference"]].to_string(index=False))
    print("\nSaved: jobs_clean.csv, skills_overall.csv, skills_by_family.csv, "
          "experience_by_family.csv, skills_entry_level.csv")


if __name__ == "__main__":
    main()