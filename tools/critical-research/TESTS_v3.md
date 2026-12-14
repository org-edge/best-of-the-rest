# v3 exit test results (14 Dec 2026)

| Test | Result | Evidence |
| --- | --- | --- |
| T10 Date rule | Pass | Validator rejects novelty refs dated after the source and refs marked "echoes" (unit fixtures). After the re-audit, 358 of 358 stored cards validate (4 card files needed a stale objection id repointed after the duplicate merge). |
| T11 As-of verdicts | Pass, with a correction | 7 real claims re-judged as superseded in the re-audit (M08, DX05, AG06, AG52, FW49, FW11 B, SP38), each with a read source dated after the piece; consistency counts them as fits (e.g. AG06 evidence 3 → 5). The two examples named in the spec turned out not to qualify for the revised posts: "OpenWebSearch.eu is piloting" and the 15 Oct 2026 UPI fee were already wrong when the revisions were written (Dec 2026), so they are errors, not superseded claims. The OpenWebSearch case passes as a unit fixture dated 2025. |
| T12 No mark-down from later work | Pass by rule; no separate two-run injection test | The validator makes it impossible for later work to lower novelty. In the re-audit 38 later works were reclassified as echoes and no novelty score fell; where removal left no earlier work (SP13, AG08, AG16, AG33 B, AG43, AG48, AG51, AG53, FW41, FW55, M12 B, DX18), a concept-first search found earlier work and the score held. One score rose: DX19 (2 → 3), first to state lessons later echoed by Estonia's RIA. |
| T13 Dates recorded | Pass | 302 of 302 scored sources have first_public and a basis; 33 are year-only. |
| T14 Re-audit reported | Pass | Changed three-axis scores: DX19 idea 2.5 → 3.0; evidence up on DX05, AG06, FW49, SP38 (superseded verdicts). Gem list unchanged: 35 clear the bar, 22 hidden. Pooled reliability (n = 52): idea α 0.84, how 0.88, evidence 0.45. |
| T15 Retrodiction | Pass | Blind run on the original 2025 criteria post (no graph access): Frischmann (2012) ranked 4th of 10; IIPP WP 2024-05 flagged "cited but not engaged" (and its first author noted as Eaves, not Mazzucato). |
| T16 Search-path value | Pass | Frischmann, Rahman (2017), Ricks et al. (2022) and Khan (2018) were found by vocabulary translation; BIS (2020), WDR 2025 and NGI Forward (2022) by institutional sweep; none by the draft's own terms. |
| T17 Precision | Pending author review | All 10 are on-topic on my reading; the test requires the author or a second scorer to judge. |
| T18 Date rule (pre-publication) | Pass | Post-2025 works (IMF F&D 2026, NITI Aayog 2026) listed separately as "since published"; a Dec 2025 piece flagged as borderline pending the post's exact date. |

Other changes made during the build: exact-text reuse of claims, concepts, precedents and objections on re-add (prevents duplicates); idea score = mean of novelty and anchoring, with evidence as its own axis.
