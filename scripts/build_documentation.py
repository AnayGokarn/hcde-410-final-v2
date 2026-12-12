"""Build documentation.html: one self-contained page with the data pipeline,
code, results and first-pass analysis for the study.

Every table is read from the files in data/ and results/, so re-running this
after re-running the analysis keeps the page in sync. The narrative text
(sections marked "Analysis") is written by hand below and must be revised when
results change.

Usage: python scripts/build_documentation.py
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import platform
from importlib.metadata import version
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RES = ROOT / "results" / "rq1"
OUT = ROOT / "documentation.html"

CITY_ORDER = ["London", "Amsterdam", "New York City"]
OUTCOME_LABEL = {"poor_health_pct": "Poor general health", "obesity_pct": "Obesity",
                 "inactivity_pct": "Physical inactivity", "mental_distress_pct": "Poor mental health"}
SCRIPTS = [
    ("fetch_acs_nyc.py", "Streams ACS 5-year summary files (no API key) and keeps NYC tract rows."),
    ("build_dataset.py", "Cleans, harmonises and combines all raw data into the single long table; builds crosswalks."),
    ("rq1_regressions.py", "RQ1 nested population-weighted models M0-M3, VIF, NYC Moran's I."),
    ("rq1_spatial.py", "Spatial diagnostics, spatial error and lag models, k-neighbour sensitivity."),
    ("rq1_figure.py", "Draws the RQ1 figure."),
    ("rivm_check.py", "RIVM predictor check: adds owner-occupied share to M2 (Amsterdam vs London)."),
    ("chs_crosscheck.py", "NYC cross-check: CHS direct survey vs PLACES at UHF42, identical models."),
    ("ggd_amsterdam_crosscheck.py", "Amsterdam cross-check: GGD direct survey (BBGA) vs RIVM at GGW-gebied, identical models."),
    ("london_robustness.py", "London robustness checks: exposure split, weighting, influence, extra SES controls, outcome, scale, 2011."),
    ("london_robustness_figure.py", "Forest plot of the London robustness checks."),
    ("rq2_london.py", "RQ2 London: first differences 2011→2021 on harmonised MSOAs, stock/dilution decomposition, spatial check."),
    ("rq2_london_figure.py", "RQ2 scatter figure (raw and partial-regression)."),
    ("rq3_concentration.py", "RQ3: concentration measures (Moran's I, LISA, dissimilarity) and SLX / LISA models."),
    ("rq3_figure.py", "RQ3 maps of LISA classes."),
    ("build_documentation.py", "Builds this page."),
]


# ------------------------------------------------------------------ helpers

def esc(x) -> str:
    return html.escape(str(x))


def num(x, d=2) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    if isinstance(x, (int,)) or (isinstance(x, float) and float(x).is_integer() and d == 0):
        return f"{int(x):,}"
    if round(x, d) == 0:
        x = 0.0  # avoid "−0.00"
    return f"{x:,.{d}f}".replace("-", "−")


def ci(b, lo, hi, d=2) -> str:
    return f"{num(b, d)} <span class='ci'>[{num(lo, d)}, {num(hi, d)}]</span>"


def table(df: pd.DataFrame, caption: str = "", numeric_from: int = 1, raw_html: bool = False) -> str:
    head = "".join(f"<th{' class=num' if i >= numeric_from else ''}>{esc(c)}</th>" for i, c in enumerate(df.columns))
    rows = []
    for _, r in df.iterrows():
        cells = []
        for i, v in enumerate(r):
            text = str(v) if raw_html else esc(v)
            cells.append(f"<td{' class=num' if i >= numeric_from else ''}>{text}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    cap = f"<caption>{caption}</caption>" if caption else ""
    return f"<div class='tbl'><table>{cap}<thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"


def code_block(path: Path, blurb: str) -> str:
    src = path.read_text(encoding="utf-8")
    n = src.count("\n") + 1
    return (f"<details class='code'><summary><code>scripts/{esc(path.name)}</code> "
            f"<span class='muted'>· {n} lines · {esc(blurb)}</span></summary>"
            f"<pre><code>{esc(src)}</code></pre></details>")


# --------------------------------------------------------------- sections

def data_sections(d: pd.DataFrame) -> str:
    counts = (d.groupby(["city", "wave"])
                .agg(units=("row_id", "size"), included=("include_in_analysis", "sum"),
                     population=("population", "sum")).reset_index())
    inc_pop = d[d.include_in_analysis].groupby(["city", "wave"]).population.sum()
    counts["pop_excl"] = [100 * (1 - inc_pop[(r.city, r.wave)] / r.population) for r in counts.itertuples()]
    counts["city"] = pd.Categorical(counts.city, CITY_ORDER)
    counts = counts.sort_values(["city", "wave"])
    unit = {"London": "MSOA", "Amsterdam": "buurt", "New York City": "census tract"}
    ct = pd.DataFrame({
        "City": counts.city.astype(str), "Wave": counts.wave, "Unit": counts.city.astype(str).map(unit),
        "Units": counts.units.map(lambda v: num(v, 0)), "Included": counts.included.map(lambda v: num(v, 0)),
        "Population": counts.population.map(lambda v: num(v, 0)),
        "% population excluded": counts.pop_excl.map(lambda v: num(v, 2)),
    })

    # descriptives: median [IQR] of included rows
    vars_ = [("social_housing_pct", "Social-housing share (%)"), ("all_hud_assisted_pct", "All HUD-assisted (%) †"),
             ("poor_health_pct", "Poor general health (%)"), ("obesity_pct", "Obesity (%)"),
             ("inactivity_pct", "Physical inactivity (%)"), ("mental_distress_pct", "Poor mental health (%)"),
             ("income", "Income (local currency) ‡"), ("low_income_pct", "Low income / poverty (%)"),
             ("age_65plus_pct", "Aged 65+ (%)"), ("minority_pct", "Minority (%)"),
             ("single_person_hh_pct", "One-person households (%)"), ("pop_density_km2", "Density (per km²)")]
    inc = d[d.include_in_analysis]
    cols = [(c, w) for c in CITY_ORDER for w in sorted(inc[inc.city == c].wave.unique())]
    rows = []
    for v, label in vars_:
        row = {"Variable": label}
        for c, w in cols:
            s = inc[(inc.city == c) & (inc.wave == w)][v].dropna()
            dec = 0 if v in ("income", "pop_density_km2") else 1
            row[f"{c.replace('New York City', 'NYC')} {w}"] = (
                "–" if s.empty else f"{num(s.median(), dec)} <span class='ci'>[{num(s.quantile(.25), dec)}–{num(s.quantile(.75), dec)}]</span>")
        rows.append(row)
    desc = pd.DataFrame(rows)

    src = pd.read_csv(DATA / "sources.csv")
    src_t = pd.DataFrame({
        "City": src.city, "Dataset": src.dataset,
        "Raw file(s)": src["raw_file(s)"].map(lambda s: f"<code>{esc(s)}</code>"),
        "Used for": src.used_for.map(esc),
        "Source": [f"<a href='{esc(u)}'>link</a>" for u in src.url], "Licence": src.license.map(esc),
    })
    src_t["City"] = src_t.City.map(esc)
    src_t["Dataset"] = src_t.Dataset.map(esc)

    dd = pd.read_csv(DATA / "data_dictionary.csv").fillna("")
    dd_t = dd.rename(columns={"column": "Column", "description": "Description", "london": "London",
                              "amsterdam": "Amsterdam", "nyc": "NYC"})
    dd_t["Column"] = dd_t.Column.map(lambda s: f"<code>{esc(s)}</code>")
    for c in ["Description", "London", "Amsterdam", "NYC"]:
        dd_t[c] = dd_t[c].map(esc)

    nyc = d[d.city == "New York City"]
    g = nyc.groupby("harmonised_unit_id").wave.nunique()
    shape = nyc.groupby(["harmonised_unit_id", "wave"]).size().unstack()
    single = int(((shape[2019] == 1) & (shape[2022] == 1)).sum())
    ldn = d[d.city == "London"].groupby("harmonised_unit_id").wave.nunique()

    return f"""
<section id="data">
<h2>2. Data</h2>
<p>All raw downloads are stored unchanged in <code>data/raw/&lt;city&gt;/</code>. A single script,
<code>scripts/build_dataset.py</code>, turns them into one long table:
<code>data/processed/housing_health_combined.xlsx</code> (also as <code>.csv</code>). The table has
<strong>{num(len(d), 0)} rows × {d.shape[1]} columns</strong>, one row per neighbourhood per wave.
The workbook also holds the data dictionary, the source list, unit counts and the NYC tract crosswalk.</p>

<h3 id="data-units">2.1 Units, waves and exclusions</h3>
{table(ct, numeric_from=3)}
<p>No rows are deleted. <code>include_in_analysis</code> is FALSE when a unit has fewer than 500 residents,
no households, a missing or suppressed exposure, or a missing headline outcome. <code>exclusion_reason</code> says which.
Values changed during cleaning are listed in <code>data_quality_note</code>:</p>
<ul>
<li>shares of 100–101% (rounding of published counts) are clipped to 100;</li>
<li>shares above 101% (e.g. more HUD units than ACS housing units in a tract) are set to missing.</li>
</ul>

<h3 id="data-harmonise">2.2 Harmonised variables</h3>
<p>Every outcome is coded as <strong>% with worse health</strong> (higher = worse), and every share is 0–100.
Definitions still differ between countries. Compare <em>within-city standardised</em> associations, not levels across cities.</p>
<div class="tbl"><table>
<thead><tr><th>Construct</th><th>London (MSOA)</th><th>Amsterdam (buurt)</th><th>New York City (tract)</th></tr></thead>
<tbody>
<tr><td>Exposure: social-housing share</td><td>% households in social rent (council + housing association), Census</td><td>% dwellings owned by housing corporations, CBS</td><td>HUD public-housing units ÷ ACS housing units (2022). 2019 wave: all HUD-assisted only</td></tr>
<tr><td>Poor general health (headline)</td><td>% bad / very bad health, Census (direct count)</td><td>100 − % perceived health good (18+), RIVM (modelled)</td><td>% fair / poor health (18+), CDC PLACES (modelled)</td></tr>
<tr><td>Obesity · inactivity · mental health</td><td>Not at MSOA level</td><td>RIVM (modelled)</td><td>PLACES (modelled)</td></tr>
<tr><td>Income</td><td>Mean net household income (ONS model)</td><td>Mean income per resident + % low-income households</td><td>Median household income + % below poverty</td></tr>
<tr><td>Demographics</td><td colspan="3">% 65+, % children (0–14; NYC 0–17), % minority / migration background, % one-person households, log density</td></tr>
</tbody></table></div>

<h3 id="data-desc">2.3 Descriptive statistics</h3>
<p>Medians with interquartile ranges, for included rows. † NYC 2019 only. ‡ GBP, EUR or USD, nominal.
London 2011 income is 2011/12 net weekly income × 52.</p>
{table(desc, raw_html=True)}

<h3 id="data-crosswalk">2.4 Matching neighbourhoods across waves (for RQ2)</h3>
<p>Rows with the same <code>harmonised_unit_id</code> are the same place in both waves. Before differencing, aggregate each wave to that ID.</p>
<ul>
<li><strong>London:</strong> {len(ldn)} harmonised units, {int((ldn == 2).sum())} of them observed in both 2011 and 2021.
They are built from the ONS exact-fit MSOA 2011↔2021 lookup, with split and merged MSOAs grouped.</li>
<li><strong>Amsterdam:</strong> buurt codes are identical in 2016 and 2022, so no crosswalk is needed.</li>
<li><strong>NYC:</strong> {len(g)} harmonised units, {int((g == 2).sum())} in both waves. {single} of them are a single tract in both years.
They are built from the Census 2020 tract relationship file: a 2010 and a 2020 tract are linked when they share ≥ 5% of either tract's land.
Smaller slivers are not linked, because linking them chains up to 21 tracts into one unit.
<code>harmonised_fit_pct</code> (median 100, minimum {num(nyc.harmonised_fit_pct.min(), 1)}) records how cleanly each tract nests.</li>
</ul>

<h3 id="data-deviations">2.5 Changes from the study plan</h3>
<ul>
<li><strong>Amsterdam:</strong> RIVM <em>indeling 2022</em> (50120NED) instead of <em>indeling 2024</em>. Its codes match CBS 2016 and 2022 exactly. The 2024 CBS table is missing income for ~70% of buurten.</li>
<li><strong>NYC exposure:</strong> HUD's <em>Public Housing Buildings</em> layer. HUD's <em>Picture of Subsidized Households</em> site blocks automated downloads. The 2019 wave has only all-HUD-assisted housing (Dec 2020 snapshot).</li>
<li><strong>NYC early outcomes:</strong> PLACES 2021 release (BRFSS 2019). The 2020 release has no general-health measure.</li>
<li><strong>NYC controls:</strong> the Census API now needs a key, so ACS comes from the public bulk summary files instead.</li>
<li><strong>London:</strong> income is FYE2023 for the 2021 wave (already on 2021 MSOAs). Children are 0–14 because the 2021 age bands don't split at 15.</li>
</ul>

<h3 id="data-sources">2.6 Sources</h3>
{table(src_t, numeric_from=99, raw_html=True)}

<details><summary><strong>Data dictionary</strong> ({len(dd)} columns)</summary>
{table(dd_t, numeric_from=99, raw_html=True)}
</details>
</section>"""


def rq1_section() -> str:
    c = pd.read_csv(RES / "rq1_coefficients.csv")
    f = pd.read_csv(RES / "rq1_model_fit.csv")
    smp = pd.read_csv(RES / "rq1_samples.csv")
    vif = pd.read_csv(RES / "rq1_vif_M2_poor_health.csv")

    rows = []
    for city in CITY_ORDER:
        for outcome, label in OUTCOME_LABEL.items():
            s = c[(c.city == city) & (c.outcome == outcome)].set_index("model")
            if s.empty:
                continue
            r2 = f[(f.city == city) & (f.outcome == outcome)].set_index("model").r2
            row = {"City": city, "Outcome": label, "n": num(s.loc["M0", "n"], 0)}
            for m in ["M0", "M1", "M2", "M3"]:
                row[m] = ci(s.loc[m, "beta_std"], s.loc[m, "ci_low"], s.loc[m, "ci_high"])
            row["M2: pp per +10 pp"] = num(s.loc["M2", "pp_per_10pp_social"], 2)
            row["Shrink M0→M2"] = f"{num(s.loc['M2', 'attenuation_vs_M0_pct'], 0)}%"
            row["R² M2"] = num(r2["M2"], 2)
            rows.append(row)
    coef_t = pd.DataFrame(rows)

    vif_t = vif.pivot(index="variable", columns="city", values="vif").reindex(columns=CITY_ORDER).round(2)
    vif_t = vif_t.reset_index().rename(columns={"variable": "Variable"}).fillna("–")
    vif_t["Variable"] = vif_t.Variable.map(lambda s: f"<code>{esc(s)}</code>")

    fig = base64.b64encode((RES / "fig_rq1_attenuation.png").read_bytes()).decode()
    nn = smp.groupby("city").agg(n=("n", "max"), dropped=("dropped_incomplete", "max")).reindex(CITY_ORDER)

    return f"""
<section id="rq1">
<h2>3. RQ1 — Cross-sectional association</h2>
<p class="q">Within each city, is a neighbourhood's social-housing share associated with its health once income,
age structure, ethnicity / migration background and density are accounted for? How much of the raw gap do those characteristics explain?</p>

<h3 id="rq1-method">3.1 Method</h3>
<ul>
<li><strong>Samples:</strong> the core cross-section in each city: London 2021 (n = {num(nn.loc['London','n'],0)}),
Amsterdam 2022 (n = {num(nn.loc['Amsterdam','n'],0)}) and NYC 2022 (n = {num(nn.loc['New York City','n'],0)}).
Included rows only, with complete cases across all M3 variables (dropped: {num(nn.dropped.sum(),0)} units).
The four models share the same sample, so their coefficients are comparable.</li>
<li><strong>Nested models:</strong>
<span class="pill">M0</span> social housing only ·
<span class="pill">M1</span> + % 65+, % children, % minority, % one-person households, log density ·
<span class="pill">M2</span> + log income (+ % low income / poverty where available) ·
<span class="pill">M3</span> + district fixed effects (33 London boroughs, 96 Amsterdam wijken, 5 NYC boroughs).</li>
<li><strong>Estimation:</strong> population-weighted least squares, with all continuous variables z-scored within city.
Coefficients read as <em>SD change in the outcome per +1 SD social housing</em>.
The raw-unit version is percentage points of outcome per +10 pp social housing.</li>
<li><strong>Uncertainty:</strong> HC1 robust standard errors. District-clustered SEs are in the CSV as a check.</li>
<li><strong>Collinearity:</strong> every VIF in M2 is below 5 (table below).</li>
</ul>

<h3 id="rq1-results">3.2 Results</h3>
<figure><img src="data:image/png;base64,{fig}" alt="RQ1 coefficient of social-housing share on each health outcome across models M0 to M3 for London, Amsterdam and New York City, plus unweighted OLS and spatial error model estimates for M2.">
<figcaption>Figure 1. Social-housing coefficient (SD per SD, 95% CI) as controls are added, by outcome and city.
Hollow markers show the spatial check (§4). The source table is below.</figcaption></figure>
{table(coef_t, numeric_from=2, raw_html=True, caption="Table 1. Social-housing coefficient, SD per SD [95% CI, HC1]. Positive = more social housing goes with worse health.")}
<details><summary>Collinearity: VIF of M2 predictors (poor general health sample)</summary>{table(vif_t, raw_html=True)}</details>
</section>"""


def spatial_section() -> str:
    e = pd.read_csv(RES / "spatial" / "rq1_spatial_coefficients.csv")
    dg = pd.read_csv(RES / "spatial" / "rq1_spatial_diagnostics.csv")
    rows, drows = [], []
    for city in CITY_ORDER:
        for outcome, label in OUTCOME_LABEL.items():
            k8 = e[(e.city == city) & (e.outcome == outcome) & (e.model == "M2") & (e.k_neighbours == 8)].set_index("estimator")
            if k8.empty:
                continue
            k4 = e[(e.city == city) & (e.outcome == outcome) & (e.model == "M2") & (e.k_neighbours == 4)].set_index("estimator")
            sem = k8.loc["SEM"]
            rows.append({"City": city, "Outcome": label,
                         "OLS (unweighted)": num(k8.loc["OLS (unweighted)", "beta_std"]),
                         "Spatial error model": ci(sem.beta_std, sem.ci_low, sem.ci_high),
                         "λ": num(sem.spatial_param), "SEM, k = 4": num(k4.loc["SEM", "beta_std"]),
                         "Lag model direct": num(k8.loc["SLM direct impact", "beta_std"]),
                         "ρ": num(k8.loc["SLM direct impact", "spatial_param"])})
            for model in ["M2", "M3"]:
                r = dg[(dg.city == city) & (dg.outcome == outcome) & (dg.model == model) & (dg.k_neighbours == 8)]
                if r.empty:
                    continue
                r = r.iloc[0]
                best = min([("OLS", r.aic_ols), ("SEM", r.aic_sem), ("SLM", r.aic_slm)], key=lambda t: t[1])[0]
                drows.append({"City": city, "Outcome": label, "Model": model,
                              "Moran's I (OLS resid.)": num(r.ols_moran_i, 3),
                              "Robust LM lag": num(r.rlm_lag, 1), "Robust LM error": num(r.rlm_error, 1),
                              "λ": num(r.sem_lambda), "Moran's I (SEM resid.)": num(r.sem_resid_moran_i, 3),
                              "Lowest AIC": best})
    sp_t, dg_t = pd.DataFrame(rows), pd.DataFrame(drows)
    return f"""
<section id="spatial">
<h2>4. RQ1 — Spatial dependence</h2>
<h3 id="spatial-method">4.1 Method</h3>
<ul>
<li><strong>Spatial weights:</strong> each unit's 8 nearest centroids, row-standardised. Centroids are ONS MSOA 2021 centroids (London), CBS/PDOK 2022 buurt polygon centroids (Amsterdam) and Census Gazetteer tract internal points (NYC).</li>
<li><strong>Diagnostics:</strong> Moran's I of OLS residuals (999 permutations), plus LM and robust-LM tests for lag versus error dependence.</li>
<li><strong>Models:</strong> spatial error (SEM) and spatial lag (SLM), fitted by maximum likelihood with PySAL <code>spreg</code>.
For the lag model, direct and total impacts are reported instead of the raw coefficient.</li>
<li><strong>Weighting:</strong> <code>spreg</code>'s ML estimators can't take regression weights, so every spatial model is <strong>unweighted</strong>.
Compare it with the unweighted OLS column, not with Table 1.</li>
<li><strong>Sensitivity:</strong> SEM refitted with k = 4 neighbours.</li>
</ul>
<h3 id="spatial-results">4.2 Results</h3>
{table(sp_t, numeric_from=2, raw_html=True, caption="Table 2. Social-housing coefficient in M2 (SD per SD), unweighted. SEM 95% CI from ML standard errors.")}
{table(dg_t, numeric_from=3, caption="Table 3. Spatial diagnostics, k = 8.")}
<p class="note">Two sets of estimates should not be used.
<strong>Amsterdam M3 SEM</strong> is degenerate: λ hits the −1 boundary for two outcomes because 96 wijk effects for 360 buurten absorb the spatial structure.
<strong>Lag-model total impacts</strong> should not be read as effects: the diagnostics favour the error model, and a lag model with ρ around 0.8 inflates the totals.
Both are in <code>results/rq1/spatial/</code>.</p>
</section>"""


def rivm_section() -> str:
    t = pd.read_csv(RES / "rivm_check_tenure.csv")
    rows = []
    for (city, outcome), g in t.groupby(["city", "outcome"], sort=False):
        g = g.set_index("spec")
        a, b = g.loc["M2"], g.loc["M2 + owner-occupied %"]
        absorbed = "–" if abs(a.beta_social) < 0.05 else f"{num(100 * (1 - b.beta_social / a.beta_social), 0)}%"
        rows.append({"City": city + (" (direct)" if city == "London" else " (RIVM)"), "Outcome": OUTCOME_LABEL[outcome],
                     "M2": ci(a.beta_social, a.ci_low, a.ci_high),
                     "M2 + owner-occupied %": ci(b.beta_social, b.ci_low, b.ci_high),
                     "Absorbed": absorbed, "R² controls only": num(g.loc["Controls only (no social housing)", "r2"])})
    tt = pd.DataFrame(rows)
    return f"""
<section id="rivm">
<h2>5. RQ1 — Modelled-outcome check (RIVM)</h2>
<p class="q">Which inputs produce Amsterdam's health estimates, and can they test the Adjusted Hypothesis?</p>
<h3 id="rivm-model">5.1 How RIVM estimates buurt health</h3>
<ul>
<li><strong>Source:</strong> the CBS/RIVM table documentation (50120NED) and Viljanen, Meijerink, Zwakhals &amp; van de Kassteele (2022), <em>Int J Health Geographics</em> 21:4 (open access, PMC9169293).</li>
<li><strong>Method:</strong> since the 2022 release, RIVM uses <strong>XGBoost</strong>, replacing the 2017 STAR model cited in the plan. The earlier waves in the table are re-estimated the same way.</li>
<li><strong>Training data:</strong> Gezondheidsmonitor respondents (539,895 in 2020), anonymously linked to CBS registries.</li>
<li><strong>Prediction:</strong> every adult's health is predicted from registry features, then averaged per buurt.</li>
</ul>
<div class="tbl"><table><thead><tr><th>Level</th><th>Model features (HeMo)</th></tr></thead><tbody>
<tr><td>Individual</td><td>age, sex, ethnicity, marital status, highest education</td></tr>
<tr><td>Household</td><td>household type and size, <strong>income source</strong> (incl. disability and social-assistance benefits), <strong>home ownership</strong> (homeowner / rental without allowance / rental with housing allowance), income percentile, assets percentile</td></tr>
<tr><td>Location</td><td><strong>x/y coordinates of the home</strong>, address density</td></tr>
</tbody></table></div>
<p class="muted">The CBS text for the 2022 run lists the inputs more loosely ("age, sex, origin, household composition, education, income, <em>woningtype</em>"), so the exact 2022 feature set may differ slightly from the paper.</p>

<h3 id="rivm-implications">5.2 What that means</h3>
<ol>
<li><strong>Tenure is an input, but corporation housing is not.</strong> The model sees owner versus renter and housing-allowance receipt, which is concentrated in social rent.</li>
<li><strong>The estimates hold no information about the housing environment beyond composition and location.</strong>
Any association between social-housing share and RIVM health must come from one of two places:
resident features we don't control for (allowance, education, assets, benefit income, marital status), or the smooth location surface.
It cannot reflect a local effect of the housing itself.</li>
<li><strong>Our controls overlap with the model's inputs</strong>, so attenuation is partly mechanical. Controls alone explain R² 0.92 of RIVM poor health, against 0.66 for London's direct measure.</li>
<li><strong>The coordinate features explain the strong spatial autocorrelation</strong> (λ 0.48–0.91): the model smooths over space by design.</li>
</ol>

<h3 id="rivm-test">5.3 Empirical companion test</h3>
<p>Add the owner-occupied share, the closest observable to the model's tenure feature, to M2. Same sample, weights and z-scoring as Table 1.</p>
{table(tt, numeric_from=2, raw_html=True, caption="Table 4. Social-housing coefficient (SD per SD [95% CI]) before and after adding owner-occupied share.")}
<p>Owner-occupancy absorbs more in Amsterdam (17–46%) than in London (10%), consistent with a tenure term in the RIVM model.
It doesn't remove the association, as expected: the model's allowance, education, assets and benefit-income features are richer than any buurt-level control we have.</p>
<p class="note"><strong>Conclusion:</strong> Amsterdam's adjusted association (~0.3 SD) should be read as resident <em>composition</em>, not as evidence about the housing.
PLACES (NYC) has the same limitation: it is built from age, sex, race/ethnicity, education and county poverty, so a near-null adjusted association is expected by construction.
<strong>London is the only city whose adjusted association can include a genuine local signal.</strong>
Amsterdam and NYC still support the raw comparisons. Full note: <code>results/rq1/rivm_predictor_check.md</code>.
NYC is tested against direct survey data in §6.</p>
</section>"""


def chs_section() -> str:
    c = pd.read_csv(RES / "chs" / "chs_vs_places_coefficients.csv")
    a = pd.read_csv(RES / "chs" / "chs_vs_places_agreement.csv")
    src = {"CHS (direct survey)": "CHS (direct)", "PLACES (model-based)": "PLACES (model)",
           "Difference CHS - PLACES (bootstrap)": "Difference (bootstrap)"}
    rows = []
    for (outcome, spec), g in c.groupby(["outcome", "spec"], sort=False):
        if spec == "M2-full":
            continue
        g = g.set_index("source")
        r = {"Outcome": outcome, "Model": spec}
        for k, lab in src.items():
            r[lab] = ci(g.loc[k, "beta_std"], g.loc[k, "ci_low"], g.loc[k, "ci_high"])
        r["R² CHS"] = num(g.loc["CHS (direct survey)", "r2"])
        r["R² PLACES"] = num(g.loc["PLACES (model-based)", "r2"])
        rows.append(r)
    ct = pd.DataFrame(rows)
    at = pd.DataFrame({"Outcome": a.outcome, "r (CHS, PLACES)": a.pearson_r_chs_places.map(num),
                       "CHS mean %": a.chs_mean.map(lambda v: num(v, 1)),
                       "PLACES mean %": a.places_mean.map(lambda v: num(v, 1)),
                       "CHS small-number flags": a.chs_small_number_flags})
    return f"""
<section id="chs">
<h2>6. RQ1 — Direct-survey check (NYC Community Health Survey)</h2>
<p class="q">Is NYC's near-null adjusted association real, or an artefact of PLACES estimating tract health from demographics?</p>
<h3 id="chs-method">6.1 Method</h3>
<ul>
<li><strong>CHS:</strong> the NYC Health Department's weighted telephone survey. It publishes direct estimates for the 42 United Hospital Fund (UHF42) neighbourhoods (NYC Environment &amp; Health Data Portal).</li>
<li><strong>Crosswalk:</strong> every 2020 tract is assigned to a UHF42 area by its Census internal point (point-in-polygon; 27 of 2,327 by nearest polygon).
Public-housing units ÷ ACS housing units and population-weighted controls are then aggregated to UHF42, along with PLACES.</li>
<li><strong>Models:</strong> the same models are fitted to the CHS and the PLACES outcome on <strong>identical areas and specifications</strong>.
M0 is social housing only. M2-lite adds log income, % poverty, % 65+ and % minority. M2-full (all seven controls) is in the CSV.
Population-weighted, z-scored within the 42 areas, HC3 SEs. The CHS − PLACES difference has an interval from 2,000 bootstrap resamples.</li>
<li><strong>Outcome pairs:</strong>
<ul>
<li>Poor health: 100 − % excellent / very good / good (CHS 2022) vs fair/poor.</li>
<li>Obesity: BMI ≥ 30.</li>
<li>Inactivity: no exercise in the past 30 days vs no leisure-time activity.</li>
<li>Mental health*: current depression (PHQ-8, CHS 2021–22) vs frequent mental distress. *Different constructs, so compare patterns only.</li>
</ul></li>
</ul>
<h3 id="chs-results">6.2 Results</h3>
{table(at, numeric_from=1, caption="Table 5. Agreement between CHS and PLACES across the 42 UHF areas.")}
{table(ct, numeric_from=2, raw_html=True, caption="Table 6. Social-housing coefficient (SD per SD [95% CI]) with the direct-survey vs model-based outcome; R² of the full model.")}
<ol>
<li><strong>The NYC null is not just a PLACES artefact.</strong> The directly surveyed outcomes also show no adjusted association: every CHS M2 coefficient is between −0.07 and +0.11, and every CI spans zero.
For general health, the CHS upper bound (+0.20) <strong>rules out a London-sized association</strong> (0.55) at this scale.</li>
<li><strong>PLACES is close to a deterministic function of demographics.</strong> M2-lite explains 86–95% of PLACES variation in poor health, inactivity and mental health, against 23–61% for CHS. This matches the RIVM finding for Amsterdam.</li>
<li><strong>PLACES may exaggerate the raw gradient.</strong> M0 is larger with PLACES than with CHS for poor health (0.36 vs 0.19), inactivity and mental health. The intervals are wide, but the direction is consistent.</li>
</ol>
<p class="note"><strong>Limits:</strong>
42 areas give wide intervals (absence of evidence is not evidence of absence, except where a value is excluded).
UHFs average ~205,000 residents and dilute public housing (median share 2.0%, max 23.1%); PLACES itself gives −0.11 at UHF scale against +0.03 at tract scale.
CHS has sampling noise, with 4–12 areas flagged as small numbers.
Full note: <code>results/rq1/chs/README.md</code>.</p>
</section>"""


def ggd_section() -> str:
    base = RES / "ggd_amsterdam"
    c = pd.read_csv(base / "ggd_vs_rivm_coefficients.csv")
    a = pd.read_csv(base / "ggd_vs_rivm_agreement.csv")
    src = {"GGD (direct survey)": "GGD (direct)", "RIVM (model-based)": "RIVM (model)",
           "Difference GGD - RIVM (bootstrap)": "Difference (bootstrap)"}
    rows = []
    for (outcome, spec), g in c.groupby(["outcome", "spec"], sort=False):
        g = g.set_index("source")
        r = {"Outcome": outcome, "Model": spec}
        for k, lab in src.items():
            r[lab] = ci(g.loc[k, "beta_std"], g.loc[k, "ci_low"], g.loc[k, "ci_high"])
        r["R² GGD"] = num(g.loc["GGD (direct survey)", "r2"])
        r["R² RIVM"] = num(g.loc["RIVM (model-based)", "r2"])
        rows.append(r)
    ct = pd.DataFrame(rows)
    at = pd.DataFrame({"Outcome": a.outcome, "r (GGD, RIVM)": a.pearson_r.map(num),
                       "Mean |diff| (pp)": a.mean_abs_diff_pp.map(lambda v: num(v, 1)),
                       "Max |diff| (pp)": a.max_abs_diff_pp.map(lambda v: num(v, 1)),
                       "Within 0.5 pp": a["share_identical_within_0.5pp"].map(lambda v: f"{num(100 * v, 0)}%")})
    return f"""
<section id="ggd">
<h2>7. RQ1 — Direct-survey check (GGD Amsterdam)</h2>
<p class="q">Do directly surveyed GGD Amsterdam figures tell a different story from RIVM's model estimates?</p>
<h3 id="ggd-method">7.1 Source and method</h3>
<ul>
<li><strong>Search:</strong> the national direct tables (CBS 85563NED, RIVM 50119NED) stop at municipality level.
The City of Amsterdam's <strong>Basisbestand Gebieden Amsterdam (BBGA)</strong> publishes GGD Amsterdam Gezondheidsmonitor 2022 figures for the GGW-gebieden.
Its definitions say only the <em>wijk/buurt</em> figures are RIVM estimates.</li>
<li><strong>Independence verified:</strong> each gebied's GGD figure was compared with the population-weighted average of the RIVM buurt estimates in that gebied (Table 7).
They differ by several points on average, so they are GGD's own survey estimates, not RIVM aggregates.</li>
<li><strong>Areas:</strong> CBS-2022 buurten are assigned to gebieden by point-in-polygon, reproducing the official gebied populations to within 2%.
Three gebieden are dropped: Weesp (outside the 2022 boundaries) and two tiny gebieden with no GGD estimate. That leaves <strong>n = 22</strong> (877,000 residents).</li>
<li><strong>Outcome definitions are identical in both sources</strong> (adults 18+, 2022). Overweight here means BMI ≥ 25, including obesity.</li>
<li><strong>Models:</strong> M0, and M2-lite (+ log income, % low-income households, % 65+, % non-Western).
Population-weighted, z-scored, HC3 SEs, with a bootstrap (2,000) for the GGD − RIVM difference.</li>
</ul>
<h3 id="ggd-results">7.2 Results</h3>
{table(at, numeric_from=1, caption="Table 7. GGD gebied figures vs population-weighted RIVM buurt estimates (independence check).")}
{table(ct, numeric_from=2, raw_html=True, caption="Table 8. Social-housing coefficient (SD per SD [95% CI]), direct survey vs model-based outcome, 22 gebieden.")}
<ol>
<li><strong>The raw association holds in direct data:</strong> +0.56 to +0.69 SD on all four outcomes.</li>
<li><strong>RIVM overstates the raw gradient.</strong> For poor health it is 0.24 SD steeper than the direct survey [−0.52, −0.04], and overweight is steeper too.
This is the same pattern as PLACES vs CHS in NYC (§6).</li>
<li><strong>The adjusted direct estimates are −0.38 to +0.06, but very imprecise</strong> (intervals of about ±0.7 SD with 22 areas).
They neither confirm a null nor rule out a London-sized association.</li>
<li><strong>RIVM is again close to a deterministic function of the controls</strong> (R² 0.91–0.97, against 0.64–0.81 for GGD).</li>
</ol>
<p class="note"><strong>Decision:</strong> Amsterdam contributes <strong>raw patterns</strong> (confirmed by direct data) and context for RQ3.
Its <strong>adjusted</strong> result is reported as <strong>inconclusive</strong>: composition-driven at buurt level, and too imprecise at gebied level.
Full note: <code>results/rq1/ggd_amsterdam/README.md</code>.</p>
</section>"""


def london_section() -> str:
    base = RES / "london_robustness"
    r = pd.read_csv(base / "london_robustness.csv")
    keep = r[~r.spec.isin(["Fair/bad/very bad health, M0", "Borough level (n=33), M0", "2011 Census, M0"])]
    lbl = lambda s: s.replace(" (M2)", "").replace("(baseline)", "(baseline: demographics + income)")
    tt = pd.DataFrame({"Check": keep.check, "Specification": keep.spec.map(lbl), "n": keep.n,
                       "β (SD per SD)": [ci(a, b, c) for a, b, c in zip(keep.beta_std, keep.ci_low, keep.ci_high)],
                       "pp per +10 pp": keep.pp_per_10pp.map(num)})
    fig = base64.b64encode((base / "fig_london_robustness.png").read_bytes()).decode()
    return f"""
<section id="london">
<h2>8. RQ1 — London robustness checks</h2>
<p class="q">London is the strongest evidence: a direct outcome and a persistent adjusted association. Does it survive stress-testing?</p>
<h3 id="london-method">8.1 Checks</h3>
<p>Each check changes <strong>one thing</strong> relative to the population-weighted M2 baseline (2021 MSOAs, % bad/very bad health):</p>
<ul>
<li><strong>Exposure:</strong> council-only and housing-association-only renting.</li>
<li><strong>Estimation:</strong> unweighted; drop the top 1% by Cook's distance.</li>
<li><strong>Controls:</strong>
<ul>
<li>detailed age bands;</li>
<li>Census 2021 education and occupation class (no health content);</li>
<li>IMD 2019 income deprivation (LSOA → MSOA by the ONS naming convention; employment and health domains left out as circular);</li>
<li>everything together plus borough fixed effects.</li>
</ul></li>
<li><strong>Outcome:</strong> fair, bad or very bad health.</li>
<li><strong>Scale and year:</strong> 33 boroughs; the 2011 Census (pre-COVID).</li>
</ul>
<h3 id="london-results">8.2 Results</h3>
<figure><img src="data:image/png;base64,{fig}" alt="Forest plot of the London social-housing coefficient across robustness checks; all intervals exclude zero, most estimates lie between 0.4 and 0.6.">
<figcaption>Figure 2. London social-housing coefficient across robustness checks. Table below.</figcaption></figure>
{table(tt, numeric_from=2, raw_html=True, caption="Table 9. London robustness checks (2021 MSOAs unless noted).")}
<ol>
<li><strong>The association survives every check:</strong> all intervals exclude zero.
Weighting, outliers, detailed age, borough effects and year leave it at 0.43–0.57 SD.</li>
<li><strong>It is not a COVID artefact</strong> (2011: 0.43), and <strong>not specific to "bad" health</strong> (fair or worse: 0.39 SD, +0.69 pp per +10 pp).</li>
<li><strong>Council and housing-association renting look alike per household:</strong> +0.36 vs +0.31 pp per +10 pp (both +0.42 when entered jointly).
There's no sign that council estates in particular drive the association, which is relevant to RQ3.</li>
<li><strong>Socio-economic controls explain part of it.</strong>
<ul>
<li>Education and occupation class: −16% (→ 0.46).</li>
<li>IMD income deprivation: −60% (→ 0.22). This partly over-controls: it counts benefit recipients, including the disability-related ESA, and correlates 0.86 with the exposure. Treat it as a conservative lower bound.</li>
</ul></li>
</ol>
<p class="note"><strong>Bottom line:</strong> London's best adjusted estimate is about <strong>0.45–0.55 SD</strong>, roughly +0.35–0.45 pp bad/very bad health per +10 pp social renting, against a median of ~4%.
The conservative lower bound is about 0.2 SD.
Selection by need, including disability priority in allocation, remains the leading explanation: this is not evidence of a health effect of the housing.
Full note: <code>results/rq1/london_robustness/README.md</code>.</p>
</section>"""


def rq2_section() -> str:
    base = ROOT / "results" / "rq2" / "london"
    r = pd.read_csv(base / "rq2_london_coefficients.csv")
    c = pd.read_csv(base / "london_changes_2011_2021.csv")
    vlab = {"d_share": "Δ share", "d_stock": "Δ share: stock change", "d_dilution": "Δ share: dilution"}
    tt = pd.DataFrame({"Model": r.model, "Variable": r.variable.map(vlab),
                       "β (pp per pp)": [ci(a, b, d, 3) for a, b, d in zip(r.beta_pp_per_pp, r.ci_low, r.ci_high)],
                       "SD-scaled": r.beta_std.map(num), "R²": r.r2.map(num)})
    fig = base64.b64encode((base / "fig_rq2_london.png").read_bytes()).decode()
    return f"""
<section id="rq2">
<h2>9. RQ2 — Change over time (London 2011 → 2021)</h2>
<p class="q">In neighbourhoods where the social-housing share changed, did health change differently? (H2 expected small or null.)</p>
<h3 id="rq2-method">9.1 Method</h3>
<ul>
<li><strong>Units:</strong> {len(c)} harmonised MSOA units (split/merged MSOAs combined via the ONS exact-fit lookup), so each unit covers the same place in both censuses.</li>
<li><strong>First differences:</strong> each unit is compared with itself, which removes stable unmeasured neighbourhood differences: built form, estate design, reputation, long-run deprivation.</li>
<li><strong>Estimation:</strong> population-weighted (2011), HC1, borough-clustered SEs as a check.</li>
<li><strong>Models:</strong>
<ul>
<li>FD0: change in share only.</li>
<li>FD1: + changes in age structure, minority share, household type and density.</li>
<li><strong>FD2</strong> (main): + change in log income.</li>
<li>FD3: + borough trends.</li>
<li>FD2 + 2011 levels.</li>
</ul></li>
<li><strong>Decomposition:</strong> the change in share is split exactly into <em>stock change</em> (social homes gained or lost) and <em>dilution</em> (all households growing or shrinking).</li>
<li><strong>What changed:</strong> London's share fell from 24.1% to 23.1%, with stock flat. Per-unit change has an SD of 2.9 pp; 81 units lost more than 5 points and 7 gained that much.</li>
</ul>
<h3 id="rq2-results">9.2 Results</h3>
<figure><img src="data:image/png;base64,{fig}" alt="Two scatterplots of change in social-renting share against change in poor health for 982 London neighbourhoods, raw (slope 0.084) and after removing demographic and income changes (slope 0.039).">
<figcaption>Figure 3. Change in social-renting share vs change in % bad/very bad health, 2011→2021. Left: raw. Right: partial-regression view of FD2.</figcaption></figure>
{table(tt, numeric_from=2, raw_html=True, caption="Table 10. First-difference estimates: percentage points of poor health per +1 pp change in social-renting share [95% CI].")}
<ol>
<li><strong>Not null, but small:</strong> about +0.4 pp poor health per +10 pp share (FD2 +0.039 per pp). Given typical changes of a few points, the implied health differences are around 0.1 pp.</li>
<li><strong>Change matches the cross-section almost exactly:</strong> +0.39 pp per 10 pp, against +0.42 (2021) and +0.36 (2011) cross-sectionally.
So stable neighbourhood characteristics such as estate design or long-standing reputation do <em>not</em> explain London's association.</li>
<li><strong>Losing social homes and gaining other households give the same coefficient</strong> (+0.039 vs +0.038).
Both change <em>who lives there</em> in the same direction, so the pattern fits compositional change better than a housing effect.</li>
<li><strong>Robust:</strong> to borough trends, 2011 levels, weighting and spatial dependence (+0.039 to +0.055).
FD2 residual Moran's I is 0.16; a spatial error model removes it and gives +0.046.</li>
</ol>
<p class="note"><strong>Limits:</strong>
First differences don't remove <em>time-varying</em> composition: when social homes are sold or estates regenerated, residents change.
The 2021 Census was taken during COVID-19 (a common shift is absorbed by the intercept, a differential one isn't).
The two income measures differ in method.
Council vs housing association is not separated because of 2011–2021 stock transfers.
Full note: <code>results/rq2/london/README.md</code>.</p>
</section>"""


def rq3_section() -> str:
    base = ROOT / "results" / "rq3"
    dsc = pd.read_csv(base / "rq3_concentration_by_city.csv").set_index("city").reindex(CITY_ORDER)
    dt = pd.DataFrame({
        "City": dsc.index,
        "Global Moran's I": dsc.global_morans_i.map(num),
        "% of social stock in concentrated clusters": dsc.pct_social_stock_in_high_high.map(lambda v: f"{num(v, 0)}%"),
        "Concentrated units": dsc.high_high_units, "Dispersed high-share outliers": dsc.high_low_units,
        "Dissimilarity index": dsc.dissimilarity_index.map(num),
        "Median share where present": dsc.median_share_where_any.map(lambda v: f"{num(v, 1)}%")})
    r = pd.read_csv(base / "rq3_coefficients.csv")
    lr = r[(r.city == "London")]
    term = {"social_housing_pct": "Own share", "nbr_share": "Neighbours' share",
            "social_housing_pct x nbr_share": "Own × neighbours'", "social_housing_pct x social_housing_pct": "Own share²",
            "concentrated": "In concentrated cluster", "social_housing_pct x concentrated": "Own × concentrated"}
    lt = pd.DataFrame({"Model": lr.model, "Term": lr.term.map(term), "n": lr.n,
                       "β (SD per SD)": [ci(a, b, c) for a, b, c in zip(lr.beta, lr.ci_low, lr.ci_high)]})
    fig = base64.b64encode((base / "fig_rq3_concentration_maps.png").read_bytes()).decode()
    return f"""
<section id="rq3">
<h2>10. RQ3 — Concentrated vs dispersed social housing</h2>
<p class="q">Is the association more favourable where social housing is dispersed than where it is spatially concentrated? (H3; the cycling moderator remains a stretch goal.)</p>
<h3 id="rq3-desc">10.1 How concentrated is social housing?</h3>
<figure><img src="data:image/png;base64,{fig}" alt="Three dot maps of London, Amsterdam and New York City neighbourhoods coloured by Local Moran's I class of social-housing share; London shows large inner-city concentrated clusters, Amsterdam scattered smaller clusters, and NYC a few tight clusters.">
<figcaption>Figure 4. Local Moran's I classes of the social-housing share (8 nearest neighbours, p &lt; 0.05). Orange = concentrated (high-high); blue = dispersed high-share outliers (high-low).</figcaption></figure>
{table(dt, numeric_from=1, caption="Table 11. Spatial concentration of social housing by city.")}
<ul>
<li><strong>Amsterdam's corporation housing is the least spatially clustered</strong> (Moran's I 0.27; 22% of stock in concentrated clusters). <strong>NYC's public housing is the most concentrated</strong> (44% of stock in concentrated clusters; dissimilarity 0.92).
This matches the housing models in §1.</li>
<li>Amsterdam's higher dissimilarity than London (0.42 vs 0.35) is a unit-size effect: buurten are about a quarter the size of MSOAs. The clustering measures are the fairer comparison.</li>
</ul>
<h3 id="rq3-models">10.2 Does concentration change the association?</h3>
<p><strong>London</strong> is the main test (direct outcome). All models add the M2 controls; population-weighted, within-city z-scores, HC1.
NYC results (PLACES, model-based) are in <code>results/rq3/rq3_coefficients.csv</code>. Amsterdam is descriptive only (§5, §7).</p>
{table(lt, numeric_from=3, raw_html=True, caption="Table 12. London: own share, neighbours' share and concentration (% bad/very bad health).")}
<ol>
<li><strong>H3 is not supported in London.</strong> Neighbours' social share adds nothing once own share is known (≈ 0.03).
Among high-share MSOAs, concentrated and dispersed ones have the same adjusted health (−0.03 ± 0.26).</li>
<li><strong>If anything, the opposite</strong>: own share is associated less steeply where neighbours also have a lot of social housing (interaction −0.12).
But this shrinks to −0.08 and loses significance with a quadratic term, so it may just be the curve flattening at high shares.
Read it as "no evidence of a concentration penalty", not "concentration is protective".</li>
<li><strong>NYC</strong> shows no consistent pattern in the model-based outcomes, as expected from §6.</li>
</ol>
<p class="note"><strong>Limits:</strong>
MSOAs (~8,800 people) are larger than many estates, so concentration <em>within</em> an MSOA is invisible; finer LSOA data would be needed for an estate-scale test.
The neighbour definition and LISA cut-off are conventional choices; the SLX results don't depend on the cut-off.
Full note: <code>results/rq3/README.md</code>.</p>
</section>"""


ANALYSIS = """
<section id="analysis">
<h2>11. Analysis (first pass)</h2>
<p class="muted">Hand-written interpretation of the tables above. Revise it when the results change.</p>

<h3 id="an-hyp">11.1 Against the hypotheses</h3>
<div class="tbl"><table>
<thead><tr><th>Hypothesis</th><th>Verdict so far</th><th>Evidence</th></tr></thead>
<tbody>
<tr><td><strong>Raw:</strong> more social housing → worse health on every indicator, in all three cities</td>
<td><span class="tag ok">Supported</span></td>
<td>All M0 coefficients are positive and their CIs exclude zero: 0.25–0.93 SD across 9 city-outcome pairs.</td></tr>
<tr><td><strong>Adjusted:</strong> after income and demographics, the association shrinks to null or slightly favourable</td>
<td><span class="tag mixed">Mixed</span></td>
<td><strong>NYC:</strong> fits best. It shrinks by 93–108% to ~0.03 (weighted; obesity turns slightly negative) or 0.04–0.06 (spatial error model): small, but above zero. <strong>Confirmed by the direct CHS survey</strong> at UHF level (adjusted −0.07 to +0.11; a London-sized association in general health is ruled out, §6).<br>
<strong>Amsterdam:</strong> shrinks by 62–95% but stays unfavourable for general health (0.35), obesity (0.20–0.29) and mental health (0.18–0.20). Inactivity is near zero and fragile.<br>
<strong>London:</strong> shrinks by only 22%, to 0.55 SD, and <strong>survives every robustness check</strong> (0.43–0.57 in most; conservative lower bound ~0.2 with IMD income deprivation, §8).<br>
Not falsified by the plan's own criterion, which needs a persistent association in <em>all three</em> cities.
<strong>However, the cities test this hypothesis unequally.</strong>
London (direct measure) and NYC (CHS cross-check, §6) can. Amsterdam is <strong>inconclusive</strong>: its RIVM estimate describes composition (§5), and the direct GGD gebied data lean towards null but are too imprecise to decide (§7).</td></tr>
<tr><td><strong>H2:</strong> changes in social-housing share are only weakly associated with changes in health</td><td><span class="tag mixed">Partly supported</span></td>
<td><strong>London:</strong> small in absolute terms (~0.4 pp poor health per 10 pp share, typical changes ~0.1 pp) but clearly non-zero, and the same size as the cross-section. Losing social homes and dilution by other households give equal coefficients, which points to compositional change (§9). Amsterdam and NYC are not tested: their change data are composition-only or lack a consistent exposure.</td></tr>
<tr><td><strong>H3:</strong> the association is more favourable where social housing is dispersed than where it is concentrated; Amsterdam most favourable</td><td><span class="tag mixed">Not supported (London); untestable elsewhere</span></td>
<td><strong>London:</strong> no concentration penalty. Neighbours' share adds nothing, and concentrated vs dispersed high-share MSOAs don't differ (§10). <strong>Amsterdam</strong> is indeed the most dispersed, but its outcomes can't test the health side. <strong>NYC</strong> has no consistent pattern in model-based outcomes. The cycling moderator is not tested (stretch).</td></tr>
</tbody></table></div>

<h3 id="an-findings">11.2 What stands out</h3>
<ol>
<li><strong>The cities don't line up the same way raw and adjusted.</strong> Raw: Amsterdam (0.93) &gt; London (0.70) &gt; NYC (0.40).
Adjusted (M2): London (0.55) &gt; Amsterdam (0.35) &gt; NYC (0.03).
Comparing the cities' raw associations alone would be misleading.</li>
<li><strong>London's association grows at M1 (0.70 → 0.84) before falling.</strong> Social-housing MSOAs in London are younger and more ethnically diverse.
Those groups report better health, so controlling for them uncovers more of the gap (a suppression effect).
In absolute terms: about +0.4 pp in bad/very bad health per +10 pp social renting, where the median MSOA is ~4%.</li>
<li><strong>The city with the direct health measure shows the most persistent association.</strong>
London's outcome is a full census count, while Amsterdam's and NYC's are small-area model estimates.
RIVM and PLACES estimate health <em>from</em> demographics, income and (for RIVM) tenure, so adjusting for those variables shrinks the association mechanically.
The R² values show this: up to 0.88 in NYC and 0.93–0.98 in Amsterdam, against 0.78 in London.
The RIVM check (§5) confirms the mechanism for Amsterdam.
For NYC, the direct CHS survey (§6) agrees there is no adjusted association.
So the London/NYC contrast looks real, not a measurement artefact. Amsterdam's adjusted result is inconclusive (§7).</li>
<li><strong>In London, council and housing-association renting look alike per household</strong> (+0.36 vs +0.31 pp poor health per +10 pp, §8).
There's no sign that older council estates in particular drive the association. That's a useful prior for RQ3's concentration analysis.</li>
<li><strong>London's within-neighbourhood change gives the same association as the cross-section</strong> (+0.39 vs +0.42 pp per 10 pp, §9).
Fixed place characteristics don't explain it. Changes in share move health in step with changes in who lives there, consistent with selection and residualisation rather than a housing effect.</li>
<li><strong>Surrounding concentration doesn't matter in London</strong> (§10): health tracks the neighbourhood's own share, not its neighbours'. Together with RQ2, this argues against a neighbourhood-level "concentrated poverty" health effect at MSOA scale, and for selection of residents.</li>
<li><strong>Model-based small-area estimates exaggerate the raw social-housing gradient, in both cities that use them.</strong>
Compared with direct surveys on identical areas: RIVM 0.85 vs GGD 0.61 for poor health in Amsterdam (difference excludes 0), and PLACES 0.36 vs CHS 0.19 in NYC.
A likely mechanism: the models impute health from the same characteristics that sort people into social housing.
This is a methodological finding in its own right for cross-city housing–health comparisons.</li>
<li><strong>Spatial dependence is real, but it doesn't drive the results.</strong>
Residual Moran's I is 0.15–0.74, and the error model fits best everywhere.
Once that is modelled, the social-housing coefficients stay the same or rise slightly. The city ordering holds.</li>
<li><strong>Adding districts (M3) changes little</strong> in London and NYC.
The association is not just a contrast between boroughs: it holds within them.</li>
</ol>

<h3 id="an-caveats">11.3 Caveats to carry forward</h3>
<ul>
<li><strong>Ecological:</strong> every statement is about neighbourhoods, not residents.</li>
<li><strong>Selection and reverse causation:</strong> social housing is allocated by need (UK allocation prioritises disability). The adjusted associations are not effects of the housing.</li>
<li><strong>London's deprivation control:</strong> the baseline uses only modelled mean income.
Adding Census education and occupation class reduces the association by 16%. The IMD income domain reduces it by 60%, but partly over-controls (§8).
Residual confounding by deprivation can't be ruled out.</li>
<li><strong>Definitions differ by country:</strong> social, public and corporation housing; income; and minority are not the same constructs. Compare standardised within-city associations only.</li>
<li><strong>COVID-19:</strong> London's 2021 Census and Amsterdam's 2022 survey were taken during or just after the pandemic.</li>
<li><strong>Amsterdam M3</strong> is nearly saturated (96 wijk effects for 360 buurten). Treat M2 as Amsterdam's main adjusted estimate.</li>
<li><strong>Amsterdam RQ2:</strong> 2016→2022 changes in RIVM health also come only from changes in resident composition and the model (both waves re-estimated with the same XGBoost approach). Treat them as compositional, like the cross-section.</li>
</ul>
</section>

<section id="next">
<h2>12. Next steps</h2>
<div class="tbl"><table>
<thead><tr><th>Priority</th><th>Task</th><th>Why</th></tr></thead>
<tbody>
<tr><td>1</td><td>Write the final report around evidence quality per city: London (direct, persistent, selection-consistent), NYC (direct-survey-supported null), Amsterdam (raw patterns only). <span class="muted">RQ1–RQ3 first passes done.</span></td><td>All three research questions now have results</td></tr>
<tr><td>2</td><td>Optional: RQ3 at estate scale (London LSOAs) and the Amsterdam cycling moderator (stretch)</td><td>MSOAs are coarser than estates</td></tr>
<tr><td>3</td><td>RQ2 extension (optional): link changes to known events (estate regeneration schemes, Right to Buy sales by borough)</td><td>Would separate housing-stock events from general population churn</td></tr>
<tr><td>4</td><td>Remaining sensitivity checks: NYC vouchers / all-HUD exposure</td><td>Robustness of the comparison</td></tr>
<tr><td>5</td><td>London borough indicators (Fingertips); Amsterdam cycling network (stretch)</td><td>Context and the RQ3 moderator</td></tr>
</tbody></table></div>
</section>"""


def code_section() -> str:
    blocks = "".join(code_block(ROOT / "scripts" / name, blurb) for name, blurb in SCRIPTS)
    pkgs = ["pandas", "numpy", "statsmodels", "libpysal", "spreg", "esda", "shapely", "matplotlib", "openpyxl", "requests"]
    vers = " · ".join(f"{p} {version(p)}" for p in pkgs)
    return f"""
<section id="code">
<h2>13. Code &amp; reproduction</h2>
<p>Run these from the project root. Each step reads only the outputs of the steps before it.</p>
<pre class="cmd"><code>pip install pandas numpy statsmodels libpysal spreg esda shapely matplotlib openpyxl requests
python scripts/fetch_acs_nyc.py        # optional: re-download ACS (streams ~650 MB, keeps ~1.5 MB)
python scripts/build_dataset.py        # data/raw  → data/processed (spreadsheet + crosswalk)
python scripts/rq1_regressions.py      # → results/rq1/*.csv, full regression tables
python scripts/rq1_spatial.py          # → results/rq1/spatial/*.csv   (several minutes)
python scripts/rq1_figure.py           # → results/rq1/fig_rq1_attenuation.png/.svg
python scripts/rivm_check.py           # → results/rq1/rivm_check_tenure.csv
python scripts/chs_crosscheck.py       # → results/rq1/chs/*.csv
python scripts/ggd_amsterdam_crosscheck.py  # → results/rq1/ggd_amsterdam/*.csv
python scripts/london_robustness.py    # → results/rq1/london_robustness/*.csv
python scripts/london_robustness_figure.py
python scripts/rq2_london.py           # → results/rq2/london/*.csv
python scripts/rq2_london_figure.py
python scripts/rq3_concentration.py    # → results/rq3/*.csv  (a few minutes)
python scripts/rq3_figure.py
python scripts/build_documentation.py  # → documentation.html</code></pre>
<p class="muted">Environment: Python {platform.python_version()} · {vers}</p>
<p>Output files: <code>data/processed/housing_health_combined.xlsx</code>,
<code>results/rq1/rq1_coefficients.csv</code>, <code>rq1_model_fit.csv</code>, <code>rq1_vif_M2_poor_health.csv</code>,
<code>rq1_samples.csv</code>, <code>rq1_full_tables.txt</code> (full regression output, appendix),
<code>results/rq1/spatial/rq1_spatial_coefficients.csv</code> and <code>rq1_spatial_diagnostics.csv</code>.</p>
<h3 id="code-src">Source</h3>
{blocks}
</section>"""


CSS = """
:root{--bg:#fcfcfb;--panel:#f4f3f0;--ink:#0b0b0b;--ink2:#52514e;--muted:#7a7974;--line:#e3e2de;--accent:#2a78d6;
--ok:#0b7a3e;--okbg:#e3f3e9;--mx:#8a5a00;--mxbg:#fbefd6;--td:#52514e;--tdbg:#ecebe7;--code:#f1f0ec}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a19;--panel:#222220;--ink:#f0efec;--ink2:#c3c2b7;--muted:#9a998f;--line:#34332f;
--accent:#5b9eea;--ok:#7fd3a0;--okbg:#1f3328;--mx:#f0c170;--mxbg:#3a2f18;--td:#c3c2b7;--tdbg:#2c2b28;--code:#262523}
figure img{background:#fcfcfb;border-radius:6px}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.layout{display:grid;grid-template-columns:250px minmax(0,1fr);max-width:1400px;margin:0 auto}
nav{position:sticky;top:0;height:100vh;overflow:auto;padding:28px 18px;border-right:1px solid var(--line);font-size:13.5px}
nav a{display:block;color:var(--ink2);text-decoration:none;padding:3px 8px;border-radius:5px}
nav a:hover{background:var(--panel);color:var(--ink)}
nav a.sub{padding-left:20px;font-size:12.5px;color:var(--muted)}
nav .title{font-weight:600;color:var(--ink);margin:0 8px 14px;font-size:14px}
main{padding:36px 48px 80px;min-width:0}
header h1{font-size:28px;line-height:1.25;margin:0 0 6px}
header .meta{color:var(--muted);font-size:13.5px}
h2{font-size:21px;margin:48px 0 10px;padding-top:12px;border-top:1px solid var(--line)}
h3{font-size:16px;margin:28px 0 8px}
p,li{max-width:80ch}
a{color:var(--accent)}
code{font:12.5px/1.5 ui-monospace,"Cascadia Code",Consolas,monospace;background:var(--code);padding:1px 5px;border-radius:4px}
pre{background:var(--code);border:1px solid var(--line);border-radius:8px;padding:14px 16px;overflow:auto;max-height:640px}
pre code{background:none;padding:0;font-size:12.5px}
.tbl{overflow-x:auto;margin:14px 0 18px;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:13px}
caption{caption-side:top;text-align:left;padding:10px 12px 4px;color:var(--ink2);font-size:13px}
th,td{padding:7px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:var(--panel);font-weight:600;color:var(--ink2);white-space:nowrap}
tbody tr:last-child td{border-bottom:0}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.ci{color:var(--muted);font-size:11.5px}
figure{margin:18px 0}
figure img{width:100%;max-width:1100px;height:auto;display:block}
figcaption{color:var(--ink2);font-size:13px;margin-top:6px;max-width:100ch}
details{margin:12px 0}
details>summary{cursor:pointer;color:var(--ink2)}
details.code{border:1px solid var(--line);border-radius:8px;padding:8px 12px}
details.code pre{margin:10px 0 4px}
.muted{color:var(--muted)}
.q{border-left:3px solid var(--accent);padding:4px 14px;color:var(--ink2);font-style:italic}
.note{background:var(--panel);border-radius:8px;padding:10px 14px;font-size:14px}
.pill{display:inline-block;font:600 11.5px/1.6 ui-monospace,Consolas,monospace;background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:0 5px}
.tag{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:1px 10px;white-space:nowrap}
.tag.ok{color:var(--ok);background:var(--okbg)}.tag.mixed{color:var(--mx);background:var(--mxbg)}.tag.todo{color:var(--td);background:var(--tdbg)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:18px 0}
.card{background:var(--panel);border-radius:10px;padding:14px 16px}
.card .k{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.card .v{font-size:22px;font-weight:600;font-variant-numeric:tabular-nums}
.card .s{font-size:12.5px;color:var(--ink2)}
@media (max-width:900px){.layout{grid-template-columns:1fr}nav{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}main{padding:24px 18px}}
@media print{nav{display:none}.layout{grid-template-columns:1fr}details{open:true}}
"""

NAV = [("overview", "1. Overview", []),
       ("data", "2. Data", [("data-units", "Units & exclusions"), ("data-harmonise", "Harmonised variables"),
                            ("data-desc", "Descriptives"), ("data-crosswalk", "Matching across waves"),
                            ("data-deviations", "Changes from plan"), ("data-sources", "Sources")]),
       ("rq1", "3. RQ1 cross-section", [("rq1-method", "Method"), ("rq1-results", "Results")]),
       ("spatial", "4. RQ1 spatial", [("spatial-method", "Method"), ("spatial-results", "Results")]),
       ("rivm", "5. RIVM check", [("rivm-model", "How RIVM estimates"), ("rivm-implications", "Implications"), ("rivm-test", "Empirical test")]),
       ("chs", "6. NYC CHS check", [("chs-method", "Method"), ("chs-results", "Results")]),
       ("ggd", "7. Amsterdam GGD check", [("ggd-method", "Source & method"), ("ggd-results", "Results")]),
       ("london", "8. London robustness", [("london-method", "Checks"), ("london-results", "Results")]),
       ("rq2", "9. RQ2 London change", [("rq2-method", "Method"), ("rq2-results", "Results")]),
       ("rq3", "10. RQ3 concentration", [("rq3-desc", "How concentrated"), ("rq3-models", "Models")]),
       ("analysis", "11. Analysis", [("an-hyp", "Hypotheses"), ("an-findings", "What stands out"), ("an-caveats", "Caveats")]),
       ("next", "12. Next steps", []),
       ("code", "13. Code & reproduction", [("code-src", "Source")])]


def main() -> None:
    d = pd.read_csv(DATA / "processed" / "housing_health_combined.csv", low_memory=False)
    c = pd.read_csv(RES / "rq1_coefficients.csv")
    m2 = c[(c.outcome == "poor_health_pct") & (c.model == "M2")].set_index("city").beta_std
    m0 = c[(c.outcome == "poor_health_pct") & (c.model == "M0")].set_index("city").beta_std
    nav = "".join(f"<a href='#{i}'>{esc(t)}</a>" + "".join(f"<a class='sub' href='#{si}'>{esc(st)}</a>" for si, st in subs)
                  for i, t, subs in NAV)
    cards = "".join(
        f"<div class='card'><div class='k'>{esc(city)}</div><div class='v'>{num(m0[city])} → {num(m2[city])}</div>"
        f"<div class='s'>poor health, raw → adjusted (M2), SD per SD</div></div>" for city in CITY_ORDER)
    overview = f"""
<section id="overview">
<h2 style="border-top:0;margin-top:24px">1. Overview</h2>
<p>This is the working documentation for an <strong>observational, ecological</strong> study. It asks whether neighbourhoods with more public
or social housing have different health, and whether the type of housing environment matters, comparing
<strong>Amsterdam</strong>, <strong>New York City</strong> and <strong>London</strong>.
The unit of analysis is the neighbourhood. All results describe associations, not causal effects.</p>
<p><strong>Status:</strong> the data are acquired, cleaned and combined (§2), and RQ1 has a first pass including spatial models and checks of the modelled outcomes against their inputs and against direct survey data in NYC and Amsterdam, and London robustness checks (§3–8). RQ2 has a first pass for London (§9), and RQ3 for all three cities (§10).</p>
<div class="cards">{cards}
<div class="card"><div class="k">Dataset</div><div class="v">{num(len(d), 0)} rows</div><div class="s">3 cities × 2 waves, {d.shape[1]} harmonised columns</div></div>
</div>
</section>"""
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Documentation · Public Housing and Public Health: A Three-City Comparison</title>
<style>{CSS}</style></head>
<body><div class="layout">
<nav><div class="title">Documentation</div>{nav}</nav>
<main>
<header><h1>Public Housing and Public Health: A Three-City Comparison</h1>
<div class="meta">HCDE 410 final project · Documentation of data, code, results and first-pass analysis ·
generated {dt.date.today():%d %B %Y} by <code>scripts/build_documentation.py</code></div></header>
{overview}
{data_sections(d)}
{rq1_section()}
{spatial_section()}
{rivm_section()}
{chs_section()}
{ggd_section()}
{london_section()}
{rq2_section()}
{rq3_section()}
{ANALYSIS}
{code_section()}
</main></div></body></html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
