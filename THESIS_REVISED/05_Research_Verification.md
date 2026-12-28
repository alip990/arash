# Research verification and evidence still needed

References below use the revised numbering. The full old-to-new mapping is in `results/citation_map.json`. This is a targeted check of new sources and disputed statements. Matching a citation to an entry does not verify every claim in the inherited bibliography.

## Checked sources

| Revised item | Check and scope |
|---|---|
| [5] | [Affirm terms](https://pay.affirm.com/terms) document variation by product and creditworthiness. Used only to qualify a universal pricing claim. The terms of one provider do not characterize all markets. |
| [12] | The [CFPB report, figure 3 and surrounding text](https://files.consumerfinance.gov/f/documents/cfpb_BNPL_Report_2025_01.pdf#page=14) identifies the 2022 approval denominator as applications by consumers with subprime or deep-subprime scores, counting counteroffers. This is now explicit. |
| [16], formerly [15] | [Oxford Academic, volume 39, issue 6](https://academic.oup.com/rfs/issue/39/6) and [Crossref record](https://api.crossref.org/works/10.1093/rfs/hhad062) confirm June 2026 and pp. 1751–1784. The revised entry uses the issue year. |
| [32] | [Stein, Journal of Banking & Finance](https://doi.org/10.1016/j.jbankfin.2004.04.008) and [metadata](https://api.crossref.org/works/10.1016/j.jbankfin.2004.04.008) confirm the title, author, 29(5), 1213–1236, 2005. Used for the connection between cutoffs and price decisions. |
| [52] | [CodeSignal dataset card](https://huggingface.co/datasets/codesignal/lending-club-loan-accepted) identifies the CC0 label. The local raw file was matched to the local parquet on six fields for all 1,319,508 retained rows. No claim is made that every historical mirror is identical. |
| [53] | [Public CSV mirror](https://github.com/PhilChodrow/ml-notes/blob/main/data/credit-risk/credit_risk_dataset.csv) matched the local file byte for byte by SHA-256, beginning ce3c6d2167717bf1. Checked the 32,581 records and 32,574 remaining after the supplied filters. This establishes file identity, not original generation or redistribution rights. |
| [54], originally [46] and previously [50] | The local Baghi proposal confirms the project title, student, faculty wording and first enrollment term. The entry cites an undated proposal. No completion year or unknown university was supplied. |

## Unresolved sources and decisions

- Obtain the complete source or catalogue record if the completed Baghi project is to be cited in place of its proposal. The proposal does not independently verify a completed comparison or a 1404 graduation date.
- Confirm exact original package versions from a contemporaneous lockfile or environment export if historical version-level reproduction is required. The supplied requirements file cannot establish them.
- Confirm the official referencing and thesis template rules, particularly online dataset citations, publication forms, English title pages and any required AI-use statement. No official style guide was provided.
- Verify the original search records, search dates and inclusion criteria if claiming a systematic or first-ever contribution. The revised thesis makes neither claim.
- For the remaining inherited sources, compare quotations, exact percentages and study populations with the primary publications before departmental filing. Earlier source metadata can assist, but this revision did not independently verify every historical publication.
- Confirm the usage and sharing conditions of the secondary data, any institutional determination about secondary-data research, and local rules for any future deployment. No approval or jurisdiction-specific legal conclusion is inferred.
- Evidence requirements for new causal, product, economic-profit and lifetime-value claims are in [the student action list](03_Student_Action_Required.md).

## Proposal and methods verification | 29 December 2026

The eight-page Master’s proposal is distinct from the undergraduate proposal in [54]. It supplies the working titles, supervisor, aims and questions. Its sections 8–10 contain no signatures. The official degree record was unavailable. The six records below were checked by identity and publication details. Crossref fields are saved in [source_check.json](results/source_check.json).

| Proposal item | Verification and decision |
|---|---|
| Lessmann et al. | [European Journal of Operational Research](https://www.sciencedirect.com/science/article/pii/S0377221715004208), 247(1), 124–136, 2015. Included as [48]. Distinct from the earlier benchmarking article. |
| Dastile et al. | [Applied Soft Computing](https://www.sciencedirect.com/science/article/pii/S1568494620302039), 91, 106263, 2020. Included as [49]. |
| Thomas, Crook and Edelman | [SIAM second edition](https://doi.org/10.1137/1.9781611974560), 2017. Used print ISBN 978-1-61197-455-3 in [50]. |
| Fuster et al. | The [mortgage lending study](https://doi.org/10.1093/rfs/hhz018) is in volume 32(5), 1854–1899, 2019. Included as [51]. The [supplied DOI](https://doi.org/10.1093/rfs/hhab123) identifies a public debt study. |
| Gupta and Li | The [supplied DOI](https://doi.org/10.1093/jfr/fjac012) identifies a study of financial advisers. The intended work remains unidentified. Excluded pending the source. |
| Kou et al. | [Crossref lookup](https://api.crossref.org/works/10.3846/tede.2019.11139) returned 404. Excluded pending the source. No substitute was inferred. |

Additional methods sources include [Deb et al.](https://ieeexplore.ieee.org/document/996017), 2002, cited as [56], and [Sharpe](https://web.stanford.edu/~wfsharpe/art/sr/sr.htm), 1994, cited as [57]. The cohort grouping, zero and 3% hurdle assumptions, proxy definitions and numerical constraints are choices of this study. No source establishes those choices as required standards.
