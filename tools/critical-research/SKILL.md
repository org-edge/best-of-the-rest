---
name: critical-research
description: Score a paper, post or report on the merit of its idea, independent of author, venue or popularity, with a verified evidence check and a scorecard in which every score is explained and traceable; build a per-domain knowledge graph of claims, concepts, precedents and objections. Use when asked to critically review, assess or score research or an argument, or to scan a domain for under-read "best of the rest" ideas.
---

# Critical research (v3)

The aim is a judgement that is right and defensible: anyone should be able to see why a piece scored what it did, and challenge it on the records. Read `references/rubric.md` before scoring, and `references/ontology.md` before working with a domain graph.

## Hard rule: full text only
Score a source only if you have read its full text, whether from the original, a preprint, an author copy, or a PDF the user supplies. If you can only see an abstract or a paywall, run `cr.py unread DIR ID "reason"` and move on. Never score from an abstract. The user can add PDFs to the domain folder to unlock paywalled items.

## Domain setup
A domain is a folder, e.g. `domains/ai-governance/`, holding `graph.db`, `candidates.csv`, the scorecards in `cards/` and its reports.
```
python3 scripts/cr.py init domains/<slug>
python3 scripts/cr.py load domains/<slug> domains/<slug>/candidates.csv
```
`candidates.csv` columns: `id,domain,title,author,year,url,venue,venue_type,pop_metric,pop_value,pop_tier,pop_verified,fulltext_url,fulltext_ok,notes`.

## Paper check, step by step

1. **Read the source in full** from `fulltext_url`. If you can't, record it as unread (above). **Date it:** record `first_public`, the date of the first public version (preprint, working paper or original post, not a later edit or journal version), and `first_public_basis` (e.g. "SSRN v1", "Substack post date"). Use YYYY if nothing finer can be found. Everything below is judged as of this date.
2. **Find the load-bearing claims (1 to 5):** the claims whose failure would sink or badly weaken the conclusion. Include key examples, statistics and causal claims. Choose claims by how much the argument rests on them, never by how easy they are to check. If you can't check one (a fetch limit, a dead link), keep it and mark it unverifiable. If a tool limit stops checking altogether, stop scoring and report it; never drop claims to finish.
3. **Reuse before you re-check.** Run `cr.py find DIR claims "<keywords>"`. If the same claim is already in the graph with a verdict, reference it (`"ref": "CL-0012"`) and give no verdict. Only re-check it if you have new evidence that changes the verdict; then give the new verdict and the sources you read.
4. **Check new claims outside the paper, as of first_public.** Search for the original source and for contrary evidence or alternative explanations. Judge the claim against what was knowable at first_public: give each evidence source its `date`. Give a verdict (fits, overstated, misused, contradicted, unverifiable, superseded) and a one-line note. Use **superseded** when the claim fitted the evidence at first_public but later events or evidence changed it; it counts as fits and is listed as an update note. Optionally add `current_verdict` for an author updating a living document; it never affects the score. Never mark a claim down for something that happened after first_public. List sources tagged `supports`, `contradicts` or `context`, with `"read": true` only for pages you opened. Every verdict except unverifiable needs at least one source you read.
5. **Note whether the paper engages the main contrary evidence** (`contrary_engaged`).
6. **Lineage and novelty.** Run `cr.py find DIR concepts "<keywords>"`. Link the source to concepts it proposes, extends, critiques or merely describes, reusing existing concept ids. Search for the nearest prior work **by concept, not by the source's own terms**: follow the concept-first search in "Prior-work check" below. Record each prior work with its `date` (first public version). Only work dated before first_public can count against novelty; work from the same year with no finer date is `contemporaneous` and cannot by itself push novelty below 3. Later work that repeats the idea goes in with `"relation": "echoes"`: it never lowers the score, and reports may note the source was first. Score novelty against the earlier work and the graph, never against the paper's own claim to be new.
7. **Precedents and objections.** Run `find ... precedents` and `find ... objections`, and reuse ids where they match. Mark each precedent `apt` true or false. List the main objections, including the strongest one the paper missed, and mark each `resolved` only if the paper answers it.
8. **Score** novelty, anchoring, mechanism and resilience (1 to 5), each with a one- or two-sentence reason and refs to the scorecard's records. Consistency is computed by the script.
9. **Red flags** only with records that show them. **Style** in one line (not scored).
10. **Store it:** `python3 scripts/cr.py add DIR cards/<ID>.<scorer>.json`. If the result is INVALID, fix the records. Never weaken a rule to pass.

Quotes must be under 15 words. Author, venue, length, polish, citation count and style never move a score.

## Scorecard template
```json
{
  "source_id": "AG07", "scorer": "A", "read_depth": "full", "first_public": "2023-06", "first_public_basis": "arXiv v1",
  "claims": [
    {"id": "C1", "text": "claim as the source uses it", "kind": "statistic", "use": "why it matters to the argument",
     "verdict": "fits", "note": "one line",
     "sources": [{"url": "", "title": "", "date": "2022-11", "stance": "supports", "read": true}]},
    {"id": "C2", "ref": "CL-0012", "use": "reused check"}
  ],
  "contrary_engaged": false,
  "prior_work": [{"id": "P1", "title": "", "url": "", "date": "2019", "relation": "how the source differs", "source_ref": "AG03", "found_by": "vocabulary"},
                 {"id": "P2", "title": "later piece saying the same", "url": "", "date": "2025-02", "relation": "echoes"}],
  "concepts": [{"id": "K1", "ref": "K-0004", "relation": "extends"},
               {"id": "K2", "name": "new concept", "description": "", "relation": "proposes"}],
  "precedents": [{"id": "A1", "name": "", "kind": "institution", "apt": true, "note": ""}],
  "objections": [{"id": "O1", "text": "", "resolved": false, "raised_by_paper": true, "how": ""}],
  "quotes": [{"id": "Q1", "text": "under 15 words", "where": "section"}],
  "flags": [{"flag": "selective_evidence", "reason": "", "refs": ["C2"]}],
  "scores": {
    "novelty":    {"score": 3, "reason": "", "refs": ["P1", "K1"]},
    "anchoring":  {"score": 3, "reason": "", "refs": ["A1"]},
    "mechanism":  {"score": 3, "reason": "", "refs": ["Q1"]},
    "resilience": {"score": 3, "reason": "", "refs": ["O1"]}
  },
  "style": {"description": ""}
}
```
Any concept, precedent or objection can take `"ref"` to an existing graph id in place of `name`/`text`.

## Prior-work check (before publishing, and for every novelty score)
Search by **concept, not terminology**. Closest prior work often uses a different vocabulary from the piece in hand. A paper on "algorithmic management", for example, may have its closest prior work filed under "electronic performance monitoring", "labour process theory" or "scientific management", and a search on its own term will miss it.

1. **Extract the ideas.** State the piece's 2–4 core ideas and mechanisms, each in one plain sentence with the piece's own terms and labels removed (e.g. not "the GigScore framework" but "a way to measure how much control an app-based employer exerts over workers").
2. **Translate into neighbouring fields.** For each idea, list how economics, law, political science, sociology, public administration and engineering would name it (for the example above: employer control, monitoring, managerial prerogative, the employment relationship test, principal–agent theory, workplace surveillance). Search with those terms, not the piece's.
3. **Snowball.** From the piece's own references, follow what they cite (backward) and what cites them (forward), one level each way. Prefer works cited by several of them.
4. **Institutional sweep.** Identify the research centres, think tanks and multilateral bodies most active on each idea, and check their publications.
5. **Graph lookup.** Match each idea against concept nodes in any domain graph you hold (`cr.py find DIR concepts`), unless told not to.
6. **Date filter.** Keep only work first published before the piece's date as prior work. List later work separately as "since published" (echoes).
7. **Report** the closest 5–10: date, one-line overlap, what the piece adds or must add beyond it, how it was found (`terms`, `vocabulary`, `snowball`, `institution`, `graph`), and whether the piece already cites it. Mark a work **cited but not engaged** when it appears only in the reference list and the argument never discusses it: that is a gap too.

For a pre-publication check the output is that report. For a novelty score, the same search feeds `prior_work`.

## Domain scan and the gems report
1. Build `candidates.csv`. Mix channels (journals and reports, Substack, Medium, blogs) and spread popularity: about a quarter well known, a quarter middling, half low-visibility. Don't filter for quality. Confirm full-text access for each source.
2. Score every readable source. Have a second scorer independently rescore a random 20% to check reliability (`cr.py agree`).
3. Analyse: `cr.py stats` (quality vs popularity), `cr.py gems DIR 3.75 2` (best of the rest: strong idea, tier 1–2, no flags).
4. Write the **gems report**:
   - the shortlist, with explained scorecards;
   - why each piece is under-read;
   - the domain map (main concepts, lineage, open objections, claims repeated without verification);
   - the method and its limits, including how many sources were excluded as unread.
5. `cr.py export DIR OUT` writes Neo4j-ready `nodes.csv` and `edges.csv`.
