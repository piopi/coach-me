# Training Model Evidence

Read when: choosing or changing the training model, the weekly structure, intensity distribution, the readiness rule, reading training-load numbers (fitness, fatigue, form) or overreaching signals, or how to handle a disagreement about method.

Grades: **Strong** = meta-analysis, consensus, or several RCTs. **Moderate** = 1-2 RCTs or good cohort data. **Weak** = small or uncontrolled studies. **Opinion** = practitioner method. Several sources were read as abstracts only.

## Bottom line

- For trained amateurs, **volume, consistency and execution matter more than the distribution label**.
- Practice models that work for amateurs converge on **2 quality sessions + a long run** per week, with a race-pace long run counting as one of the two (Norwegian singles' own rule, Hansons, Pfitzinger, the Kenyan-style week). A week of three quality sessions plus a race-pace long run is effectively four quality days: too dense for most amateurs.
- Threshold-heavy distributions have the weakest support of any model.
- The plan follows the athlete: set each key session from the response to the last one (Canova, Hudson; push / hold / regress in `../planning.md`).

## Using this with an athlete's own data

- An athlete's own clean best block outranks a literature cap. When their logs show what moved their threshold (volume, distribution, session mix), use that block as the template and audit against it.
- "Clean" means: enough weeks (8-12), few confounds (illness, heat block, big bike block), and an objective marker that moved (race, time trial, lineage HR at fixed pace).
- Audit distribution monthly from **per-km split HR** against the current zones (`zones-and-tests.md`), cross-checked with the device's time-in-zone, and checked against each session's intent. In a workspace, `python3 -I <skill>/scripts/trends.py distribution` computes it by month, week, block or named period (`--period`), so the athlete's best block can be compared with the current one. Easy runs read on HR alone can land in a higher band when something raises HR (heat, medication; `hr-confounders.md`).
- When the athlete's data and a generic cap conflict, check their logs first, then decide and say why.

## Intensity distribution

- **Rosenblat et al. 2025, Sports Med** (individual-participant network meta-analysis, 13 studies, n=348). No difference between polarized and pyramidal for VO2max or time-trial performance. Weak subgroup signal: recreational athletes may gain more VO2max with pyramidal. https://doi.org/10.1007/s40279-024-02149-3 — Strong for "no meaningful difference".
- **Oliveira et al. 2024, Sports Med.** Small polarized advantage on VO2peak (SMD 0.24); no clear advantage on performance. https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428/
- **Rosenblat et al. 2019, JSCR.** Polarized beat threshold-dominant training for time-trial performance (ES -0.66), but the trials were low quality. https://doi.org/10.1519/jsc.0000000000002618 — Weak-moderate.
- **Qin, Lee & Kim 2025, Sci Rep** (n=120 recreational marathoners). Polarized improved marathon time more on average (11.3 vs 8.7 min); novices responded better to pyramidal, experienced runners to polarized. https://doi.org/10.1038/s41598-025-25369-7 — Treat with caution; effect sizes are unusually clean. It does not establish individual "pyramidal responders".
- **Festa et al. 2019.** Polarized and threshold-focused training matched for TRIMP improved similarly over 8 weeks. https://doi.org/10.3389/fspor.2019.00070
- **Haugen et al. 2022, Sports Med Open.** World-class runners do ≥80% of volume at low intensity, with race-pace volume rising toward the goal race. https://doi.org/10.1186/s40798-022-00438-7
- **Bonato 2026, IJSPP.** In recreational marathoners, moderate-zone volume correlated with marathon time (r = −0.6). https://doi.org/10.1123/ijspp.2025-0348
- Elite marathoners train pyramidal (Casado 2022, https://doi.org/10.1123/ijspp.2021-0435); 92 published marathon plans are all pyramidal (Knopp 2024, https://doi.org/10.1186/s40798-024-00717-5).
- **Muniz-Pumares 2025, Sports Med** (151,813 marathons, Strava). Faster runners add almost only low-intensity volume; time at threshold and above is similar across levels; >80% of the fastest train pyramidal. Ecological, not causal. https://doi.org/10.1007/s40279-024-02137-7 — Moderate.

## Volume, long runs and load

- **Volume and long-run length predict marathon time.** Above 65 km/wk: −14.1 min; longest run under 25 km: +13.4 min (Fokkema 2020, https://doi.org/10.1111/sms.13725). Every volume variable predicts finish time, R² 0.38-0.81 (Doherty 2020, https://doi.org/10.1016/j.jsams.2019.09.013).
- **Tanda check** for any marathon target: marathon time (min) ≈ 17.1 + 140·e^(−0.0053·K) + 0.55·P, with K = mean weekly km and P = mean training pace (s/km) over the 8 weeks before the race (Tanda 2011, https://pmc.ncbi.nlm.nih.gov/articles/PMC3871414). Compute it; use it as a sanity check, not a gate.
- **Load guard: single-run spike, not the weekly 10% rule.**
  - The 10% weekly rule did not change injury rates in an RCT (20.8% vs 20.3%; Buist 2008, https://doi.org/10.1177/0363546507307505).
  - In 5,200 runners the injury signal was a single run more than ~10% longer than the longest run of the previous 30 days (HRR 1.64); the week-to-week ratio showed no association (Frandsen 2025, https://doi.org/10.1136/bjsports-2024-109380).
  - So: weekly volume can climb faster when readiness is GREEN; flag any run > 110% of the 30-day longest once, with a safer variant (`../planning.md`).
- **Other levers, smaller:** a break of 7+ days costs 5-8% (Feely 2022); a strict 3-week taper is worth ~2.6% over a minimal one (Smyth & Lawlor 2021); a science-based race fueling plan was worth ~5% in non-elite runners (Hansen 2013/14); plated high-resilience shoes improve economy ~2.6-4.2% (systematic review 2026, Moderate). Count shoe gains only if the athlete does not already race in them.
- **Big-jump cases (anecdotal):** large amateur marathon improvements in one year shared uninterrupted consistency, a named structured plan, rising volume and race-pace long runs.

## Load model: fitness, fatigue, form

- **What it is.** The Banister impulse-response model: performance = fitness − fatigue, each an exponentially decaying sum of daily training impulses (Banister, Calvert, Savage & Bach 1975, Aust J Sports Med; Morton, Fitz-Clarke & Banister 1990, J Appl Physiol). Coggan's Performance Management Chart, used by TrainingPeaks and intervals.icu, simplifies it to **CTL** ("fitness", 42-day time constant), **ATL** ("fatigue", 7-day) and **TSB / form** = CTL − ATL (Allen & Coggan, *Training and Racing with a Power Meter*). Ramp = CTL change per week.
- **The load unit**, one unit across the whole history (`../../scripts/trends.py`, `load`):
  - **Banister TRIMP**: minutes × HR-reserve fraction × a weighting that rises exponentially with intensity (Morton 1990 coefficients, separate for men and women). Needs max and resting HR.
  - **HR-based TSS estimate**: hours × (HR / LTHR)² × 100. Coggan's TSS uses power; swapping in HR is a practitioner approximation.
  - **Session RPE**: RPE (CR-10) × minutes (Foster et al. 2001, JSCR). The only one of the three that counts strength and gym work fairly.
- **Multi-sport.** One total hides which tissues carried the load: bike load builds the engine but not running economy or tendon tolerance (Concurrent multi-sport training, below). Read load by sport beside the total.
- **Limits.**
  - Fitted with generic constants, the model predicts an individual's performance poorly; its parameters vary between athletes and over time (Hellard et al. 2006, J Sports Sci).
  - HR-based load undercounts strength and short reps (HR lag) and overcounts whatever raises HR: heat, poor sleep, medication (`hr-confounders.md`).
  - A CTL computed from a short history starts near zero and reads low for the first months.
  - Form and ramp bands (intervals.icu shows form as % of CTL, with −10 to −30% labelled "optimal" and below −30% "high risk"; TrainingPeaks publishes ramp-rate guidance) are practitioner conventions, not injury-validated thresholds. Ratio-of-load injury rules have not held up: the acute:chronic workload ratio has fundamental methodological problems (Impellizzeri et al. 2020, IJSPP), and the week-to-week ratio showed no association with injury in Frandsen 2025 (above).
- **How the coach uses it: secondary.** Order of precedence: illness and pain → today's readiness call (`../readiness.md`) → the single-run spike guard → load. Uses: block and weekly reviews (is fitness rising across the block; is this week's ramp above the athlete's own previous highs); taper checks (form should rise into the race); and as a prompt to read the multi-week overreach signals (`../readiness.md`, Trend) when form sits deep in "high risk". Never a goal in itself and never a reason to override how the athlete feels; quote it as "the load model's estimate".

## Overreaching

- **Meeusen et al. 2013, ECSS/ACSM consensus, MSSE.** Functional overreaching resolves in days to weeks; non-functional overreaching takes weeks to months; overtraining syndrome longer. The hallmark is a performance decrement at the same or higher load, after illness and other causes are excluded. No single marker diagnoses it. https://doi.org/10.1249/MSS.0b013e318279a10a — Strong as consensus.
- Practical markers, read together against the athlete's own baseline: falling HRV trend (Plews 2012, below), rising resting HR, worsening self-reported mood and well-being (Saw 2016, below), and stalling efficiency at the same load. Rule and actions: `../readiness.md`, Trend.

## Sub-threshold ("Norwegian singles")

- **Casado, Foster, Bakken & Tjelta 2023, IJERPH.** Elite model: 3-4 lactate-guided threshold sessions (2-4.5 mmol/L) inside 150-180 km/week. https://doi.org/10.3390/ijerph20053782 — Narrative; elites only.
- **Rønnestad et al. 2025, EJSS.** A 1-week block of moderate-intensity intervals raised power at 4 mmol more than a HIT block in well-trained cyclists. https://doi.org/10.1002/ejsc.70067 — Moderate.
- **Talsnes et al. 2024, Front Physiol.** Across 6x10 min at constant speed, HR rose 168 → 173 and lactate 2.6 → 3.0; splitting the work into two sessions lowered both. https://doi.org/10.3389/fphys.2024.1428536 — Apply HR ceilings to the second half of reps; expect drift.
- **Sandbakk et al. 2025, Sports Med Open.** Norwegian coaches emphasise controlled moderate intensity, large low-intensity volume, data-driven individualisation. https://doi.org/10.1186/s40798-025-00848-3
- No completed controlled trial tests amateur Norwegian singles (registered trials pending). Its marathon version is the least proven part. Opinion/Weak. Double threshold: no support at amateur volumes.
- **Without a lactate meter**, control intensity in this order:
  1. pace anchored to a recent race (15K / HM / 30K pace);
  2. an HR ceiling on the second half of each rep;
  3. RPE 6-7, "1-2 reps left in the tank".
- HR lags 1-2 min in short reps, so the first reps under-read.

## VO2max and speed formats

- Short intervals (30/15 s) accumulate high %VO2max and matched or beat 4x5 min in trained cyclists (Solli 2025, https://doi.org/10.1002/ejsc.12223; Urianstad 2024). Long reps (3-5 min) and short-short formats are both valid.
- 400 m reps at R-pace are neuromuscular and economy work; too short to accumulate much time at VO2max.
- Measurable VO2max and performance changes appear within 2-6 weeks in trials. Planning heuristic.

## Concurrent multi-sport training

- **Menges et al. 2026, Front Sports Act Living** (meta-analysis). Run-bike cross-training showed no clear difference in running performance, with very wide CIs; the authors say the evidence does not support treating the two as interchangeable. https://doi.org/10.3389/fspor.2026.1843803
- Cycling transfers central adaptations and spares impact. It does not train running economy, tendon tolerance or run-specific durability.
- Consensus practice (Opinion): one primary sport emphasis at a time, others in maintenance. For hybrid athletes, the goal sport leads; strength drops to heavy maintenance on hard-run days in the specific phase.
- Strength interference: see `../sports/strength.md` (Schumann 2022).

## Durability

- **Jones & Kirby 2025, SJMSS.** Physiological resilience is the fourth determinant of endurance performance; appears trained by consistent volume, prolonged sessions with race-pace work late, and heavy strength/plyometrics. https://doi.org/10.1111/sms.70032 — Weak-moderate on which training builds it.
- **Smyth 2022, Sports Med** (n=82,303 marathons). In-race decoupling began at ~25 km on average; low decouplers finished 217 vs 239 min. https://doi.org/10.1007/s40279-022-01680-5 — Moderate that durability predicts the fade.
- **Hunter et al. 2026, J Sports Sci** (69 marathoners). HR:speed decoupling from km 5-10 to km 35-40 is a practical durability measure. https://doi.org/10.1080/02640414.2025.2567780
- **Rothschild et al. 2025, EJAP.** HR decoupling in controlled sessions predicts loss of VT1 power during prolonged exercise (r = -0.76). https://doi.org/10.1007/s00421-025-05815-0
- **Hunter & Muniz-Pumares 2025, EJSS.** Durability of economy and fractional utilisation was associated with marathon performance. https://doi.org/10.1002/ejsc.70073
- **Vickers & Vertosick 2016.** Riegel predictions underestimate marathon time by 10+ min for half of recreational runners. https://doi.org/10.1186/s13102-016-0052-y — So durability and fueling decide marathon targets as much as VDOT does.

## Strength for endurance

- **Llanos-Lagos 2024** meta: heavy + plyometric performance ES −1.04, heavy alone −0.47, plyometrics alone n.s.
- **MSSE 2025 RCT** (n=28): heavy + plyometrics 2x/week for 10 weeks → economy after 90 min +2.1%, time to exhaustion at the end of it +35%.
- Moderate-Strong. Strength is among the best-evidenced levers and protects lean mass in a deficit. Programming: `../sports/strength.md`.

## Fueling and heat (summary; detail in `fueling-gi-heat.md`)

- 90-120 g/h carbohydrate is supported for trained, gut-trained athletes; benefit above 90 g/h is contested (Sports Med 2026 opinion).
- Heat sessions raised haemoglobin mass +3.5-4% and threshold in elites (Rønnestad 2023 J Appl Physiol; 5×50 min/wk for 5 wk). Untested in amateurs; use for race-specific acclimation.

## HRV-guided training and readiness

- **Vesterinen et al. 2016, MSSE** (n=40 recreational runners). Hard sessions only when the 7-day rolling HRV sat within an individual SWC band: similar or better gains with fewer hard sessions. https://jyx.jyu.fi/bitstream/handle/123456789/50625/vesterinenetalindividualendurancemsse.pdf
- **Plews et al. 2012.** A falling 7-day lnRMSSD together with a falling coefficient of variation preceded non-functional overreaching; needs at least 3 valid readings per week. https://pubmed.ncbi.nlm.nih.gov/22367011/
- **Kiviniemi 2007; Javaloyes 2019, 2020.** HRV-guided training at least as good as predefined plans. https://pubmed.ncbi.nlm.nih.gov/31490431/
- **Manresa-Rocamora 2021** (meta-analysis): small, non-significant VO2max edge; no significant performance benefit. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8507742/ **Casado 2025 MSSE RCT** (n=28 recreational): no group difference.
- **Saw, Main & Gastin 2016, BJSM** (systematic review). Self-reported well-being responds to load more sensitively than objective markers.
- **Use:** HRV is a guard, not a driver. Rolling averages only, combined with self-report; a pre-agreed rule removes day-to-day negotiation. Rule: `../readiness.md`.

## Coaching practice

- **Mageau & Vallerand 2003.** Autonomy support: choice within limits, rationale, acknowledgment, non-controlling feedback, always paired with structure. https://selfdeterminationtheory.org/wp-content/uploads/2014/04/2003_MageauVallerand_Coach.pdf
- **Carpentier & Mageau 2013/2016.** Change-oriented feedback helps when delivered in an autonomy-supportive way. https://selfdeterminationtheory.org/wp-content/uploads/2016/11/2016_Carpentier_Mageau_JofSportExePsych.pdf
- **Jowett 3+1Cs.** Co-orientation (a shared picture of the plan) and complementarity (someone leads). https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6956380/
- **Progress principle (Amabile & Kramer).** Felt progress is the strongest day-to-day motivator; setbacks weigh more than twice as much. https://hbswk.hbs.edu/item/6685.html
- **Filby, Maynard & Graydon 1999.** Process plus outcome goals beat outcome-only goals. https://coachsci.sdsu.edu/csa/vol93/filby.htm
- **Practitioner methods (secondary summaries):** Canova: race-pace-outward, extend duration at pace. Hudson: adapt the next key session to the response to the last. Seiler: monitor external load, internal load and RPE together.
- **Synthesis (not a cited protocol):** decide clearly, explain why, name what would change the call, offer a bounded alternative, reverse only on data.
