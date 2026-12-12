# Amsterdam cross-check: GGD Amsterdam (direct survey) vs RIVM (model-based)

**Question:** RIVM buurt estimates are built from resident characteristics, so Amsterdam's adjusted association describes composition (see `../rivm_predictor_check.md`). Do directly surveyed GGD figures tell a different story?

Script: `scripts/ggd_amsterdam_crosscheck.py`. Outputs in this folder:

| File | Contents |
|---|---|
| `ggd_vs_rivm_coefficients.csv` | Coefficients for both sources, plus the bootstrapped difference |
| `ggd_vs_rivm_agreement.csv` | How closely GGD and RIVM agree across gebieden |
| `gebied_analysis_frame.csv` | The gebied-level analysis data |
| `buurt2022_to_ggwgebied.csv` | The buurt-to-gebied assignment |

## Search (time-boxed)

| Source | Result |
|---|---|
| CBS 85563NED / RIVM 50119NED (direct, survey-weighted Gezondheidsmonitor 2022) | Only municipality and GGD-region level. Nothing inside Amsterdam. |
| City of Amsterdam **Basisbestand Gebieden Amsterdam (BBGA)** API | **Usable.** GGD Amsterdam Gezondheidsmonitor 2022 indicators for 25 GGW-gebieden and 8 stadsdelen. BBGA's definitions say only the *wijk/buurt* figures are RIVM estimates. |

## Are the gebied figures really independent of RIVM?

I tested this rather than taking the definitions on trust. I compared each gebied's GGD figure with the population-weighted average of the RIVM buurt estimates in that gebied:

- **Correlation:** r = 0.75–0.88.
- **Gap:** mean absolute difference 2.7–4.1 points, maximum 9.5–11.8.
- **Exact matches:** only 0–23% of gebieden agree to within 0.5 points.

So they are **GGD Amsterdam's own survey-weighted estimates, not RIVM aggregates.**

## Design

- **Areas:** each CBS-2022 buurt (our unit) is assigned to a GGW-gebied by point-in-polygon (8 of 481 by nearest polygon). The assignment reproduces the city's official 2022 gebied populations to within 2%.
- **Dropped areas:**
  - GS25 (Weesp, Driemond): Weesp joined Amsterdam after the CBS 2022 boundaries.
  - GF06 (Sloterdijk Nieuw-West, about 1,100 residents) and GT21 (Bijlmer-West, about 2,600): GGD publishes no estimates for them.
  - That leaves **n = 22 gebieden** (877,000 residents).
- **Outcome definitions are identical in both sources** (adults 18+, 2022): poor perceived health, BMI ≥ 25, not meeting the activity guideline, and K10 high risk of anxiety/depression. Note this pairs overweight-including-obesity, not obesity alone.
- **Models:**
  - M0: social housing only
  - M2-lite: + log income, % low-income households, % 65+, % non-Western
- **Estimation:** population-weighted, z-scored within the gebieden, HC3 SEs. The GGD − RIVM difference has a 95% interval from 2,000 bootstrap resamples.

## Results

**Social-housing coefficient, SD per SD [95% CI]:**

| Outcome | Spec | GGD (direct) | RIVM (model) | Difference (bootstrap) |
|---|---|---|---|---|
| Poor general health | M0 | +0.61 [+0.25, +0.96] | +0.85 [+0.67, +1.03] | **−0.24 [−0.52, −0.04]** |
| | M2-lite | +0.06 [−0.69, +0.81] | +0.25 [+0.07, +0.43] | −0.19 [−0.98, +0.53] |
| Overweight (BMI ≥ 25) | M0 | +0.61 [+0.27, +0.95] | +0.75 [+0.43, +1.07] | **−0.14 [−0.33, −0.01]** |
| | M2-lite | −0.38 [−1.34, +0.57] | −0.01 [−0.31, +0.30] | −0.38 [−1.00, +0.27] |
| Physical inactivity | M0 | +0.69 [+0.34, +1.03] | +0.67 [+0.33, +1.01] | +0.01 [−0.12, +0.16] |
| | M2-lite | −0.13 [−0.71, +0.44] | −0.12 [−0.40, +0.16] | −0.01 [−0.82, +0.60] |
| Poor mental health (K10) | M0 | +0.56 [+0.12, +1.00] | +0.77 [+0.51, +1.03] | −0.21 [−0.50, +0.01] |
| | M2-lite | −0.28 [−1.09, +0.54] | +0.06 [−0.20, +0.33] | −0.34 [−0.96, +0.31] |

**How much the controls explain (M2-lite R²):**

| Outcome | RIVM | GGD |
|---|---|---|
| Poor health | 0.97 | 0.70 |
| Overweight | 0.91 | 0.78 |
| Inactivity | 0.91 | 0.81 |
| Mental health | 0.92 | 0.64 |

## What it shows

1. **The raw association is real in the direct data.** At gebied level, more social housing goes with worse directly surveyed health on all four outcomes (M0 +0.56 to +0.69).
2. **RIVM overstates the raw gradient.** For poor health, RIVM's gradient is 0.24 SD steeper than the direct survey's, with an interval that excludes zero. Overweight is steeper too (−0.14 [−0.33, −0.01]), and mental health is borderline. **This is the same pattern as PLACES vs CHS in NYC**, so it is a cross-city methodological finding: model-based small-area estimates exaggerate how sharply health tracks social housing, probably because they impute health from the same characteristics that sort people into social housing.
3. **After adjustment, the direct data show no persistent association.** GGD point estimates are −0.38 to +0.06. But with 22 areas the intervals are about ±0.7 SD wide. They **cannot rule out a London-sized association** (0.55: the poor-health interval reaches +0.81), and they can't confirm a null either.
4. **RIVM is again close to a deterministic function of the controls** (R² 0.91–0.97, against 0.64–0.81 for GGD).

## Decision for the study

The direct-data route has been tried, so the fallback applies, now with better support:

- **Raw patterns:** Amsterdam contributes them, and they are confirmed by direct survey data.
- **Adjusted comparison:** report Amsterdam as **inconclusive**.
  - The buurt-level RIVM estimate (~0.3 SD) reflects composition by construction.
  - The direct gebied-level data lean towards null but are too imprecise (n = 22) to adjudicate.
- **Cross-city finding:** "modelled estimates exaggerate the raw gradient" now appears in both cities with modelled outcomes. It deserves a place in the final report's discussion of measurement.

## Limits

- **Small n.** 22 areas; GGD flags some estimates internally, but BBGA does not publish CIs.
- **Undocumented weighting.** The GGD figures come from the same 2022 Gezondheidsmonitor fieldwork that RIVM models, so the years match. BBGA doesn't document GGD's exact weighting for gebied figures.
- **Aggregated controls.** CBS buurt controls aggregated to gebied give population-weighted means of buurt percentages, not exact gebied rates.
- **Licence.** The BBGA licence is listed as CC0 / city open data. Confirm it before redistribution.
