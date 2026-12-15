# Critical research skill — specification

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
