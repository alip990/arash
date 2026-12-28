# Independent Master's thesis examination | Arash Baher

**Optimization of Credit Portfolio and Profit Rate in the BNPL Model Using Machine Learning Algorithms**<br>
MSc in Information Technology Management · K. N. Toosi University of Technology · December 2026<br>
**Recommendation — Needs Major Revision**

This report concerns `thesis_v3.docx` and `thesis_v3_preview (1).pdf` in `thesis-final-textes`. I checked the accompanying `bnpl_thesis_code.zip`, including selected code, saved results and data. References below use the **printed page numbers**. Add 19 for the PDF viewer page in the numbered body. For example, printed p. 38 is PDF page 57. Chapter and item numbers appear in English reading order.

I ran the three supplied profit tests, rebuilt the sample indices, verified the aggregate contractual cash baseline, and evaluated one additional policy using the workspace's raw LendingClub CSV after the submitted alignment check. I did not retrain all models or rerun the full optimization suite. Saved results are identified separately from my calculations. I checked selected external claims and references. No institutional marking rubric or mandatory citation guide was supplied.

## A. Overall academic assessment

The strongest contribution is a result that challenges the proposed method. A model can rank credit risk reasonably well and still yield a poor approval rule when the profit calculation is wrong. The student demonstrates this by comparing predicted returns with actual receipts, examining why nearly all loans pass the new screen, and reporting evidence against the preferred policy. This is meaningful independent analysis at Master's level.

The study combines credit scoring, probability calibration, borrower-level pricing, and portfolio evaluation. Its originality lies in the applied comparison of decision rules and the sensitivity of their rankings to measurement and behavior. The submission establishes neither a first-in-field claim nor commercial performance on buy now, pay later (BNPL) transactions. It studies historical personal loans and a constructed short-term scenario.

The central problem is the gap between what the experiment measures and what the thesis claims. The policy is optimized against a measure that overstates contractual cash surplus substantially. Its headline gain is then evaluated using a different measure that assumes borrowers keep the same outcomes when repriced. An additional problem affects the independence of the primary test sample. These issues can change the findings and require new analysis.

### How to read the main findings

All amounts below are millions of US dollars across the 100,000-loan random test book. Intervals are the submitted paired bootstrap intervals from Table 4-6 and `results/v2/hypotheses.csv`.

| Contrast | Difference and 95% interval | What the evidence supports |
|---|---:|---|
| H1, model approval at contract rates minus grades A–C (S3−S2) | −0.32 [−2.53, 2.05] | Observed nominal receipts less funding on selected historical loans give inconclusive evidence of superiority. Economically material differences remain possible in either direction. |
| H2, base dynamic rule minus S3 (S4−S3) | +12.69 [12.23, 13.12] | A positive simulated difference under fixed behavior. The no-grade run gives approximately zero and S4 trails S3 in 9 of 12 response scenarios. |
| H3, tuned rule minus base dynamic rule (S5−S4) | +42.50 [42.12, 42.88] | A large conditional difference between these particular rules. The experiment leaves open how much personalization adds beyond simply raising the rate. |

The precision of the last two intervals describes resampling of a fixed simulation. It cannot establish how real customers would respond.

## B. Chapter-by-chapter evaluation

### Chapter 1 · Introduction and research focus · pp. 1–7

**Strengths.** The problem moves logically from default risk to pricing and borrower response. Section 1-5 gives explicit directional comparisons, and §1-6 acknowledges the proxy data. Linking a classification task to a lending decision gives the research a clear management purpose.

**Major weaknesses and missing elements.** The title implies direct BNPL portfolio optimization. Loan amounts are given, contracts already exist, and the algorithm tunes a common policy. There is no binding capital budget or portfolio dependence model in the main experiment. The phrase “fixed contractual rate” risks implying a common price when S3 retains each loan's distinct historical rate. Research question 1 combines probability estimation with the financial performance of a particular screening rule. H1 tests only the latter. The paragraph on Iranian applications needs local evidence for the prevalence of uniform terms and the projected cost of adoption.

**Minor issues and revision.** In both abstracts (PDF pages 10 and 80), distinguish the source population of 1,319,508 from the 100,000-loan algorithm benchmark and the 400,000-loan policy experiment. State that the $42.5 million is simulated on 100,000 held-out rows. Define the decision-maker, timing, outcome horizon, and profit measure upfront. A defensible title would be *Credit Approval and Interest-Rate Optimization on LendingClub Loans with a Simulated BNPL Application*. “Interest rate” corresponds to the annual rate used in the equations more closely than “profit rate.”

### Chapter 2 · Literature and theoretical framework · pp. 8–15

**Strengths.** The 47-entry bibliography includes foundational theory, empirical credit pricing, profit scoring, customer lifetime value, optimization and recent BNPL evidence through at least 2025. Table 2-1 makes the range of methods accessible. The discussion of adverse selection provides a useful reason to examine behavior.

**Major weaknesses and missing elements.** The review often moves from a study's reported result to a general claim without comparing populations, information available at decision time, or assumptions. Section 2-9 makes universal novelty claims. Section 2-5 itself discusses joint price and portfolio considerations in reference [40]. Explain exactly how the present decision variables, objective and risk constraints differ. Relationship profits and repeat purchases in §2-6 do not establish that one large loan or a high income measures future value.

**Minor issues and revision.** Add a focused comparison of the closest studies covering price variation, take-up, approval, validation horizon and observed versus simulated profits. Include the link between cutoffs and pricing in [Stein (2005)](https://doi.org/10.1016/j.jbankfin.2004.04.008) and distinguish it from the student’s particular combination. Explain why findings on credit card rewards in [16] inform this pricing rule. A concise account of databases, search terms and dates would support a narrower originality claim. A formal systematic review is unnecessary.

### Chapter 3 · Methodology · pp. 16–27

**Strengths.** The student explains dataset choice, excludes direct contract-rate inputs from the default model, places SMOTE inside training folds, and separates calibration from genetic-algorithm validation. Paired resampling is appropriate for comparing policies applied to the same loans. The explicit acknowledgment that take-up equals 50% at zero price change is useful.

**Major weaknesses and missing elements.** The benchmark and main experiment are sampled separately from the same data. The resulting overlap contradicts the independence assurance on p. 19. The loss calculation includes receipts that the term model credits again. The behavioral equations impose responses and cannot identify them from accepted loans. The grade anchor and contractual rate band require information a new lender may lack. See C1–C7.

**Minor issues and revision.** Write out both conditional cash flows, the discount convention, the 0.99 probability cap, the S5 threshold and the approval penalty. Describe how a zero interest rate is handled in the annuity formula. Add a short data ethics statement covering source permissions, privacy, institutional review status if applicable, and risks of using income for discounts. The general student declaration and the group comparison serve different purposes. The available record does not establish whether formal approval was required.

### Chapter 4 · Results and analysis · pp. 28–46

**Strengths.** The results progress from descriptive statistics through calibration and policy comparisons to sensitivity checks. Tables 4-3, 4-5 and 4-6 are particularly valuable together. The student identifies the boundary solution, discloses an almost equally successful random search in the first run, and acknowledges the stronger out-of-time logistic regression AUC.

**Major weaknesses and missing elements.** Several comparisons change both the scoring formula and the selected portfolio. The added value of a risk model, a customer discount, and a search algorithm remains unresolved. The temporal comparison changes eligibility, features and outcome prevalence. The SHAP figure shows magnitudes while the prose infers directions. Table 4-9 transfers long-horizon risk estimates to six installments without a corresponding horizon adjustment.

**Minor issues and revision.** Put sample sizes, approval counts, funding volumes and cash returns next to total dollars. Mark S4/S5 as simulated in each relevant column or row. Indicate the run and objective on every figure, particularly Figure 4-6. Increase the size of legends in Figures 4-5 and 4-7. Add one table holding the approval set fixed as rates change and another holding rates fixed as approval changes.

### Chapter 5 · Discussion and conclusions · pp. 47–52

**Strengths.** The chapter returns to each question and openly discusses failed screening, imperfect profit measures, lack of direct BNPL data, and the limited customer-value proxy. The proposed work on repayment timing and demand follows directly from the results.

**Major weaknesses and missing elements.** Table 5-1 and the final summary overstate the generality of S5. Section 5-3 attributes profit differences to strategies based on similarly accurate boosting models, but the main strategies change the decision rules around the selected model. A comparison of calibrated XGBoost and CatBoost under an identical policy is needed for an algorithm-level conclusion. Section 5-4 makes operational claims about latency, low implementation cost and customer explanations without timing, costing or explanation-quality tests.

**Minor issues and revision.** Replace the statement that the H1 difference was statistically zero with “the interval includes zero.” Separate demonstrated results, conditional simulations and proposals for future deployment. Prioritize a retrospective, monitored evaluation before any customer-facing trial. Specify affordability safeguards, review of unequal outcomes, and criteria for stopping a trial. The recommendations for Iranian platforms should remain hypotheses for local evaluation.

## C. Ten major critical issues, in priority order

1. **The main test set is not independent of model selection.** Reconstructing the submitted splits by original parquet row yielded 14,996 final-test rows in benchmark fitting and 3,682 in benchmark validation. Another 6,274 appeared in benchmark testing. The first two groups matter because `stage2_lc.build_winner` imports the winning family and settings from the benchmark. This is indirect reuse through selection. It does not show that the final estimator was fitted directly on its own test rows or establish the size of any optimism. Reserve the assessment cohort first and run all selection within development data. Fit imputation there too, since `prep_lc.py` currently fills several variables before splitting.

2. **The objective misstates the economics of default.** For charged-off loans, `empirical_lgd` averages the clipped fraction of funded principal left uncovered by total payments. Those receipts already reflect interest. The term model in `v2_profit.price_outcomes` then adds pre-default interest to the default state. For a stylized loan of 100 with receipts of 60 including 10 interest, net loss is 40. Adding the 10 again produces a loss of 30. The student recognizes this on p. 35 but keeps the affected objective. Separate principal, interest and recoveries, or predict net receipts once. Validate on a development cohort before optimizing. Full-term interest on early settlements is a separate, potentially large source of error.

3. **Repriced cash is unobserved, and the “upper bound” is unproved.** Section 3-8-4 rescales interest using scheduled interest ratios and keeps the original outcomes. This cannot identify changes in take-up, default, recovery or early repayment. A rigorous bound on an incremental gain would require restrictions on both policies, including loans receiving lower prices. Use “fixed-behavior scenario” and report conditions under which the ranking reverses. A demand or causal estimate would require additional identifying evidence.

4. **The comparison does not isolate the value of optimization.** S4 and S5 approve 99,953 and 99,954 loans. Their mean rates differ by about 1.99 percentage points. With the discount at zero, its weighting parameter has no effect. My simple rate-ceiling benchmark exceeds S5 on the reported counterfactual measure (see D). This leaves the S5−S4 arithmetic intact but weakens the case for complexity. Compare against a uniform uplift, the ceiling, random search, and a rule omitting customer value under the same objective and constraints.

5. **The population is selected twice.** Only historically originated loans with terminal status are retained. The model cannot evaluate applicants the platform rejected or people who declined its terms. Recent loans that ended early are overrepresented. The 2015 default fraction changes from 20.18% to 14.88% under the maturity filter, which also changes the term mix. Limit the target population to historical originations and use a consistent observation horizon. Describe rejection and early resolution as separate selection mechanisms.

6. **Out-of-time validation does not reproduce the information available at deployment.** The maturity test uses March 2019. A 2014 loan can contribute its final outcome to calibration for a 2015 prediction even when the outcome became known later. Moreover, 60-month loans issued in 2015 cannot mature by March 2019. The AUC change from 0.718 to 0.670 therefore combines time, features and cohort composition. Construct dated training snapshots with available labels, and compare equal terms and horizons. If historical snapshots are infeasible, describe the exercise as a retrospective vintage comparison.

7. **The BNPL scenario changes the payoff horizon without changing the predicted event.** The code retains the original loan PD and LGD for loans up to $5,000, sets six payments, and counts the full scheduled interest even in the default payoff. The 13,531-row test is informative about the assumed formula. It cannot validate six-month default risk. Estimate or vary a six-payment PD and loss timing, identify the fee recipient and refund assumption, and separately report a zero-customer-interest product. Real BNPL data are unnecessary for a clearly bounded simulation thesis.

8. **Customer value and fairness need a stronger interpretation.** Amount and income percentiles are observable characteristics, with no measured retention, future margin or repeat transactions. A positive discount in seven scenarios could reflect how the formula lowers prices, even if the proxy contains no information about lifetime value. Compare with a constant discount and a shuffled index. The income gap changes from −31.3 to +105.5 basis points across policies (p. 45). Check grade, term, amount, residual PD differences and uncertainty within groups before explaining this pattern.

9. **The behavioral grid measures adaptation to known assumptions.** The optimizer is rerun for each of 12 scenarios. An operator facing unknown demand cannot select the corresponding optimum in advance. The common take-up equation changes demand at a given rate difference, while multiplying individual PD directly changes risk. Neither alone demonstrates sorting by hidden borrower type. Evaluate one frozen policy across the grid, distinguish selection from repayment effects, and report worst-case performance and regret relative to scenario-specific tuning.

10. **Statistical precision exceeds the scope of the design.** Paired resampling conditions on fitted models, selected parameters and response functions. It omits selection uncertainty and common vintage shocks. The rule on pp. 5 and 26 also needs the correct direction for superiority. An entirely negative interval would exclude zero and contradict the hypothesis. Specify one primary outcome and contrast, treat other analyses as sensitivity checks, and repeat the main comparison across several development splits or mature vintages.

## D. Detailed examiner comments and verification

### Independent numerical check

I applied a deliberately simple policy to all 100,000 historical test loans. Approve all and set each annual rate to the lower of the contractual rate plus three percentage points and 30%, respecting the 6% floor. I used the thesis's own scheduled-interest scaling for repaid and charged-off loans. The raw-file alignment check matched 1,319,508 rows. The comparison uses the saved S5 aggregate.

| Policy | Approvals | Mean annual rate | Nominal cash surplus |
|---|---:|---:|---:|
| S1, independently recomputed at contract | 100,000 | 13.199% | $43,194,353 |
| S5, submitted simulation | 99,954 | 16.099% | $99,376,869 |
| Approve all at the permitted ceiling, examiner simulation | 100,000 | 16.180% | $100,720,770 |

The ceiling rule yields **$1,343,901 more simulated surplus than S5**. It uses no default score or search. It is an external benchmark outside the five-parameter family, permits 46 additional approvals and uses the cash evaluation criterion, whereas S5 optimizes expected term profit. This is neither a proof of failure within the search family nor an argument for charging the ceiling. It tests whether the evaluation rewards higher prices even without personalization. The student should repeat it under matched approvals, a validated objective and behavioral response.

The companion `examiner_checks.py` reproduces the overlap and ceiling calculations with the submitted dependencies. From the directory containing the script, after extracting the archive, run

```bash
python3 examiner_checks.py /path/to/bnpl_thesis_code /path/to/accepted_2007_to_2018Q4.csv
```

### Specific corrections and questions for the text

| Location | Examiner comment and action |
|---|---|
| Abstracts and pp. 1, 14–15 | Define the product. [Affirm’s published terms](https://pay.affirm.com/terms) describe rates that vary with creditworthiness or product type. Separate interest-free pay-in-four from the broader installment market. This example challenges the broad industry statement but does not settle academic novelty. |
| pp. 17 and 28 | The stated minimum contractual rate changes from 5.32% to 5.31%. The processed file gives **5.31%**. |
| pp. 19–21 and Table 4-1, pp. 29–30 | Label the 25,000-row benchmark test separately from the 100,000-row policy test. The code computes average precision. Name that convention because an interpolated precision–recall area can differ. The validation scores 0.3782 and 0.3776 justify a selection rule, with little evidence for meaningful superiority. |
| §3-5 and Figure 4-3, pp. 20–21 and 31–32 | Isotonic calibration can create ties. Saved AUC changes from 0.71835 to 0.71774 and average precision from 0.38665 to 0.37751. The improved Brier score of 0.14325 compares with about 0.15923 for a constant predictor at the test prevalence, as well as 0.21320 for the raw weighted model. Compare calibrated contenders if claiming the best PD estimator. |
| Equations 3-1 and 3-2, pp. 21–22, Table 4-2, p. 34 | The table compares grades C and F at equal rounded PD. The text correctly cautions that the 13.5-point gap mixes effects. Add a matched illustration holding the anchor and contract band constant. Under clipping or a zero discount, higher value can leave the rate unchanged. |
| pp. 23–24 and 41 | The 14-month statistic uses last payment minus issue month among defaults with a positive interval. Call it a proxy for timing. Discounting interest and loss alone omits the financing cost of outstanding principal. Rename this discount-rate sensitivity or model complete dated net cash flows. |
| Figure 4-4, pp. 32–33 | The plotting function uses mean absolute SHAP on the first 2,000 test rows. It cannot establish sign, monotonicity or freedom from spurious signals. Add signed plots, explain the model output scale, and distinguish the raw score from the calibrated PD and final price. |
| Table 4-3, p. 35 | The $1.81m S1 figure comes from the original outcome-based payoff using observed labels in `stage2_lc.realized_profit`. The $214.75m term figure is an expectation. For the latter, substituting realized outcomes still gives $212.47m versus $43.19m cash, implicating the payoff model. Report both statistics for both formulas on a common portfolio. |
| Tables 4-4 to 4-6, pp. 37–39 | Mark the amount weight inactive when the discount is zero. S3 approval changes from 67.707% to 99.600% across runs. Its nominal surplus changes from $60.98m to $44.18m. Give the earlier S3−S2 cash contrast a paired interval before drawing a general conclusion about screening. |
| Table 4-5, p. 38 | Using saved volume inferred from expected profit divided by ROI, nominal surplus per funded dollar is about 4.31% for S2 and 3.10% for S3. Show this alongside totals. These are unannualized returns over differing terms. |
| Tables 4-7 to 4-9, pp. 40–44 | The no-grade run also switches to FICO-based rate anchors. A two-by-two comparison would separate the feature from the pricing anchor. In the BNPL discussion, S5 has the highest approval among S3–S5. S1 always approves 100%. |
| pp. 45–46 | The Pareto search optimizes on validation and evaluates the resulting policies on test. State this sequence. The single distinct outcome concerns the searched family. S2 approves 75.48%, so the statement that all strategies approach 100% is too broad. Document the provenance of the second dataset and evidence for the “partly synthetic” characterization. |
| Appendix A, pp. 53–54 | Remove the instruction to add versions. The supplied requirements file is unpinned and acknowledges that original versions were not recorded. Record a verified rerun environment. Correct the path for the cash counterfactual to `code/run_v2.py`. The packaged `run_all.sh` includes the new analysis. Bootstrap uses seed 7 and the original random search defaults to 123, qualifying the blanket seed-42 statement. |
| References, pp. 58–60 | Numeric citations are generally traceable. Entry [46] retains `[نام دانشگاه]`. Entry [15] combines 2023 with issue details for [June 2026, volume 39(6)](https://academic.oup.com/rfs/issue/39/6). Distinguish online-first and issue dates consistently. Add stable dataset citations for both inputs. |
| PDF pages 1, 3–5, 8–9, 80 | Complete the specialization and supervisor fields, remove template instructions, and check the isolated date on PDF page 4. In English, “has grown rapidly” is more formal than “has grown fast.” Replace “it still charges” with a named provider or product. Use “estimated” for model outputs and “observed” for historical receipts. |

The Persian prose is generally intelligible and the five-chapter sequence coherent. The main writing weakness is a repeated shift from conditional evidence to categorical statements. Use separate terms for lender approval, customer take-up and actual origination. Keep rate differences in percentage points or basis points. Check bidirectional display of negative intervals at publication size and retain the useful bilingual glossary.

## E. Questions for the thesis defense

1. What decision would a lender actually make with this model, and which inputs would be available before quoting a first price?
2. Which conclusions survive if the study population is defined strictly as historically funded LendingClub borrowers?
3. How would you redesign the two sample draws so that model comparison cannot use any final-test loan? Which results could change?
4. Why select on average precision when approval depends on absolute PD? How would you compare two calibrated models near the break-even threshold?
5. Using a loan of 100 with total receipts of 60 including 10 interest, derive the default payoff under both implementations. How would you handle recoveries after charge-off?
6. Why does the term-aware model still show roughly $212 million on S1 when actual default labels replace predicted probabilities? Which part of the error can better PD calibration resolve?
7. How do you reconcile the earlier S3 cash surplus of $60.98 million with the later $44.18 million? Design a comparison that isolates a change of approvals from a change of valuation.
8. Under what assumptions is the difference between two fixed-behavior policy values an upper bound on the actual incremental gain? Can you construct a counterexample?
9. A ceiling rule exceeds S5 in the examiner simulation. Which claims does that challenge, and what would be the fairest controlled comparison?
10. When the customer discount is zero, what information about the amount weight can the optimization recover? What would establish incremental predictive value for this index?
11. How would you distinguish riskier applicants self-selecting into a loan from the same borrower being more likely to default because payments increased?
12. Which 2014 observations could have supplied known repayment outcomes on 1 January 2015? How would you redesign calibration if few were available?
13. What evidence would justify transferring a 36- or 60-month PD to six installments? How sensitive is the merchant fee required for break-even to that assumption?
14. How could S5 generate a positive income-related rate gap when its direct value discount is zero? What evidence would make you restrict deployment?
15. If a reader could retain only one original result from this thesis, which remains credible without real BNPL data, an estimated demand curve or a claim of genetic-algorithm superiority?

## F. Final academic evaluation

**Needs Major Revision.** I would return the thesis for substantive re-examination before recommending acceptance.

| Master's-level expectation | Judgment |
|---|---|
| Disciplinary knowledge | Demonstrated across credit scoring, calibration and operational decision rules. More precision is needed about adverse selection and contractual cash flows. |
| Research competence | Substantial implementation and transparent supporting work. The sample design compromises the main confirmatory comparison. |
| Independent critical thinking | Strongest in identifying the failed profit measures, the unstable advantage of S4 and the near-equivalence of random search. |
| Methodological understanding | Partly demonstrated. The student identifies several assumptions but continues to use a materially biased objective and overinterprets conditional intervals. |
| Original contribution | A defensible applied contribution is within reach through an analysis of how profit measurement changes approval and pricing results. |
| Presentation | Readable overall. Several statements, tables, references and administrative pages require correction. |

An unsatisfactory verdict would understate the working implementation, diagnostic work and candid negative results. A satisfactory verdict would overlook problems capable of changing the central policy ranking. The standard for acceptance is a valid, reproducible answer to a bounded research question. A new machine-learning algorithm, a production system and a live pricing experiment are unnecessary.

## G. Priority revision recommendations

| Priority | Required work | Evidence of completion |
|---|---|---|
| 1 · Before rerunning | Narrow the title and claims. Define the population, outcome window, primary profit measure and hypothesis directions. Reserve evaluation data before all selection. | A one-page analysis specification, dated cohort diagram and automated zero-overlap checks. Account for prior exploration if a completely untouched sample is unavailable. |
| 2 · Before optimization | Reconcile paid principal, interest, recoveries and prepayment. Separate observed cash, model expectations and repricing assumptions. | A loan-level reconciliation and development-set validation by grade, term and vintage, with residual bias quantified. If prediction remains poor, make the model failure the main finding and label optimization exploratory. |
| 3 · Main rerun | Refit the benchmark, calibration and policy on the revised splits. Use comparable maturity windows and available labels. | Updated Tables 4-1 and 4-3 through 4-6 with fixed-book comparisons, paired intervals, funded amounts and per-dollar returns. |
| 4 · Establish added value | Evaluate the rate ceiling, constant uplift, no-discount policy and random search under matched assumptions. Freeze a policy before varying behavior. | A table separating selection, repricing, personalization and search effects. Report any simple policy that matches or exceeds the tuned rule. |
| 5 · Bound generalization | Vary short-term PD, default timing and fees. Clarify fairness, privacy, borrower protection and the limits of local transfer. | A clearly labeled BNPL scenario table, a risk-adjusted group comparison with uncertainty, and a concise ethics statement. |
| 6 · Final submission | Align both abstracts, Chapter 5 and the title with the revised evidence. Correct the diagrams, bibliography, forms and reproduction appendix. | A clean PDF, an environment record for the rerun, archive-relative commands and a map from reported tables to saved outputs. |

**Decision criterion for re-examination.** The student should be able to explain which changes in profit arise from observed repayment histories, which arise from a change of selected loans, and which are generated by assumptions about new prices. A well-supported finding that the optimized rule adds little would be a successful Master's contribution.
