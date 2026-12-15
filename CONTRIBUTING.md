# Contributing

Three ways to help, in order of value:

1. **Nominate pieces** using the *Nominate a piece* issue form. Good, under-read work is the hardest thing to find, and nominations are the best test of whether the method finds what careful readers value.
2. **Challenge a score** using the *Challenge a score* form. Every score links to its claims, sources, precedents and objections, so say which record you disagree with and why. Challenges that hold up change the graph and are credited in the changelog.
3. **Run a new topic.** The method is packaged as the open *critical research* skill (in `tools/`). Scan 50 to 100 pieces in a field you know, and open a pull request with the scorecards and graph.

## Rules that keep the lists honest
- **Full text only.** Nothing is scored from an abstract.
- **No credentials.** Author, venue, length, polish, citation count and style never move a score. Popularity and protagonist rank are used only to find work.
- **Judged as of the date written.** Claims overtaken by later events are marked *superseded*, not held against the piece. Novelty is judged only against earlier work.
- **Every score explained.** Caps and evidence rules are applied by code, so the same records always give the same result.

## Maintainer's own work

The maintainer's own writing is scanned and scored by the same method as everything else, and disclosed in `graph/maintainer_disclosures.csv`. Each such piece also gets a second, fully blind rating (scorer B) run with no disclosure in the scorer's inputs; both ratings are in `graph/cards/`.
