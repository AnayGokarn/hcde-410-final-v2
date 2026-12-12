# What goes into Amsterdam's health estimates? (RIVM check)

**Question:** Amsterdam's neighbourhood health numbers are estimates made by a computer model at RIVM (the Dutch public-health institute), not direct measurements. What information does the model use, and what does that mean for RQ1?

## How the estimates are made

This section is based on the CBS/RIVM table documentation (table 50120NED) and the method paper:

> Viljanen, M., Meijerink, L., Zwakhals, L., & van de Kassteele, J. (2022). A machine learning approach to small area estimation: predicting the health, housing and well-being of the population of Netherlands. *International Journal of Health Geographics, 21*, 4. https://doi.org/10.1186/s12942-022-00304-5 (free to read: PMC9169293)

**How the model works**
- **Method:** since 2022, RIVM uses a machine-learning method. It replaced the older method described in my study plan (van de Kassteele et al., 2017), and the earlier years were recalculated the same way.
- **What it learns from:** people who answered the national health survey (539,895 in 2020). Their answers are linked anonymously to government records about them.
- **How it makes estimates:** the model predicts every adult's health from 14 pieces of information in government records. It then averages those predictions across everyone living in each neighbourhood.

**The 14 pieces of information:**

| Level | Information used |
|---|---|
| Person | age, sex, ethnicity, marital status, highest education |
| Household | household type, household size, **source of income** (including disability and welfare benefits), **whether the home is owned or rented** (owner / renting without rent support / renting with rent support), income level, savings and assets level |
| Location | **the exact position of the home**, how built-up the area is |

The CBS table describes the 2022 inputs more loosely: "age, sex, origin, household composition, education, income, type of home". The exact list for the 2022 estimates may differ slightly from the paper.

## What that means

1. **The model knows whether a home is owned or rented, but not who owns it.** It knows whether a renter gets rent support (*huurtoeslag*), which is common in social housing. It cannot otherwise tell social renting from private renting.
2. **The estimates contain no information about the housing beyond who lives there and where.** A neighbourhood's estimate depends only on its residents' characteristics (above) plus a smooth map of location. So any link between social housing and the estimated health must come from one of two places:
   - (a) resident characteristics I don't adjust for, such as owning vs renting, rent support, education, savings, source of income (for example disability benefits) and marital status; or
   - (b) location.

   **It cannot show a local effect of the housing itself**, unless that happens to be picked up by location.
3. **My adjustment factors overlap heavily with the model's inputs**, so part of the shrinking is automatic. The factors alone (without social housing) explain **92%** of the differences in Amsterdam's estimated poor health across neighbourhoods. For London's directly counted Census measure, they explain **66%**.
4. **The location inputs explain why neighbouring Amsterdam areas are so similar.** The model deliberately smooths estimates across nearby areas.

## A test using the data

Script: `scripts/rivm_check.py`. Results: `rivm_check_tenure.csv`.

The test adds the share of owner-occupied homes in each neighbourhood to Model 2. That share is the closest thing I can measure to the model's "owned or rented" input. It uses the same areas, weighting and common scale as RQ1.

| | Model 2 | Model 2 + % owner-occupied | Share of the link removed |
|---|---|---|---|
| London: poor health (counted directly) | 0.55 [0.48, 0.61] | 0.49 [0.42, 0.57] | 10% |
| Amsterdam: poor health | 0.35 [0.29, 0.41] | 0.29 [0.23, 0.35] | 17% |
| Amsterdam: obesity | 0.20 [0.12, 0.29] | 0.14 [0.05, 0.24] | 30% |
| Amsterdam: mental health | 0.20 [0.14, 0.25] | 0.11 [0.05, 0.16] | 46% |
| Amsterdam: inactivity | 0.03 [−0.07, 0.12] | 0.00 [−0.11, 0.10] | – |

Adding owner-occupancy removes more of the link in Amsterdam than in London, which fits with "owned or rented" being one of the model's inputs. It doesn't remove the link entirely. That is expected: the model's other inputs (rent support, education, savings, benefits) are more detailed than anything published for neighbourhoods, and none of them are in my data.

## Conclusion for the study

- **Amsterdam's adjusted link (about 0.3) describes who lives there, not the housing.** It most likely reflects resident characteristics that the RIVM model uses but my factors don't capture, such as rent support, education and benefits.
- **The same logic applies to New York's PLACES estimates.** They are built from age, sex, race and ethnicity, education and county poverty, and contain nothing about housing. So their near-zero adjusted link is expected by design. The NYC survey check (`chs/`) tests this.
- **London is the only city where the adjusted link could reflect something real about the neighbourhood.** Even there, it could still be explained by who gets social housing.
- **Amsterdam and New York still support the basic comparisons** (where social housing is, and how health is spread). They can't answer the "adjusted" hypothesis, and the final report says so.
- **Options for Amsterdam's adjusted analysis:**
  - (i) report it as describing population make-up only;
  - (ii) look for the Amsterdam health service's own survey results for larger districts as a check; or
  - (iii) leave Amsterdam out of the adjusted comparison and use it only for basic patterns and clustering.

  Option (ii) was carried out; see `ggd_amsterdam/`.
