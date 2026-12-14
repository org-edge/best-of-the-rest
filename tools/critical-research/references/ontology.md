# Critical research ontology (v2)

One graph per domain, stored at `domains/<slug>/graph.db` (SQLite). All domains share this ontology, so graphs can be merged or exported to Neo4j (`cr.py export`).

## Nodes

| Node | Key fields | Notes |
| --- | --- | --- |
| **Source** | id, title, author, year, url, venue, venue_type (journal, report, substack, medium, blog), access (full, unread) | A paper, post or report. Unread sources are kept, never scored. |
| **Popularity** | source, metric (likes, claps, citations…), value, tier 1–5, verified | Recorded per layer: academic, policy, community, general. |
| **Claim** | id (CL-nnnn), text, kind (statistic, causal, empirical, precedent), canonical | Shared across sources: the same claim made twice is one node. |
| **Check** | claim, verdict (fits, overstated, misused, contradicted, unverifiable), note, checked_by, date | A claim is checked once; later sources reuse the check. |
| **Evidence** | check, url, title, stance (supports, contradicts, context), read (true/false) | Only read evidence can carry a verdict. |
| **Concept** | id (K-nnnn), name, description | An idea or institution (sortition, liquid democracy, DPI-as-public-good). |
| **Precedent** | id (PR-nnnn), name, kind (institution, case, analogy) | A real-world case or analogy used to anchor ideas. |
| **Objection** | id (OB-nnnn), text | Shared across sources so the field's open questions accumulate. |
| **Scorecard** | source, scorer, scores, idea, how, read_depth | One per source per scorer. |
| **Flag** | scorecard, flag, reason | Red flags, with links to the records that show them. |

## Edges

| Edge | From → To | Attributes |
| --- | --- | --- |
| MAKES | Source → Claim | load_bearing, how the source uses it |
| PROPOSES / EXTENDS / CRITIQUES | Source → Concept | — |
| DERIVES_FROM | Source → Source or external work | relation (prior work, lineage) |
| USES_PRECEDENT | Source → Precedent | apt (true/false), note |
| RAISES / RESOLVES | Source → Objection | how it is resolved |
| AGAINST | Objection → Concept | — |
| SCORES | Scorecard → Source | — |
| SHOWS | Flag → Claim / Precedent / quote | — |

## Why this shape
- **Consistency**: a claim checked once gives every scorer the same verdict, which fixes the main source of disagreement in v1.
- **Novelty**: judged against the concepts and lineage already in the graph, not the paper's own claim.
- **Selective evidence**: visible when a source uses a precedent the graph already records as misused, or ignores contrary evidence held elsewhere in the graph.
- **The domain map**: concepts, their lineage, open objections and unverified claims, which feed the gems report.
