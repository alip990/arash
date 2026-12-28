# Final quality control

**Readiness** — Suitable for academic review by the student and supervisor. Formal submission remains conditional on personal details, official forms, disclosure and institutional approval of the title and presentation. The present evaluation is an implementation check, not an independent degree award.

## Review criteria

| Criterion | Finding after revision | Open limitation |
|---|---|---|
| Title and focus | The title identifies the observed lender and a separate simulated product. The three questions map to decision contrasts. | Confirm any change to the registered title. |
| Abstract and introduction | Both abstracts state the original draw sizes, selection overlap, corrected sample and conditional results. | The original and revised experiments use different populations. Their totals cannot be compared as treatment effects. |
| Literature | The argument distinguishes relationship income, risk pricing, lending cutoffs, portfolio dependence and merchant revenue. Added and disputed records have a verification trail. | Targeted review only. Inherited empirical claims still warrant source checks. |
| Methods | A new model selection sample is nested in fitting, original random draws are excluded, imputation is fitted in development and calibration is separate. Net default receipts enter once. | Prior use of the same database, terminal-outcome selection and the absence of dated information prevent external or fully prospective validation. |
| Results | Matched cash books, signed contributions, per-dollar ratios, temporal and behavior checks distinguish the mechanisms. An alternative ceiling rule outperforms S5 on the same book. | Intervals are conditional. The month bootstrap includes few periods in the time sample. Scenarios cannot recover unseen behavior. |
| Discussion | Volume, price changes and an unexpected reversal between average and weighted interest are addressed. No causal inference from signed contributions or conditional group gaps. | Generalization to another lender, affordability and customer welfare remain open. |
| Conclusion | All three questions receive bounded answers. Results contrary to the proposed rule are retained. | An actual BNPL return, identification of optimal rates and proof of superiority of a search method remain unsupported. |
| Presentation | The layout, equations, footnotes, Persian main text, English abstract and both appendices are retained. The official template pages are provisional. | Rendering was done with LibreOffice using Vazirmatn and Liberation Serif as substitutes. Native Word pagination can differ. |

## Verified execution

- The supplied baseline tests all passed. A second execution from the local raw CSV through the supplementary benchmark, decision analysis, behavior grid, price decomposition and signed contributions produced 24 exact checksum matches (23 CSV files and one text output). See work/replay.log and work/before.sha256. This comparison excludes the subsequent seed study, graphical files, Word and PDF.
- The separate stability study produced nine distinct configurations, comprising five development partitions and five search seeds with one common reference run. CatBoost was held fixed for this sensitivity study. It was not a repeat of feature and model search for every seed.
- The split assertions check the outer assessment against historical random draws and all development stages in the main analysis. The separate temporal test intentionally uses eligible vintages rather than excluding historical rows. Their dependence is stated in Chapter 3.
- For both corrective cohorts, all four stored differences reconcile to policy totals. Historical cash at contract equals the simulation at zero price change for S1–S3. Matched ceiling and S5 books use the same approval mask. Totals reconcile by grade and year. The original and corrective frozen rules each lead in five of twelve response scenarios. Nine short-horizon cases were computed.
- The original Word file remained byte-identical to its archived copy. Source data checksums passed. Every XML part in the revised Word archive parsed. All six native equation objects, 28 footnote references, 13 image references, three live index instructions and four section property elements are retained. Three chapter tables were added.
- The rendered PDF contains 87 nonempty pages. The numbered body runs consecutively from 1 through 67, beginning at PDF page 18. The cached Word indexes correspond to 92 contents entries, 20 table captions and 10 figures. All 51 numbered reference entries are cited. Structural matching does not certify publication metadata or institutional style.
- Visual checks covered the front matter, abstracts, equation layout, signed plot, key interval tables, new model and policy tables, implementation appendix and references. The rendering pass corrected the isolated date, inconsistent Persian abstract font, split comparison tables and narrow model column. The last part of the conclusion extends onto a lightly filled page. After replacing the forms, recheck native page breaks.

## Consistency findings and remaining risk

The earlier inconclusive H1 and supplementary positive H1 refer to different samples and rules. The two H2 intervals use different resampling units. The apparently conflicting 12/12 and 5/12 results use different information at decision time. These differences are now labeled. Nominal cash return is unannualized. Fitted policy value, simulated surplus and realized receipts are kept distinct. No unresolved contradiction was detected in the recomputed central estimates. The older tables remain historical evidence and their entire original search was not replicated.

The [response matrix](02_Review_Response_Matrix.md) records 51 fully implemented and 14 partially implemented items. The counts apply to the 65 mapped items from the available material. They are not a percentage grade. No claim is made about the six unavailable reports. See [student actions](03_Student_Action_Required.md) and [source verification](05_Research_Verification.md) for what remains.
