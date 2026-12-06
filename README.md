# What Kuwait Employers Actually Want: Job Market Radar

I collected 125 recent job postings in Kuwait and analyzed what employers ask for in account management, business development, customer support and data/business analysis roles, with a closer look at entry-level postings.

I did this to answer a practical question as a fresh graduate: which skills do Kuwait job ads actually list, and do the entry-level ones ask for different things?

## Key findings

Based on 122 postings (3 of the 125 were removed by hand, see Limitations).

1. **Communication, sales and relationship skills lead.** Communication appears in 57% of postings, sales/targets in 52% and relationship management in 39%. English (36%) and Arabic (33%) are named less often than I expected.
2. **Technical tools are rarely listed.** SQL appears in 9 postings (7%) and Python in 3 (2.5%). Power BI and Tableau appear in none. Even among the 17 data and business analysis postings, SQL shows up in 6 and Excel or MS Office in 4.
3. **Reporting is expected without a named tool.** 34% of all postings, and 48% of account management postings, mention reporting, dashboards or KPIs, while only 9% of the non-analyst roles (8 of 91) name a data tool such as Excel or SQL.
4. **Entry-level postings stress communication and languages.** Of the 12 entry-level postings, 11 mention communication (92%, vs 53% in the rest), and 8 mention Arabic and 8 mention English (67% each, vs 29% and 33%). None mention SQL or Python.
5. **Most ads don't state experience.** 68 of 122 postings (56%) give no years of experience or entry-level wording. None of the 17 data and business analysis postings is clearly entry level: 9 are senior, 2 mid, and 6 don't say.

![Top skills overall](charts/1_top_skills_overall.png)
![Skills by role family](charts/2_skills_by_role_heatmap.png)
![Entry-level vs other postings](charts/3_entry_level_vs_other.png)

## Data

- **Source:** the JSearch API (via RapidAPI), which returns Google for Jobs results. These come from many job boards. About 40% of my postings came from one aggregator (JobLeads); LinkedIn, Indeed, Jooble and Tanqeeb are the next largest sources.
- **Collection:** 20 searches of the form "<role> in Kuwait" (for example account manager, data analyst, business development, customer support, customer success, call center agent), restricted to Kuwait and to postings from the last 30 days. Collected in December 2026.
- **Size:** 188 raw rows, 125 unique postings after removing duplicates (same title and employer), 122 after the manual exclusions.
- I did not scrape LinkedIn directly. JSearch only returns what Google for Jobs lists.

| Role family | Postings |
|---|---|
| Customer Support & Success | 37 |
| Business Development & Sales | 33 |
| Account Management | 21 |
| Data & Business Analysis | 17 |
| Data Entry / Admin | 10 |
| Other | 4 |

## Method

1. `fetch_jobs.py` calls the API, caches every response so no request is spent twice, and saves `kuwait_jobs_raw.csv`.
2. `analyze_jobs.py` cleans the text, groups each posting into a role family using its title, and finds skills with keyword rules (English and Arabic). It also reads years of experience and assigns a level:
   - **Entry:** 0-1 years, or fresh-graduate wording, or a junior-type title with no more than 1 year required.
   - **Junior:** exactly 2 years. **Mid:** 3-5. **Senior:** 6 or more, or a senior title (senior, head, lead, director).
   - **Not stated:** no years or entry-level wording found.
   - Each posting's level has a reason in the `experience_reason` column, so every call can be checked.
3. `make_charts.py` produces the charts and a table of experience levels by role family.

Tools: Python, pandas, matplotlib.

## Limitations

- **Small sample.** 122 postings in total, and as few as 10-17 in some groups and 12 at entry level. One posting can move a percentage by 5 to 10 points, so I only report large gaps and show counts where groups are small.
- **One month, one search engine.** The data is a snapshot of postings Google for Jobs showed in one month, not the whole Kuwait market. Postings from one aggregator make up about 40% of it.
- **Keyword matching.** Skills are detected by keywords, so the percentages are approximate. A generic word such as "sales" can match without a real requirement, and a posting that implies a skill without naming it is missed. Excel is probably undercounted, since many ads just say "MS Office".
- **Posting wording is not requirements.** Short entry-level ads often list basics such as languages explicitly, while senior ads describe responsibilities instead, which inflates some entry-level gaps.
- **Experience levels are rough.** Most postings don't state experience, and the rules take the smallest number of years mentioned.
- **Language.** Only 6 of the 122 descriptions are mainly in Arabic, so the results mostly reflect English-language postings.
- **Manual exclusions.** I removed 3 postings (two "Junior Lab Automation" ads and one "Associate, Data Science" ad) that looked mislabeled and are not typical Kuwait roles. The list is at the top of `make_charts.py`.

## Run it yourself

```
pip install requests pandas matplotlib
set RAPIDAPI_KEY=your_key      # Windows (use export on Mac/Linux)
python fetch_jobs.py --test    # 1 request, checks Kuwait coverage
python fetch_jobs.py
python analyze_jobs.py
python make_charts.py
```

You need a free JSearch account on RapidAPI (the free plan allows 200 requests a month). The API key is read from an environment variable and is not stored in the repo.

## Files

```
fetch_jobs.py           collect postings from the API (cached)
analyze_jobs.py         clean, group, extract skills and experience level
make_charts.py          charts and experience tables
kuwait_jobs_raw.csv     collected postings
jobs_clean.csv          cleaned postings with role family, skills, experience level
skills_*.csv            skill tables (overall, by role family, entry-level vs other)
charts/                 PNG charts
```
