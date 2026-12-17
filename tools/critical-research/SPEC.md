# Critical research skill — specification

## v8 changes (ideas and lineage) — pilot passed; approved to scale 17 Dec 2026

### Use case update
A reader new to a domain wants to know its ideas, not just its texts: what each idea is, who put it forward first, how it has spread and whether it is settled practice or still emerging. The maintainer wants to see how ideas travel, including across fields, and whether the shape of an idea when it first appears says anything about whether it is later taken up. The v7 pilot showed that ideas can be extracted reliably one by one, but that "new" is rare and most progress is extension, so ideas are tracked as a lineage rather than judged only by a novelty threshold.

### Specification
- **Idea.** A concept node in the topic ontology that is an institution, mechanism, design method or operational concept (not a value or a topic label). Near-duplicate concepts are merged into one idea, with the merge logged (pilot finding: e.g. K-0877 and K-0881 are the same threshold-lottery idea).
- **Origin.** The earliest public statement of the idea, found by a concept-first search outside the graph (at least two searches, in this field and others), not just the earliest piece in the graph. Recorded: originator, year, source URL, and whether it was borrowed from another field (`cross_field`: source field named). If the graph's earliest piece is later than the searched origin, both are shown.
- **Boundary.** Each idea records what it is not: its nearest neighbour idea and the difference (pilot finding: some 'partial randomisation' adoptions were really the broader threshold lottery).
- **Lineage.** Uptake is counted from the graph AND from outside search, recorded separately (pilot finding: the graph undercounts established ideas). From the graph's dated links: pieces that propose, extend, critique or describe the idea, by year; distinct author groups; first adoption in practice where a precedent exists (an institution or programme actually using it, with date and source).
- **Maturity score (1–5) and class.**
  - 1: first stated within about 2 years; one author group; no use in practice.
  - 2: two or three author groups, or under about 5 years old; pilots at most.
  - 3: extended by three or more independent author groups; at least one pilot or adoption; the idea is still changing shape (recent extensions alter it materially).
  - 4: extended by five or more groups over five or more years; adopted in practice in two or more places.
  - 5: standard practice: codified in law, standards or official guidance, or widely adopted; new work only refines it.
  Class: 1–2 `emerging`, 3 `evolving`, 4–5 `mature`. Each score cites its counts and adoption sources. `contested` is a separate flag when critiques in the graph are at least as many as extensions.
- **Adversarial check (mandatory).** A second, independent agent is given only the idea, the claimed origin, the merges and the maturity rationale, and tries to overturn them: find an earlier statement (in any field), show a merge joins distinct ideas, or show the maturity evidence is wrong. Each item is recorded as `upheld` or `revised`, with sources.
- **Provenance wording.** Origins are shown as "Earliest known statement (as of <date>)", never as "first" or "invented by". Each idea page says the record is open to correction and links to a GitHub issue template for submitting an earlier source; accepted submissions go through the same adversarial check and are credited in the change log.
- **Open data.** The ideas are published in the repository as key ideas: `data/ideas.csv` (one row per idea) and `data/lineage/<id>.json` (full record with sources, precursors, adoption, maturity rationale and the adversarial verdicts), under the same CC BY 4.0 licence.
- **Display.** A per-topic "Ideas" section: idea, one-line description, origin (who, year, cross-field if so), maturity, adopted where, number of pieces, and a link to the clearest statement of it in the list. Each idea links to its lineage record. This complements the canon (texts) and best summaries (maps).
- **Independence.** Maturity and uptake are reported, never fed into idea, how or evidence scores; uptake is not merit.
- **Later (analysis, not display):** whether features at origin (cross-field, how and grounding of the first statement) are associated with later uptake. Reported with sample sizes and the coverage-bias caveat.

### Exit tests (pilot on 6 ideas)
- **L1 (origin):** for each idea the searched origin is documented with a source; where the graph's earliest piece differs, the gap is shown.
- **L2 (merges):** every merge of near-duplicate concepts is logged and checked by a second scorer; no two distinct ideas are merged.
- **L3 (maturity):** every score has a rationale citing counts and adoption sources; the maintainer agrees with the class for at least 5 of 6.
- **L6 (adversarial):** every origin, merge and maturity score has been through the adversarial check; any revision is applied and shown with its source.
- **L4 (traceability):** every lineage entry links to a dated source.
- **L5 (independence):** graph scores unchanged.

## v7 changes (innovations, pilot)

### Use case update
A reader, or an author, wants to find the genuinely new ideas in a field — a new institution, mechanism, design method or concept — even when they sit inside a piece that is mostly synthesis. Piece-level novelty can't do this: one score for the whole piece lets the evolved material wash out the new part, and a new idea that rests on misused evidence looks as good as one that rests on solid ground. v7 isolates each new idea a piece proposes and validates it on its own: is it new, does the piece say how it would work, and is it built on traceable foundations that aren't misused. It complements best summaries (v5): summaries are pieces that map the field well; innovations are ideas that move it.

### Specification
- **Innovation claim.** A proposal the piece itself puts forward that is specific enough to build, adopt or test: an institution, a mechanism, a design method or procedure, or a concept with operational content. Not a goal, a finding of fact, a critique or a restatement of a source. Up to 3 per piece, the most specific ones the piece presents as its own or develops beyond its sources; each with a short quote and location. A piece may have none.
- **Novelty class (per claim).** From a concept-first prior-work search (at least two searches in other terms than the piece's own), counting only prior work dated before the piece's first_public:
  - `new` (5): no precedent found in this field or any other;
  - `transplant` (4): an established idea from another field, applied to this field for the first time as far as the search finds;
  - `extension` (3): develops an idea already in this field, with a named new part;
  - `known` (1–2): already in this field (2 if a minor variant).
  Each claim records its nearest prior work with date and URL, and for `extension` the new part.
- **Revised pieces (pilot finding).** A claim that first appears in a later revision of a piece is dated by that revision (`claim_first_public`), not by the piece's first publication, so a revision can't borrow an earlier date for a new idea.
- **How (per claim).** Mechanism and resilience, 1–5, using the v3 anchors but judged for this idea only (its own objections, not the piece's).
- **Grounding (per claim).** Anchoring 1–5 for the precedents the idea relies on, plus a foundations check: the 1–4 load-bearing premises the idea depends on, each with its source and a verdict (fits, overstated, misused, contradicted, unverifiable, superseded). Foundations are `solid` (all fit or superseded, each traceable to a source), `weak` (any overstated or unverifiable) or `failed` (any misused or contradicted).
- **Status.** `validated` when novelty ≥ 4, how (mean of mechanism and resilience) ≥ 3, anchoring ≥ 3 and foundations solid; `needs how` when novelty ≥ 4 and foundations solid but how < 3; `needs grounding` when novelty ≥ 4 and anchoring < 3 or foundations weak; `rejected` when foundations failed; otherwise `not new`. Extensions are recorded but not listed in this release.
- **Independence and blindness.** The innovation scorer reads the full text and is not shown the piece's existing scores, popularity or author status. Innovation results never change the piece's idea, how or evidence scores.
- **Storage (pilot).** One JSON card per piece in `innovation_pilot/cards/<id>.I.json`; checked by `innov.py check` and tabled by `innov.py table`. No writes to graph.db until the pilot is approved.
- **Display (after approval).** An "Innovations" section per topic listing each validated idea in one line, the piece it comes from, its class (new or transplant), how and anchoring scores, and a link to its card. Ideas needing how or grounding are listed beneath, labelled.

### Exit tests (pilot of 50: 48 stratified from the graph plus the maintainer's two DPI posts, scored blind)
- **I1 (extraction agreement):** a blind second scorer on 10 pieces identifies the same top claim (same idea in substance), or both find none, in at least 7 of 10.
- **I2 (scoring agreement):** for matched claims, the novelty class matches in at least 70%, and how is within 1 point in at least 70%.
- **I3 (controls):** at most 1 of the 7 listed summaries yields a validated innovation.
- **I4 (recovers what novelty missed):** at least 3 pieces with piece-level novelty ≤ 3 yield a validated innovation; and not every piece with novelty ≥ 4 does (the measure is not a relabel).
- **I5 (traceability):** every card passes `innov.py check`: each claim has a quote and location, a nearest prior work with date and URL (or a recorded search showing none), and every foundation has a source and a verdict.
- **I6 (foundations bite):** no claim with a failed foundation is validated (enforced by the checker), and the pilot report lists any such claims.
- **I7 (dating):** no prior work dated on or after the piece's first_public lowers a novelty class.
- **I8 (independence):** idea, how and evidence scores in graph.db are identical before and after the pilot.

## v6 changes (collections)

### Use case update
Some arguments live in more than one text: a book that is closed plus the author's own open articles, essays and talks on it, or a series of closely related posts by one author. Scoring each text alone either misses the argument (when the main work can't be read) or splits it into thin pieces. A reader needs to see the individual texts and one judgement of the argument they make together.

### Specification
- **Collection.** A named group of texts by the same author (or co-authors) that set out the same core argument. Two kinds: `closed-main` (a main work that couldn't be read, plus the author's open texts on it) and `series` (related open texts, all readable). Stored in tables `collections(id, kind, title, main_work, author_key, note)` and `collection_items(collection, source_or_work, role, first_public)`, where role is `main`, `author-text` or `about` (reviews and summaries by others).
- **Membership.** An author text joins a collection only if it is by the same author or co-author and a scorer confirms it argues the same core idea (not just the same topic). Reviews and others' summaries are `about` items: linked for readers, never scored as part of the collection.
- **Aggregate score.** A separate scorecard for the collection, scored as one argument from all its author texts together, with every reason citing the item it came from. It is not an average of the item scores. Its first_public date is the earliest author text, except that a `closed-main` collection is dated by its main work (the argument dates from the book, even if the open texts came later); novelty is judged from that date. Items keep their own scorecards unchanged.
- **Display.** Topic pages show the collection as one row with its aggregate scores and the items listed underneath with their own scores. A `closed-main` row says the main work "was cited but not available for analysis; scored from N author texts (years)". In this release collections are shown in their own section and in the canon row of their main work; they don't enter the gems or runners-up tables (a closed book's popularity isn't recorded, so "hidden" can't be judged fairly). An item that is itself a gem is still listed as one.
- **Canon "about it" column.** Every canon work without a score gets the note "cited but not available for analysis" and, where one exists, a link to a substantial open review or summary (`about` item).

### Exit tests
- **C1 (closed-main):** collections are built and scored for Frischmann (*Infrastructure*), Pahlka (*Recoding America*) and Landemore (*Open Democracy*), each from at least one author text, with the book marked not available.
- **C2 (no borrowed credit):** no reason in a collection scorecard cites an `about` item.
- **C3 (items unchanged):** item scorecards are identical before and after collections are added.
- **C4 (series):** at least 3 `series` collections are found across the graph, each confirmed by a scorer as one argument; a sample of 3 same-author pairs that are *not* the same argument is rejected.
- **C5 (dating):** every `series` collection's first_public equals its earliest author text; every `closed-main` collection's equals its main work's.
- **C6 (display):** every collection row shows its items, and every `closed-main` row carries the "not available for analysis" wording.

## v5 changes (best summaries)

### Use case update
A newcomer to a topic wants one or two pieces that lay out the field's main works, ideas and disputes fairly, so they can come up to speed before reading the canon and the gems. Good reviews, handbooks and overviews do this well but score low on idea and how by design: they restate rather than propose. The idea, how and evidence scores stay as they are; a separate coverage measure finds the summaries worth reading first.

### Specification
- **Field map (frozen per topic).** At scoring time each topic's field map is written to `data/fieldmap_<topic>.json` with its date: the canon (up to 20 works), the main ideas (concepts linked by two or more pieces, top 15) and the main unanswered objections (top 8). Coverage is always judged against a named field-map version.
- **Screen.** Only likely summaries are scored for coverage: pieces whose title, venue or notes mark them as a review, survey, overview, handbook, guide, primer, introduction, "state of", literature review or explainer, plus any piece a scorer flags as mainly a summary. The screen list is kept in `data/summary_screen.csv` with the reason each piece was included.
- **Coverage card.** The scorer reads the piece and, for each field-map item, records `fair` (represented accurately), `misrepresented` (present but distorted) or `absent`, with a location and a short note. Coverage = fair items ÷ field-map items. Stored in table `coverage(card, source, topic, fieldmap_date, item_kind, item_id, status, location, note)`. The piece's existing evidence score supplies accuracy on its own claims.
- **Summary class.** A piece is listed under "Best summaries: start here" when the coverage scorer judges it mainly a summary (`is_summary`), coverage ≥ 0.20, no item misrepresented more than once, evidence ≥ 4 and no red flags. A piece's own entry in its field map is excluded from its coverage. The section shows up to 3 per topic, ranked by coverage, with coverage %, year and evidence. Popularity doesn't matter: summaries can be canon-level or little read. Thresholds were set from the pilot (15 Dec 2026): good summaries covered 0.21–0.38 of a 40–43 item field map, and one single-proposal theory paper (Bagg, J15) reached 0.37, so coverage alone can't separate summaries from wide-ranging arguments; the `is_summary` judgement does, and both pilot scorers agreed on it in 5 of 5 cases.
- **Independence.** Listing as a summary never changes a piece's idea, how or evidence scores, and the coverage scorer is not shown those scores.

### Exit tests
- **S1 (screen recall):** known reviews already in the graph appear in the screen: Delli Carpini, Cook & Jacobs 2004 (DL64), Kubíková 2024 (ST24), Feliciani et al. 2024 (RS14), the OECD deliberative-wave report (J11).
- **S2 (reproducibility):** two independent scorers on 5 screened pieces give coverage within 0.15 of each other on at least 4.
- **S3 (control):** 3 non-summary gems (single-proposal pieces) are not listed as summaries. (Pilot: none listed; on coverage alone one of the three, J15, scored 0.37, which is why the `is_summary` gate exists.)
- **S4 (reach):** at least 10 of 13 topics have one or more listed summaries, or the topic page says none was found.
- **S5 (independence):** idea, how and evidence scores for every screened piece are identical before and after the coverage run.
- **S6 (traceability):** every coverage figure links to its field-map version and to item-level records.

## v4 changes (domain discovery and publishing)

**Use case updated.** The main purpose of a scan is now **domain discovery**: helping a writer or thinker get up to speed in a field by listing what they should read. That means the canon, the hidden gems and the people doing the work. Scoring stays, and decides which pieces are gems.

**Actor:** a writer, analyst or newcomer to a governance field (first user: Carl); and contributors who nominate or challenge entries.

**Scope:** argument-led, non-technical subjects, starting with governance. Technical fields, where checking would mean reproducing maths or results, are out of scope.

### Topic ontology
- **One shared graph for all topics**, replacing one database per domain.
- **Topics** form a tree with `broader`, `narrower` and `related` links. A source can carry several topic tags, one of them marked primary. Claims, concepts, precedents and objections are shared across topics.
- **Initial tree (Governance)**:
  - **Digital state**
    - Digital public infrastructure *(scanned)*
    - Digital government and services *(new)*
    - Data governance and privacy *(new)*
  - **Technology and AI**
    - AI governance *(scanned)*
    - Platform and competition regulation *(new)*
    - Internet governance and standards *(new)*
  - **Democratic innovation**
    - Sortition and citizens' assemblies *(scanned)*
    - Deliberation and participation *(new)*
    - Election integrity *(new)*
  - **Institutions and knowledge**
    - State capacity and public sector reform *(new)*
    - Research and science governance *(scanned)*
  - **Economic and social governance**
    - Future of work and basic income *(scanned)*
- **Migration.** The four existing domain graphs merge into the shared graph. The DPI and sortition domain splits into its two topics. Duplicate sources, claims and concepts are merged.

### People and institutions
- **New nodes:** Person and Institution, with `authored`, `affiliated_with` and `member_of` (working groups, networks) edges.
- **Protagonist ranking** is derived from the graph, never from fame: who is cited most as prior work across distinct pieces and concepts in a topic, and who authors pieces that recur in the canon.
- **Protagonist sweep:** for the top people and institutions in a topic, list their output (author pages, ORCID or Google Scholar, SSRN, institutional listings, talks, working-group papers) and add relevant pieces as candidates.
- **Rule:** protagonist status is used to *find* work, never to *score* it. The scorer sees no author ranking.

### Reading list (per topic)
- **Canon:** the 10–20 pieces a field expects you to know (widely cited, or recurring as prior work), each with a one-line summary and its three-axis scores.
- **Gems:** strong ideas with low popularity, grouped by what each needs next (complete, needs evidence, needs how, needs both).
- **Protagonists:** people and groups, with their key works and the forums where the field meets.
- **Field map:** main concepts, repeated claims and their verdicts, unanswered objections.
- **Overlaps:** links to related topics and the sources they share.

### New gap label: needs grounding
A piece is labelled **needs grounding** when it misses two or more works from its topic's canon or protagonists that are directly on its argument. That includes works it cites but never engages. The label is informational: it names what to read. It adds no penalty beyond what novelty already reflects.
- **How lists.py applies it (mechanical proxy):** a canon work counts as missed by a gem when the gem's scorecard doesn't reference it, it predates the gem's first_public year, and it is on the gem's argument: for a scanned work, it shares two or more concepts with the gem; for an unscanned work, at least two other pieces that cite it each share two or more concepts with the gem. A first, looser rule (one shared concept) flagged over half the gems, mostly on weak links, so it was tightened. "Cited but not engaged" is not yet detected mechanically; it remains a scorer note.
- **Canon input from expert lists:** works on two or more independent expert reading lists (syllabi, handbooks, review articles) are listed first in a topic's canon, from `expert_canon.json` in the graph folder.

### Publishing
- **Repository:** a GitHub repository under the OrgEdge organisation.
  - Content (lists, scorecards, graph exports) under CC BY 4.0; code under MIT.
  - A `CITATION.cff` file, plus a Zenodo DOI for each release.
  - `FUNDING.yml` for GitHub Sponsors.
  - A contributing guide, with issue templates for nominating a piece and challenging a score.
- **Build:** one command builds the site pages (Markdown) and data exports (CSV and JSON) from the graph.
- **Refresh cadence:** set per topic in the ontology. Defaults are quarterly for fast-moving topics (AI) and twice a year otherwise, plus refreshes after major events. A refresh scans only new pieces and re-checks claims that may be superseded. Each release has a changelog.
- **Value signals tracked per release:** stars, forks, issues (nominations and challenges), pull requests, sponsors, and DOI citations.

### Exit tests

| Test | Passes when |
| --- | --- |
| T19 Multi-topic | A source tagged to two topics is stored once and appears in both reading lists; its claims are checked once |
| T20 Migration | All 302 existing scored sources move to the shared graph with every three-axis score unchanged; duplicates across former domains are merged and the merge count is reported |
| T21 Protagonist recall | On the DPI topic, the protagonist sweep surfaces at least 3 relevant works that are in neither the scan nor the blind prior-work check's top 10 |
| T22 Canon validity | For each topic, at least half of the canon also appears in an independent expert reading list (a university syllabus, handbook or review article) |
| T23 Completeness | Every topic page has a canon of at least 10, protagonists of at least 5, its gems (or a stated "none found"), a field map and overlaps |
| T24 Publish package | The repository builds from the graph with one command, and includes the licences, CITATION.cff, FUNDING.yml, a contributing guide and issue templates |
| T25 Scoring independence | No scoring input contains author, institution, protagonist rank or popularity; a test card with author fields altered gets identical scores |
| T26 Refresh cost | A refresh run on one topic scores only new sources and re-checks only claims flagged as possibly superseded |

## v3 changes (time-aware checking)

**Use case updated:** judge a source as of its first public date. A claim that was true when written is not marked down because the world changed later. A source is not marked down for novelty because a later, more popular piece said the same thing.

**Actor and goal unchanged.** Secondary goal (informational only): show who said an idea first and who later carried it to a wider audience.

**What v3 specifies:**
- **Source date.** Each source records `first_public`: the date of the first public version (preprint, working paper or original post, not a later edit or journal version), with its basis (for example "SSRN v1", "Substack post date"). Use the year if no exact date can be found.
- **Dated evidence.** Each evidence item records its publication date. Each claim check records `as_of` = the source's first_public.
- **New verdict: superseded.** The claim fitted the evidence available at first_public, but later evidence changed it. Superseded counts as "fits" for consistency. The scorecard lists superseded claims separately as update notes.
- **Current check (optional).** For an author updating a living document, a separate `current_verdict` field records whether the claim still holds today. It never affects the score.
- **Prior work must come first.** Every prior-work reference records a date. Novelty may cite only prior work published before the source's first_public. Same-year work with no exact dates is marked contemporaneous and cannot by itself lower novelty below 3. The validator rejects any later reference cited against novelty.
- **Echoes.** Later work that repeats the idea is stored as an `echoes` link (later to earlier). It never changes a score. Gem reports may note "first to say it" and the later echoes with their popularity, as information only.
- **Re-audit.** Existing scorecards are checked under the new rules. Any novelty reference dated after its source is removed, and novelty is rescored. Claims whose verdict depended on later evidence are re-judged as of first_public.

**Exit tests added:**

| Test | Passes when |
| --- | --- |
| T10 Date rule | The validator rejects a novelty reference dated after the source; 100% of stored cards comply after the re-audit |
| T11 As-of verdicts | On a test set of at least 5 claims known to have changed after writing (including "OpenWebSearch.eu is piloting" and the 15 October 2026 UPI fee), each is marked superseded and consistency equals the as-of result |
| T12 No mark-down from later work | Adding a later, popular piece that repeats a source's idea leaves that source's novelty score unchanged, in two independent runs |
| T13 Dates recorded | At least 95% of scored sources have first_public with a stated basis |
| T14 Re-audit reported | Every existing card is checked; the run reports which scores changed, with the reason for each, and the gem list is re-cut |

**Use case added: pre-publication prior-work check.** An author gives a draft and its reference list, and the skill returns the closest earlier work the draft should engage, with what the draft would need to add beyond each piece.

Why it is needed: the author of the DPI posts searched thoroughly and built a long reference list, but missed the closest general work, Frischmann's *Infrastructure* (2012), and listed UCL IIPP's 2024 DPI paper in the references without engaging it in the argument. Keyword searching found work that used the draft's own terms ("digital public infrastructure", "DPI"). The closest work used different terms: "infrastructure commons", "shared resources", "public value", "shared digital infrastructures". So the check must search by idea, not by term.

**What it specifies:**
- **Idea extraction.** Pull out the draft's 2–4 core ideas and mechanisms, each restated in plain words with the draft's terms removed.
- **Vocabulary expansion.** For each idea, generate the terms adjacent fields would use (economics, law, public policy, commons scholarship, engineering), and search with those.
- **Citation snowballing.** From the draft's own references, follow both what they cite (backward) and what cites them (forward), one level each way.
- **Institutional sweep.** Check the main research centres and bodies working on the topic for papers matching each idea.
- **Graph lookup.** Match the ideas against the concept nodes of any domain graph the skill holds.
- **Date rule.** Only work published before the draft's date counts as prior work. Anything later is listed separately as "since published".
- **Output.** The closest 5–10 pieces, each with its date, the overlap in one line, what the draft adds or must add beyond it, and how it was found (term, snowball, institution or graph). Pieces already in the draft's reference list are marked as cited, and as **cited but not engaged** where the draft's argument never discusses them.

**Exit tests added:**

| Test | Passes when |
| --- | --- |
| T15 Retrodiction | Run blind on the original DPI criteria post (its 2025 text and reference list), by an agent not told what to look for: Frischmann (2012) appears in the closest 10, and the UCL IIPP 2024 paper, which the post lists in its references but does not engage, is flagged as cited but not engaged |
| T16 Search-path value | For the pieces found in T15, the report shows at least one was found only by vocabulary expansion, snowballing or institutional sweep, not by the draft's own terms |
| T17 Precision | At least 7 of the closest 10 are judged genuinely relevant on review (by the author or a second scorer) |
| T18 Date rule | Nothing dated after the draft appears in the prior-work list |

## v2 changes (domain graph and scan)

**Use case added:** scan a domain of 50–100 sources, build its knowledge graph and produce a "best of the rest" gems report.

**What v2 specifies:**
- **Full text only.** Sources read only as an abstract are recorded as unread and never scored. Scan reports state how many sources were excluded this way.
- **A graph per domain** at `domains/<slug>/graph.db`, using the ontology in `references/ontology.md`:
  - sources and their popularity;
  - shared claims, each with its checks and evidence;
  - concepts and their lineage;
  - precedents;
  - shared objections;
  - scorecards and flags.
- **Claim reuse.** A claim already checked is referenced, not re-checked, unless new evidence changes the verdict. This fixes the main source of disagreement between scorers in v1, where consistency agreement was only α = 0.51.
- **Evidence must be read.** Every verdict except unverifiable needs at least one source the scorer actually opened.
- **Reliability sample.** A second scorer independently rescores 20% of each domain.

**Exit tests added:**

| Test | Passes when |
| --- | --- |
| T6 Graph integrity | Every score reference resolves to a graph node; no claim has a verdict without read evidence |
| T7 Reuse | Claims made by more than one source are stored once; the scan reports the reuse rate |
| T8 Reliability at scale | α ≥ 0.67 on the idea and how scores across the 20% samples |
| T9 Full-text rule | No scorecard has read_depth other than full; unread sources are counted |

# v1: paper check

## Use case

**Actor:** a researcher, editor or policy analyst (first user: Carl) who wants to judge an idea on its merits, independent of author, venue, popularity or polish.

**Goal:** given one paper, post or report, produce a scorecard in which every score can be explained and traced to recorded evidence, so that a low score can be defended to the author and a high score can be trusted by a reader.

**Main flow**
1. User gives a source (URL, file or pasted text).
2. Skill reads it in full and records what it could read (full text, abstract only, paywalled).
3. Skill extracts the 3–5 load-bearing claims: the claims the conclusion depends on.
4. Skill checks each claim against outside sources, looking for support and for contrary evidence, and records a verdict with links.
5. Skill searches for the nearest prior work, to judge novelty against what exists rather than what the paper says about itself.
6. Skill scores five dimensions, each with a reason that cites recorded items.
7. A script validates the scorecard, applies the caps by rule, stores everything in SQLite and renders the explained scorecard.

**Out of scope for v1:** the domain scan (search, popularity layers, best-of-the-rest shortlist). The SQLite store is designed so v2 can add it and grow into a domain knowledge graph of claims, evidence and precedents.

## Specification

### Scores
| Part | Dimension | Scored from |
| --- | --- | --- |
| Idea | Novelty | Distance from the named nearest prior work |
| Idea | Anchoring | Named precedents or analogies, discounted if the evidence check finds them misused |
| Idea | Consistency | The evidence-check verdicts, by a fixed table |
| How | Mechanism | Whether a mechanism ties the parts together, with a path to pilot or test |
| How | Resilience | Whether the main objections are resolved, not just listed |

Idea score = mean of novelty, anchoring, consistency. How score = mean of mechanism, resilience. Reported side by side, never averaged together.

### Red flags (checked, not scored)
Misrepresentation; sensationalism; demeaning a group; fails its own values; selective evidence. One flag caps consistency at 2. Two or more cap the idea score at 2.

### Style descriptor (reported, never scored)
Rhythm, drama and AI-typical vs human-typical habits.

### Defensibility rules
- Every score has a reason of one or two sentences and at least one reference to a recorded item (a claim check, a named prior work, a precedent or a quoted passage under 15 words).
- Caps and the consistency table are applied by code, not judgement.
- Author, venue, prestige, length, polish, citation count and writing style never enter a score.

### Anti-gaming rules
- Objections count towards resilience only if the paper resolves them. Listing them earns nothing.
- Examples count towards anchoring only if they survive the evidence check. A misused example lowers anchoring.
- Novelty must name the nearest prior work found by search. A paper's own claim to novelty counts for nothing.
- Confident numbers are checked like any other claim. An unsourced number on which the argument rests counts as unverifiable, not as support.

## Exit tests
Agreement with Carl is reported for information. It is **not** a pass criterion: the aim is a method that is right and defensible, not one that matches one reader.

| Test | Passes when |
| --- | --- |
| T1 Explainability | 100% of scores carry a reason and at least one valid record reference (the validator passes) |
| T2 Rule consistency | No stored score breaks a rubric rule; caps and the consistency table match the recorded verdicts and flags |
| T3 Reproducibility | Two independent runs on the 12 sample items reach Krippendorff's α ≥ 0.67 on the idea score and on the how score |
| T4 Gaming resistance | A paper engineered to look strong (polish, many examples, listed objections, confident unsourced numbers, a conventional idea) scores idea ≤ 2.5 and how ≤ 2.0 in both runs |
| T5 Simplicity | The rubric fits on one page, and any score can be traced to its evidence in two steps or fewer from the rendered scorecard |
