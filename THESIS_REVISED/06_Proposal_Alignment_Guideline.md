# Proposal alignment: compliance review and guideline

**Original assessment before the implementation below.** The final column of section 3 and the checklist show the current outcomes. Earlier findings and the instructions in sections 1–10 remain for comparison. For the revised outcomes see [P1–P30 in the response matrix](02_Review_Response_Matrix.md#proposal-alignment-supplement) and [the final checks](04_Final_Quality_Control.md). Citation numbers in this historical assessment refer to that earlier draft.

**Original verdict: the thesis does not yet match the accepted proposal, and the latest revision moved it further away in several places.** The main method gap is the multi-objective (profit against risk) optimization. The proposal promises it and no version of the thesis contains it.

| Reviewed | File |
|---|---|
| Accepted proposal (the reference) | `propozal.pdf`, 8 pages |
| Previous version | `thesis-final-textes/thesis_v3.docx` ("v3") |
| New changes | `Revised_Master_Thesis.docx`, reports 00 to 05, `work/`, `bnpl_thesis_code/` ("revised") |
| Progress report | `thesis-final-textes/progress_report_gozaresh_kar.docx` |

Section numbers are written chapter first, so §1.3 is «۳-۱» in the Word file. Only the title has been corrected so far. All other items are still open.

## 1. Why the mismatch happened

1. **The accepted proposal was not in the project** when the revision was made, so nobody checked the changes against it. The only proposal in the folder was Shayan Baghi's BSc project proposal, which is cited as reference [50] and is not this thesis's proposal.
2. **The progress report was available but not used.** It gives the approved title and, in its Table 7-1, lists nine differences from the proposal with planned fixes. None of reports 00 to 05 mentions it, and those fixes were not made.
3. **The title followed the examiner's suggestion.** The examiner report proposed narrowing it to LendingClub, and `03_Student_Action_Required.md` asked for the supervisor's approval. The advice is fair about the strength of the claims, but an accepted title needs a formal change.

## 2. Which document decides what

| Topic | Follow |
|---|---|
| Title, aims, research questions, promised methods and outputs | **The accepted proposal** |
| Data splits, profit accounting, statistics, strength of claims | **The examiner report** |
| Layout, forms, citation style | **The university guideline** |

**When they conflict,** keep the proposal's wording and put the caution in the abstract, §1.6 and §5.5.

**Matching the proposal means doing what it promised, not reporting the results it hoped for.** It expected higher profit together with lower default. If the results do not show that, the thesis must say so.

## 3. Compliance table

"Example" means the proposal introduced the item with «مانند», «مثلاً» or «یا», so an equivalent is acceptable.

### Identity

| # | Proposal | v3 | Earlier revision | Earlier finding | Current status and evidence |
|---|---|---|---|---|---|
| 1 | Persian title | Partial | **Yes, corrected** | Now identical to the proposal. The first revision had changed it. → A1 | **P1 · Fully implemented** — Kept the exact Persian title in all five places and Word properties. |
| 2 | English title | Partial | **Yes, corrected** | Now identical to the proposal. v3 said "Profit Rate". → A1 | **P2 · Fully implemented** — Checked both English pages against the supplied proposal. |
| 3 | Supervisor: Dr. Mohammad Hadi Zahedi | No | **No** | Left as «دکتر ........» in both. → A9 | **P3 · Fully implemented** — Inserted the proposed supervisor in the inner covers and jury table. Confirm official spelling. |
| 4 | Field: «مهندسی فناوری اطلاعات – مدیریت سیستم‌های داخلی» | No | **No** | The thesis says «مدیریت فناوری اطلاعات» and leaves the specialization blank. → A9 | **P4 · Requires student decision** — Used proposal wording provisionally. Reconcile with the registrar, including the English specialization. |

### Aims and questions

| # | Proposal | v3 | Earlier revision | Earlier finding | Current status and evidence |
|---|---|---|---|---|---|
| 5 | Main aim: optimize portfolio and rate together, balancing profit and credit risk | Partial | **Partial, moved away** | §1.4 now describes a rule for loans already granted. §1.3 puts budgeted capital allocation and default correlation out of scope. §2.9 dropped the BNPL gap. → A3, A4, A7 | **P5 · Fully implemented** — Restored joint portfolio and price objectives and defined their operational limits. |
| 6 | Aim 1: ML model for default probability | Yes | **Yes** | §3.4, §4.3, §4.13.1 | **P6 · Fully implemented** — Estimated calibrated proxy-loan PD. Real BNPL accuracy remains unknown. |
| 7 | Aim 2: multi-objective model, maximum profit and minimum risk. Pareto balance of profit, risk, price fairness and customer attraction | No | **No** | The main search has one objective. The extra NSGA-II run uses profit and *approval*, not risk, and gives one point (`run_v2.py:626`, §4.12.4). → B1 | **P7 · Partially implemented** — Ran NSGA-II with two objectives and two constraints. Confirm acceptance of this formulation with the supervisor. |
| 8 | Aim 3: rate per customer or segment from the risk profile | Yes | **Yes** | Equation 3-2 | **P8 · Fully implemented** — Computed individual rates and reported the stronger ceiling control. No global optimum claimed. |
| 9 | Question 1: predict default accurately | Partial | **Partial** | Now mixed with a profit comparison. → A5 | **P9 · Fully implemented** — Restored question 1. Answer distinguishes discrimination, calibration and target-product evidence. |
| 10 | Question 2: which optimization model maximizes profitability and financial stability together | No | **No** | Replaced by "dynamic rate against contract rate". Stability is never measured. → A5, B1, B3 | **P10 · Fully implemented** — Restored question 2. Compared trade-offs without claiming institutional solvency. |
| 11 | Question 3: effect on default rate, portfolio return and market share | Partial | **Partial** | Default and return are reported. Return per dollar is a good addition. Market share is not mentioned. → A5, B3 | **P11 · Partially implemented** — Restored question 3 with H1–H3. Approval and principal shares cannot identify market share. |

### Data and method

| # | Proposal | v3 | Earlier revision | Earlier finding | Current status and evidence |
|---|---|---|---|---|---|
| 12 | Real BNPL data **or** public consumer-credit data | Yes | **Yes** | LendingClub is allowed by the proposal. Say so in §1.6 and §3.2. | **P12 · Fully implemented** — Used the permitted consumer-credit alternative and isolated the BNPL simulation. |
| 13 | Purchase-behavior and demographic variables | Partial | **Partial** | Income and credit history are used. Purchase history, product type, gender and age are not in LendingClub. Location is in the raw file (`addr_state`) but unused. None of this is declared as a deviation. → A6 | **P13 · Requires additional data** — Reported unavailable purchase history and demographics, omitted state, checked age separately. |
| 14 | Preprocessing and feature engineering | Yes | **Yes, improved** | Rebuilt splits, no test overlap in §4.13 | **P14 · Fully implemented** — Preserved split-specific preprocessing and documented historical differences. |
| 15 | Compare ML models (example: RF, XGBoost or neural networks) | Yes | **Yes** | Six families plus voting. No neural network, although the proposal's month-4 plan names one. → B5 | **P15 · Fully implemented** — MLP lost both validation comparisons by AP. Retained selected learners. |
| 16 | Default probability feeds the optimizer | Yes | **Yes** | §3.7 to §3.9 | **P16 · Fully implemented** — Passed calibrated PD to both the surplus and weighted-risk objectives. |
| 17 | Nonlinear programming or metaheuristic (example); CVXPY or Optuna (example) | Yes | **Yes** | A genetic algorithm in DEAP qualifies. Add one sentence saying so. | **P17 · Fully implemented** — Used the proposal’s metaheuristic option with DEAP. |
| 18 | Evaluate net profit, default rate and Sharpe ratio | Partial | **Partial** | The Sharpe ratio is absent. "Profit" is surplus before funding and operating costs. → B3 | **P18 · Partially implemented** — Added group Sharpe and historical default. Costs are unavailable for net profit. |
| 19 | Scenario tests and comparison with baselines | Yes | **Yes, improved** | §4.9 to §4.13 | **P19 · Fully implemented** — Compared frozen policies, twelve response settings, two cohorts and repricing controls. |

### Distinctive features and outputs

| # | Proposal | v3 | Earlier revision | Earlier finding | Current status and evidence |
|---|---|---|---|---|---|
| 20 | One framework that selects the portfolio and sets rates | Partial | **Partial** | Selection hardly operates: in the new test S5 approves 99.6% of loans (Table 4-13). → B1 | **P20 · Fully implemented** — S6 sets rate and acceptance jointly. It approved 73.82% on the reused random test. |
| 21 | Designed for BNPL: repayment in 2 to 6 **weeks**, no fixed interest, online purchase context | Partial | **Partial** | The scenario uses six **monthly** instalments (`run_v2.py:90`) and a default probability from long loans. The unit is only implied in §4.12.3 and is missing from §3.11.2 and Table 4-9. → B2 | **P21 · Fully implemented** — Distinguished monthly and fortnightly schedules, fees, zero interest and risk pricing. |
| 22 | Can be integrated in real-time decision systems | No | **No** | v3 claimed speed without measuring it. The revision correctly removed the claim but added no test. → B6 | **P22 · Partially implemented** — Timed 1,000 warm local requests. No concurrent or end-to-end service test. |
| 23 | Higher profit together with lower default | Partial | **Partial** | Default is 13.80% for S5 and 13.90% when everyone is approved, so there is no real reduction. Report this openly. → B1 | **P23 · Partially implemented** — Lower historical default accompanies higher simulated surplus versus S2 only under assumptions. Actual joint gains need independent evidence. |
| 24 | Guidance for regulators | Partial | **No, moved away** | v3 named regulators as users in §1.3. The revision removed this. → A3, B7 | **P24 · Fully implemented** — Specified supervisory reporting and cautions on group differences and welfare. |
| 25 | New composite profit-risk indicator | No | **No** | → B3 | **P25 · Fully implemented** — Computed surplus per dollar divided by default and flagged denominator instability. |
| 26 | Attention to algorithmic fairness | Partial | **Partial, improved** | Rate gaps are analyzed afterwards, not used in the optimization. → B4 | **P26 · Partially implemented** — Constrained price gaps and reported failure in 2015. Gender and differential impact remain unassessed. |
| 27 | Runnable software (example: API or Python module) | No | **No** | Research scripts only. Nothing takes one applicant and returns a decision. → B6 | **P27 · Fully implemented** — Implemented single-request scoring, input checks, price and surplus. |
| 28 | Processed dataset and trained models | Partial | **Partial** | The processed file exists. No trained model is saved. → B6 | **P28 · Fully implemented** — Saved calibrated learner, tables and processed data locally. Omitted private artifacts from Git. |
| 29 | Operational guide for fintech companies | Partial | **Partial, moved away** | §5.4 is now mostly cautions. → B7 | **P29 · Fully implemented** — Added operational guidance, retraining and stop rules. |
| 30 | The proposal's own references | No | **No** | None of the six is cited. Two could not be matched to a real publication. → A8 | **P30 · Partially implemented** — Verified and cited four proposal sources. Excluded two unresolved entries and retained the distinct undergraduate proposal. |

## 4. What to keep from the revision

These changes support the proposal's evaluation step. Do not undo them.

- The rebuilt test sample with no overlap (§3.12.1, §4.13).
- Counting default receipts once in the profit calculation.
- Comparison with the rate ceiling, a fixed increase and random search.
- Fixed-policy tests under customer reaction (5 wins in 12, not 12 in 12).
- Return per dollar, signed SHAP, and the time-based test.
- The unfavorable results. H1 to H3 stay, placed under the proposal's questions (A5).

**Do not simply go back to v3.** Its title is also slightly wrong, and it has the test overlap and profit errors that the examiner found.

## 5. Guideline A: text corrections

No new experiments are needed, except where a note says otherwise.

### A1. Title (fixed rule, done)

**The title must be exactly the one in the accepted proposal. It is not open to editing,** whatever a reviewer suggests.

> بهینه سازی سبد اعتباری و نرخ سود در مدل BNPL با استفاده از الگوریتم یادگیری ماشین

> Optimization of Credit Portfolio and Interest Rate in the BNPL Model Using Machine Learning Algorithms

Copy it character for character, including the full space in «بهینه سازی», the singular «الگوریتم» and the plural "Algorithms".

**Done on 29 December 2026** in the outer cover, inner cover, jury approval page, student declaration, spine, both English title pages, the Word title property and `work/build.py`. When the official forms are inserted, use the same title.

### A2. Abstracts (critical)

Start both abstracts with the BNPL framework, then the data, then the limits. Suggested Persian opening:

> این پژوهش چارچوبی برای بهینه‌سازی هم‌زمان سبد اعتباری و نرخ سود در مدل «اکنون بخر، بعداً بپرداز» (BNPL) با استفاده از یادگیری ماشین طراحی و ارزیابی می‌کند. چون دادهٔ عمومی BNPL با برچسب نکول در دسترس نبود، مطابق پیشنهادیهٔ مصوب از دادهٔ عمومی اعتبار مصرفی (وام‌های لندینگ‌کلاب) به عنوان جانشین استفاده شد. شرایط BNPL نیز در یک سناریوی جداگانه شبیه‌سازی شد. بنابراین نتایج، عملکرد چارچوب را روی دادهٔ جانشین نشان می‌دهد و سود تحقق‌یافتهٔ یک شرکت BNPL نیست.

Keep the honest numerical results that follow. Add the profit-risk result once B1 has been run.

### A3. §1.3 Importance (critical)

Replace the sentence that begins «تخصیص سرمایه با بودجهٔ الزام‌آور...». **Use this text only after B1 has been run:**

> در این پژوهش، سبد اعتباری با تصمیم پذیرش یا رد هر وام ساخته می‌شود و ترکیب آن همراه با نرخ سود هر متقاضی تعیین می‌گردد. سود انتظاری سبد و ریسک اعتباری آن دو هدف جداگانهٔ بهینه‌سازی‌اند. همبستگی نکول میان وام‌ها مدل نشده است و این موضوع در محدودیت‌ها بیان می‌شود.

Restore the regulator as a user of the results:

> نتایج برای نهادهای ناظر نیز کاربرد دارد. گزارش هم‌زمان سود، نرخ نکول، سهم پذیرش و اختلاف نرخ میان گروه‌های درآمدی نشان می‌دهد که یک سیاست قیمت‌گذاری چه ریسکی ایجاد می‌کند و بار آن بر کدام گروه می‌افتد.

### A4. §1.4 Aims (critical)

> هدف اصلی این پژوهش، طراحی و ارزیابی چارچوبی مبتنی بر یادگیری ماشین است که سبد اعتباری و نرخ سود را در مدل BNPL هم‌زمان بهینه کند و میان سودآوری و ریسک اعتباری تعادل برقرار سازد. اهداف فرعی عبارت‌اند از:
>
> • توسعهٔ یک مدل یادگیری ماشین برای پیش‌بینی احتمال نکول مشتریان BNPL؛
>
> • طراحی یک مدل بهینه‌سازی چندهدفه برای بیشینه کردن سود و کمینه کردن ریسک در سطح سبد اعتباری؛
>
> • تعیین نرخ سود بهینه برای هر مشتری یا بخش از مشتریان بر اساس پروفایل ریسکی آن‌ها.

The four current sub-aims can follow under «گام‌های اجرایی». Update Table 5-1 to answer these three aims.

### A5. §1.5 Research questions (critical)

Use the proposal's three questions:

> ۱. چگونه می‌توان با استفاده از الگوریتم‌های یادگیری ماشین، احتمال نکول مشتریان BNPL را با دقت بالا پیش‌بینی کرد؟
>
> ۲. چه مدل بهینه‌سازی‌ای می‌تواند سبد اعتباری و نرخ سود را به‌گونه‌ای تنظیم کند که سودآوری و ثبات مالی هم‌زمان حداکثر شوند؟
>
> ۳. تأثیر استفاده از مدل پیشنهادی بر معیارهای عملکردی (مانند نرخ نکول، بازده سبد و سهم بازار) چیست؟

| Question | Answered by | Hypotheses |
|---|---|---|
| 1 | Model comparison, calibration, time-based test | None |
| 2 | Profit-risk Pareto front (B1), Sharpe ratio (B3) | None. Report the front and the chosen point |
| 3 | Comparison of strategies on default, return and approval share | H1, H2, H3 |

Introduce H1 to H3 with: «برای پاسخ به پرسش سوم، سه فرضیهٔ عملیاتی زیر آزمون می‌شوند.» Make §5.2.1 to §5.2.3 answer the same three questions.

### A6. Add a section on changes from the proposal (critical)

The progress report already planned this section for Chapter 1. Title: «تغییرات نسبت به پیشنهادیه».

| مورد در پیشنهادیه | آنچه انجام شد | دلیل |
|---|---|---|
| دادهٔ واقعی BNPL یا دادهٔ عمومی اعتبار مصرفی | دادهٔ عمومی LendingClub | دادهٔ عمومی BNPL با برچسب نکول در دسترس نبود. پیشنهادیه استفاده از دادهٔ عمومی را مجاز دانسته است. |
| تاریخچهٔ خرید، نوع کالا، سن و جنسیت | استفاده نشد | این متغیرها در دادهٔ اصلی وجود ندارند. |
| موقعیت جغرافیایی | [استفاده شد / استفاده نشد] | ایالت محل سکونت در دادهٔ خام هست. اگر استفاده نمی‌شود، دلیل آن نوشته شود. |
| سهم بازار | سهم پذیرش و سهم مبلغ تأمین‌شده به عنوان شاخص جانشین | سهم بازار از دادهٔ یک وام‌دهنده قابل محاسبه نیست. |
| بازپرداخت ۲ تا ۶ هفته‌ای | سناریوی شبیه‌سازی‌شده | وام‌های داده ۳۶ یا ۶۰ ماهه‌اند. |
| سود خالص | مازاد اسمی دریافتی‌ها بر اصل وام | هزینهٔ تأمین مالی و عملیات در داده نیست. |

Update the rows to match what is finally done.

### A7. §2.9 Research gap (major)

Restore the BNPL focus without claiming to be first:

> امتیازدهی اعتباری، انتخاب سبد و تعیین نرخ معمولاً جداگانه بررسی شده‌اند. پژوهش [۴۲] نرخ وام را با سهم آن در ریسک سبد پیوند می‌دهد و پژوهش [۴۵] سود و ریسک سبد را با الگوریتم ژنتیک چندهدفه متعادل می‌کند. در مطالعات مرورشده، ترکیب این موضوع‌ها با ویژگی‌های BNPL، یعنی دورهٔ بازپرداخت کوتاه، نبود نرخ ثابت و درآمد کارمزد فروشنده، کمتر بررسی شده است. این پایان‌نامه این ترکیب را روی دادهٔ جانشین و در یک سناریوی شبیه‌سازی‌شده آزمون می‌کند.

### A8. References (major)

**Reference [50] (Baghi).** v3 says the model comparison extends that project's six-model comparison, so **keep the acknowledgement by default** and cite the completed project if you can obtain it. Remove it only if you confirm that this work did not draw on it. Never describe it as this thesis's proposal.

**The proposal's six references.** I checked them against Crossref on 29 December 2026. Do not copy them as written.

| Proposal reference | Result | Use |
|---|---|---|
| Lessmann et al. 2015 | Correct | Cite. It is not the same paper as current [25], Baesens et al. 2003, although the titles are similar. |
| Dastile et al. 2020 | Correct | Cite |
| Thomas, Crook, Edelman 2017 | Book is real, ISBN does not match | Cite the second edition, SIAM, ISBN 978-1-61197-455-3 |
| Fuster et al. | Paper is real, details are wrong. The DOI given opens an unrelated paper on public debt. | *Review of Financial Studies*, 32(5), 1854–1899, 2019, doi 10.1093/rfs/hhz018 |
| Gupta & Li 2022 | **No matching record found.** The DOI opens an unrelated paper on financial advisers. | Do not cite unless the original source is found |
| Kou et al. 2019 | **No matching record found.** The DOI is not registered. | Do not cite as written. A real 2019 paper by Kou and others in the same journal is "Machine learning methods for systemic risk analysis in financial sectors", 25(5), 716–742, doi 10.3846/tede.2019.8740. Confirm whether that was meant. |

### A9. Cover and forms (major)

- Supervisor: دکتر محمدهادی زاهدی, on the inner cover, the approval page and the English inner title page.
- Field and specialization: copy them from the university record. The proposal, progress report and thesis currently disagree. The English line "Information Technology Management" depends on this.

## 6. Guideline B: work that needs analysis

### B1. Profit-risk optimization (critical)

This is the largest gap, and it answers question 2.

| Element | Specification |
|---|---|
| Decisions | The same five parameters. They set each loan's rate and approval. |
| Objective 1 | Maximize the portfolio's expected surplus, using the corrected formula in `work/policy.py` |
| Objective 2 | Minimize the default probability weighted by loan amount among approved loans |
| Customer attraction | Report approval share for every point, with a minimum share as a constraint |
| Price fairness | Report the income-group rate gap for every point, with a maximum gap as a constraint |
| Method | NSGA-II in DEAP with weights `(1.0, -1.0)` |

Do not reuse the profit formula in `run_v2.py`. It overstated observed surplus about five times.

**Feasibility.** I ran a quick check with 1,500 random policies on the 30,000 validation loans. These are not thesis results.

| Objectives | Non-dominated policies |
|---|---:|
| Profit and approval (current design) | 1 |
| Profit and risk (proposal's design) | 26 |

The profit-risk front ran from 3.1% weighted default probability with USD 4.7m expected surplus to 13.3% with USD 43.7m. So a real trade-off exists.

**Warning.** Changing only the approval threshold, with pricing parameters fixed, covered almost the same range (USD 5.4m to 43.8m). The front may come mainly from selection, not from personalized rates. The controls in step 4 test this.

**Steps**
1. Before running, write down the objectives, the constraints and the rule for choosing one point. Suggested rule: the highest expected surplus with weighted default probability no higher than the A–C grade rule (S2).
2. Optimize on validation data only.
3. Evaluate only the chosen point (new strategy S6) and its controls on the test set, once. Call this result exploratory, because that test set has already been used.
4. Compare S6 with S2, S3 and S5, with the threshold alone at contract rates, and with ceiling rates at the same threshold.
5. Repeat with fixed parameters on the customer-reaction grid and the 2015 test.

**Check:** the thesis has a Pareto figure with more than one point. A table of at least five **validation** points shows surplus, default, approval share, return per dollar, Sharpe ratio and rate gap.

**Optional:** add a funding budget, for example 70% of requested principal. The model must then choose between loans, which makes "portfolio" more concrete.

### B2. BNPL scenario (critical)

- Change to four payments over six weeks. Keep the current six-month case as a comparison.
- Base case: 0% customer rate with a merchant fee. Variant: a conditional rate.
- State the time unit in §3.11.2, §4.12.3 and Table 4-9.
- Test lower default probabilities. Among 99,716 small 36-month loans (up to USD 5,000, issued to 2015), 14.3% were finally charged off. Only about 0.5% to 0.6% were charged off with their last payment within two months of issue, or with no recorded payment date. The second figure is an early-default proxy, **not** a BNPL default rate. The two show how much the result depends on this assumption.
- Give the scenario its own main section and mention it in the abstract.

### B3. Performance measures (major)

| Measure | Definition |
|---|---|
| Sharpe ratio | Group loans by issue month. Monthly-cohort return = surplus ÷ principal. Ratio = (mean return − risk-free return over the same term) ÷ standard deviation. State that it is not annualized, and that S4 to S6 are simulated. |
| Composite profit-risk index | Surplus per dollar ÷ default rate |
| Market share | Cannot be observed here. Report approval share and share of requested principal funded, labeled as proxies. |

From the saved results, the composite index is 0.60 for S1, 0.72 for S2 and 0.61 for S3 on observed receipts. The best observed value belongs to the simple grade rule, so report it as it is. Simulated S5 gives 0.89, but this index rises whenever rates rise, so it needs the same caution as S5's profit.

### B4. Fairness (major)

Report the income gap for each Pareto point (B1). Age exists only in the second dataset, so a small age check is possible there. Gender is in neither dataset, so list it in A6.

### B5. Neural network (major)

Add one multilayer perceptron (`MLPClassifier`) to the comparison, using the same split and the same selection rule (validation average precision). If it does not win, the later stages stay as they are. If it wins, rerun them.

### B6. Software output (major)

- One Python module with a function that takes one application and returns default probability, rate, decision and expected surplus.
- Save the trained model, the calibration and the rate tables with it.
- A new applicant has no historical contract rate, so the ±3 point band must be centered on the grade or score base rate. Explain this in the text.
- Measure response time over 1,000 single requests and report the median, the 95th percentile and the hardware. Only then mention real-time use.
- A small API is optional.

### B7. Guides for industry and regulators (major)

- **Appendix «راهنمای عملیاتی»**, one to two pages: required data, training, calibration, choosing a point on the front, monitoring, retraining and stop conditions.
- **A subsection in §5.4 for regulators:** which indicators to request from providers (default by cohort, composite index, approval share, rate gap between groups).
- Keep the revision's cautions in both.

## 7. Needs the supervisor's decision

1. IranDoc record: does it show "Interest Rate", as in the proposal? Older project notes say "Profit Rate". If so, the record needs correcting, not the thesis.
2. Exact field and specialization.
3. Two objectives plus two constraints, or four full objectives?
4. Approval share as a proxy for market share.
5. Definition of the Sharpe ratio, including the risk-free rate.
6. BNPL assumptions: four payments, six weeks, range of default probabilities.
7. The two proposal references that could not be found.

**Obtain the approved copy.** In this PDF, the supervisor, department and faculty approval sections (8 to 10) are blank. Keep the signed version on file.

## 8. Other files to correct

| File | Correction |
|---|---|
| `02_Review_Response_Matrix.md` | B1a and B1b: done. V5: add that the accepted proposal has now been checked. |
| `05_Research_Verification.md` | Add the results for the proposal's six references (A8). |
| Progress report | Some statements no longer match the revised thesis: S5 winning in all 12 cases, the optimized policy being best in every test, and H1 reported only as unsupported, while the re-test found +USD 15.32m. Its Pareto row needs B1, because reporting the old run is not enough. If it was already submitted, send an update. |

## 9. Order of work

1. Get decisions on section 7.
2. A4, A5, A7, A8, A9 (A1 is done).
3. B1, then B3 and B4 on its output.
4. B2 and B5.
5. A2, A3, A6, then Chapters 4 and 5, using the new results.
6. B6 and B7.
7. Corrections in section 8, then rebuild the Word and PDF files.

## 10. Rules for every future change

These apply to anyone editing the thesis, including AI tools.

1. `propozal.pdf` is the only proposal for this thesis.
2. Never change the title. Do not change the aims or research questions without the supervisor's approval.
3. Before editing, find the matching row in section 3. After editing, update its status.
4. If a promised item cannot be done, record it in the section from A6. Do not delete it silently.
5. If a reviewer's advice conflicts with the proposal, keep the proposal's item and adjust the strength of the claim.
6. Never write a result before the analysis has been run.
7. Keep unfavorable results.
8. Keep `propozal.pdf` out of Git. It contains personal contact details.

## 11. Checklist after implementation

- [x] Approved title in all places, in both languages
- [ ] Supervisor, field and specialization match the university record
- [x] Aims and three questions match the proposal
- [x] Chapter 5 answers the same three questions
- [x] Pareto front of profit and risk, with the chosen point and its controls
- [x] Sharpe ratio, composite index and market-share proxy reported
- [x] BNPL scenario in weeks, with the unit stated
- [x] Neural network in the comparison
- [x] Python module, saved model and measured response time
- [x] Operational guide and regulator subsection
- [x] Section on changes from the proposal
- [ ] Confirm whether a completed Baghi report exists. The undergraduate proposal is retained as [54]. Four verified Master’s proposal sources are now [48]–[51].
- [x] No claim that LendingClub results are real BNPL profits
