"""Build reading lists from a shared critical-research graph (v4).

    python3 lists.py GRAPH_DIR OUT_DIR [--annotations FILE]

Writes, for every leaf topic: OUT_DIR/topics/<topic>.md, and OUT_DIR/data/<topic>.json;
plus OUT_DIR/README.md (index) and OUT_DIR/data/{sources,works,people}.csv.
Scores are read from stored scorecards; nothing here changes a score.
"""
import glob, csv, json, os, re, sqlite3, sys, collections

IDEA, HOW, EVID, HIDDEN_TIER = 3.75, 3.5, 4, 2
RUNNER_IDEA, RUNNER_HOW = 3.5, 3
SUM_COV, SUM_MAX = 0.20, 3  # v5 best summaries  # runners-up: on a par with the median canon work (idea 3.5)
CANON_MIN, CANON_MAX, PROT_MAX = 10, 20, 12
CLASSES = [("complete", "Complete: idea, how and evidence"),
           ("needs evidence", "Needs evidence: the idea and the how are there; key claims don't hold up yet"),
           ("needs how", "Needs how: a sound idea, without a worked mechanism"),
           ("needs both", "Needs both how and evidence")]


def q(con, sql, *a): return con.execute(sql, a).fetchall()


def axes(con, card):
    s = dict(q(con, "SELECT dimension, final FROM scores WHERE card=?", card))
    return (s["novelty"] + s["anchoring"]) / 2, (s["mechanism"] + s["resilience"]) / 2, s["consistency"]


def classify(idea, how, ev, flagged):
    if flagged or idea < IDEA: return None
    if how >= HOW and ev >= EVID: return "complete"
    if how >= HOW: return "needs evidence"
    if ev >= EVID: return "needs how"
    return "needs both"


def next_step(con, card, cls):
    """What the piece needs next, from its own records."""
    bits = []
    if cls in ("needs evidence", "needs both", "complete"):
        for text, verdict, note in q(con, """SELECT cl.text, k.verdict, k.note FROM makes m JOIN claims cl ON cl.id=m.claim
                JOIN checks k ON k.id=(SELECT max(id) FROM checks WHERE claim=cl.id) WHERE m.card=? AND k.verdict NOT IN ('fits','superseded')""", card)[:2]:
            bits.append(f"{verdict}: {note or text}")
    if cls in ("needs how", "needs both", "complete"):
        for (text,) in q(con, """SELECT o.text FROM objection_links l JOIN objections o ON o.id=l.objection
                WHERE l.card=? AND l.resolved=0""", card)[:2]:
            bits.append(f"unanswered: {text}")
    return "; ".join(bits)


def topic_sources(con, topic):
    return [r[0] for r in q(con, "SELECT source FROM source_topics WHERE topic=?", topic)]


def build(gdir, out, ann_path=None):
    con = sqlite3.connect(os.path.join(gdir, "graph.db"))
    ann = json.load(open(ann_path)) if ann_path and os.path.exists(ann_path) else {}
    ep = os.path.join(gdir, "expert_canon.json")
    expert = {k: v for k, v in json.load(open(ep)).items() if not k.startswith("_")} if os.path.exists(ep) else {}
    os.makedirs(f"{out}/topics", exist_ok=True); os.makedirs(f"{out}/data", exist_ok=True)
    topics = {r[0]: dict(name=r[1], parent=r[2], desc=r[3], cadence=r[4]) for r in q(con, "SELECT id,name,parent,description,cadence FROM topics")}
    leaves = [t for t in topics if not any(x["parent"] == t for x in topics.values())]
    main = {}  # source -> card for scorer A
    for card, src in q(con, "SELECT id, source FROM scorecards WHERE scorer='A'"): main[src] = card
    tier = {s: t or 0 for s, t in q(con, "SELECT source, max(tier) FROM popularity GROUP BY source")}
    flagged = {c for (c,) in q(con, "SELECT DISTINCT card FROM flags")}
    srcinfo = {r[0]: r[1:] for r in q(con, "SELECT id, title, author, url, venue, first_public FROM sources")}
    work = {r[0]: r[1:] for r in q(con, "SELECT id, title, url, year, source_id FROM works")}
    authors = collections.defaultdict(list)
    for w, name in q(con, "SELECT a.work, p.name FROM authored a JOIN people p ON p.id=a.person"): authors[w].append(name)
    publisher = {w: n for w, n in q(con, "SELECT b.work, i.name FROM published_by b JOIN institutions i ON i.id=b.institution")}
    index_rows = []
    # ---- v6 collections
    colls = {}
    for cid, kind, ctitle, mw, ctopic, cfp in q(con, "SELECT id, kind, title, main_work, topic, first_public FROM collections"):
        items = q(con, "SELECT item, role, first_public, url, label FROM collection_items WHERE collection=? ORDER BY first_public", cid)
        colls[cid] = dict(kind=kind, title=ctitle, main=mw, topic=ctopic, fp=cfp,
                          texts=[i for i, r, *_ in items if r == "author-text"], about=[(u, lab) for i, r, f, u, lab in items if r == "about"])
    coll_by_main = {c["main"]: cid for cid, c in colls.items() if c["main"]}
    # ---- v5 coverage (merged works counted once; a piece's own entry excluded)
    mp = os.path.join(gdir, "work_merges.json"); wmap = json.load(open(mp)) if os.path.exists(mp) else {}
    cov = {}
    for src_, top_, kind_, iid, st in q(con, "SELECT source, topic, item_kind, item_id, status FROM coverage WHERE scorer='A'"):
        iid = wmap.get(iid, iid)
        if kind_ == "canon" and iid == src_: continue
        d = cov.setdefault((src_, top_), {}); k = (kind_, iid)
        d[k] = "fair" if st == "fair" or d.get(k) == "fair" else st
    is_sum = {}
    for f in glob.glob(os.path.join(gdir, "cards", "*.cov.A.json")):
        try: cj = json.load(open(f)); is_sum[(cj["source"], cj["topic"])] = (bool(cj.get("is_summary")), cj.get("kind", ""), cj.get("note", ""))
        except Exception: pass

    def byline(w):
        a = authors.get(w) or []
        s = ", ".join(a[:3]) + (" et al." if len(a) > 3 else "")
        return s or publisher.get(w, "") or (srcinfo.get(w, ("",) * 5)[1] if w in srcinfo else "")

    def cell(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')

    def link(w):
        t, u, y, sid = work[w]
        return f"[{t}]({u})" if u else t

    for t in leaves:
        srcs = topic_sources(con, t)
        collids = {r[0] for r in q(con, 'SELECT id FROM collections')}
        scored = [s for s in srcs if s in main and s not in collids]
        prim = {s for (s,) in q(con, "SELECT source FROM source_topics WHERE topic=? AND is_primary=1", t)}
        # ---- canon: works cited as prior work by the most distinct pieces in this topic, plus widely read scanned pieces
        cites = collections.Counter(); citers = collections.defaultdict(set)
        for s in scored:
            for (w,) in q(con, """SELECT DISTINCT r.work FROM work_refs r JOIN prior_work p ON p.card=r.card AND p.local_id=r.local_id
                                  WHERE r.card=? AND p.relation!='echoes'""", main[s]):
                if w != s: citers[w].add(s)
        for w, ss in citers.items(): cites[w] = len(ss)
        popular = [s for s in scored if tier.get(s, 0) >= 4]
        exp = [w for w in expert.get(t, []) if w in work]
        ranked = sorted(set(list(cites) + popular), key=lambda w: (-(cites[w] + (2 if w in popular else 0)), w))
        ranked = [w for w in ranked if w in work]
        canon = exp + [w for w in ranked if (cites[w] >= 2 or w in popular) and w not in exp][:max(0, CANON_MAX - len(exp))]
        if len(canon) < CANON_MIN: canon += [w for w in ranked if w not in canon][:CANON_MIN - len(canon)]
        # ---- grounding: canon works a gem doesn't cite, that predate it and sit on its argument (shared concept)
        cset = set(canon)
        conc = collections.defaultdict(set)
        for s_, k_ in q(con, "SELECT source, concept FROM concept_links"): conc[s_].add(k_)
        def wconcepts(w):  # a scanned work's own concepts, or the concepts of the pieces that cite it
            return conc.get(w) or set().union(*[conc.get(x, set()) for x in citers.get(w, ())]) if (conc.get(w) or citers.get(w)) else set()
        def missing(s):
            cited = {w for (w,) in q(con, "SELECT r.work FROM work_refs r WHERE r.card=?", main[s])}
            fp = (srcinfo[s][4] or "")[:4]
            out = []
            for w in canon:
                if w == s or w in cited: continue
                if w not in work: continue
                y = (work[w][2] or "")[:4]
                if not (y and fp and y < fp): continue
                mine = conc.get(s, set())
                if w in conc: on_arg = len(mine & conc[w]) >= 2           # scanned work: its own concepts
                else: on_arg = sum(1 for x in citers.get(w, ()) if x != s and len(mine & conc.get(x, set())) >= 2) >= 2
                if on_arg: out.append(w)
            return out
        # ---- protagonists: people (and institutions) whose work this topic's pieces cite, by distinct citing pieces
        pc = collections.defaultdict(set); pw = collections.defaultdict(set)
        for w, ss in citers.items():
            for name in authors.get(w, []): pc[name] |= ss; pw[name].add(w)
        for s in scored:  # authors of this topic's own scanned pieces count once per piece, as producers
            for name in authors.get(s, []): pw[name].add(s)
        prots = sorted(pc, key=lambda n: (-len(pc[n]), -len(pw[n]), n))[:PROT_MAX]
        ic = collections.defaultdict(set)
        for w, ss in citers.items():
            if publisher.get(w): ic[publisher[w]] |= ss
        insts = sorted(ic, key=lambda n: (-len(ic[n]), n))[:8]
        # ---- gems
        gems = collections.defaultdict(list); grounding = {}; runners = []
        for s in scored:
            idea, how, ev = axes(con, main[s]); c = classify(idea, how, ev, main[s] in flagged)
            if c and tier.get(s, 0) <= HIDDEN_TIER:
                nxt = ann.get(s, {}).get("next") or next_step(con, main[s], c)
                miss = missing(s)
                if len(miss) >= 2:
                    grounding[s] = miss
                    nxt = (nxt + "; " if nxt else "") + "*Needs grounding:* read " + "; ".join(link(w) for w in miss[:3])
                gems[c].append((s, idea, how, ev, nxt))
            elif (not c and main[s] not in flagged and tier.get(s, 0) <= HIDDEN_TIER
                  and RUNNER_IDEA <= idea < IDEA and how >= RUNNER_HOW):
                runners.append((s, idea, how, ev))
        # ---- field map
        concepts = q(con, f"""SELECT k.name, count(DISTINCT l.source) n FROM concept_links l JOIN concepts k ON k.id=l.concept
                              WHERE l.source IN ({','.join('?'*len(scored))}) GROUP BY k.id HAVING n>=2 ORDER BY n DESC LIMIT 10""", *scored) if scored else []
        claims = q(con, f"""SELECT cl.text, count(DISTINCT m.source) n, (SELECT verdict FROM checks WHERE claim=cl.id ORDER BY id DESC LIMIT 1)
                            FROM makes m JOIN claims cl ON cl.id=m.claim WHERE m.source IN ({','.join('?'*len(scored))})
                            GROUP BY cl.id HAVING n>=2 ORDER BY n DESC LIMIT 10""", *scored) if scored else []
        objs = q(con, f"""SELECT o.text, count(DISTINCT l.source) n FROM objection_links l JOIN objections o ON o.id=l.objection
                          WHERE l.source IN ({','.join('?'*len(scored))}) AND l.resolved=0 GROUP BY o.id ORDER BY n DESC LIMIT 8""", *scored) if scored else []
        related = [r[0] for r in q(con, "SELECT b FROM topic_links WHERE a=? AND rel='related'", t)]
        shared = {r: len(set(srcs) & set(topic_sources(con, r))) for r in related}
        # ---- write markdown
        T = topics[t]; L = []
        L.append(f"# {T['name']}\n\n{T['desc']}\n")
        parent = topics.get(T["parent"], {}).get("name", "")
        L.append(f"*Part of {parent}. {len(scored)} pieces scored. Refresh: {T['cadence'] or 'as needed'}.*\n")
        L.append("## Start here: the canon\n\nWorks on two or more independent expert reading lists, the works this field's own writing builds on most, and widely read pieces from the scan. "
                 "Scores (1–5) are shown where the work was scored in full; a dash means it was cited but not scanned.\n")
        L.append("| Work | By | Year | Idea | How | Evidence | Why it's here |\n|---|---|---|---|---|---|---|")
        for w in canon:
            i = h = e = "–"
            src_ = []
            if w in exp: src_.append("on 2+ expert reading lists")
            if cites[w]: src_.append(f"cited by {cites[w]} pieces")
            if w in main: i, h, e = (f"{x:g}" for x in axes(con, main[w]))
            elif w in coll_by_main:
                C = colls[coll_by_main[w]]
                yrs = sorted({(srcinfo[x][4] or "")[:4] for x in C["texts"] if x in srcinfo} - {""})
                if coll_by_main[w] in main:
                    i, h, e = (f"{x:g}" for x in axes(con, main[coll_by_main[w]]))
                    src_.append(f"cited but not available for analysis; scored as a collection from {len(C['texts'])} author text(s) ({', '.join(yrs)}): "
                                + "; ".join(link(x) for x in C["texts"] if x in work))
                else:
                    src_.append("cited but not available for analysis; author's own open text(s): " + "; ".join(link(x) for x in C["texts"] if x in work))
                if C["about"]: src_.append("about it: " + "; ".join(f"[{lab}]({u})" for u, lab in C["about"]))
            else:
                src_.append("cited but not available for analysis")
            why = ann.get(w, {}).get("summary") or "; ".join(src_)
            y = (work[w][2] or "")[:4]
            L.append(f"| {cell(link(w))} | {cell(byline(w))} | {y} | {i} | {h} | {e} | {cell(why)} |")
        # ---- v5 best summaries
        sums = []
        for (src_, top_), d in cov.items():
            if top_ != t or src_ not in main: continue
            ok, kind_, note_ = is_sum.get((src_, top_), (False, "", ""))
            if not ok: continue
            fair = sum(1 for v in d.values() if v == "fair"); mis = sum(1 for v in d.values() if v == "misrepresented")
            share = fair / len(d) if d else 0
            ia, ha, ea = axes(con, main[src_])
            if share >= SUM_COV and mis <= 1 and ea >= 4 and main[src_] not in flagged:
                sums.append((share, src_, fair, len(d), ea, kind_))
        sums.sort(reverse=True)
        L.append("\n## Best summaries: start here\n\nReviews, handbooks and overviews that lay out this field's main works, ideas and unanswered objections fairly. "
                 "Coverage is the share of the topic's field map (its canon, main ideas and main objections) that the piece represents accurately. "
                 "A summary's own idea and how scores aren't the point here, so they aren't shown.\n")
        if sums:
            L.append("| Piece | By | Year | Coverage | Evidence | Kind |\n|---|---|---|---|---|---|")
            for share, src_, fair, n, ea, kind_ in sums[:SUM_MAX]:
                y = (srcinfo[src_][4] or "")[:4]
                L.append(f"| {cell(link(src_))} | {cell(byline(src_))} | {y} | {share:.0%} ({fair}/{n}) | {ea:g} | {cell(kind_)} |")
            L.append("")
        else:
            L.append("None found yet.\n")
        L.append("\n## Hidden gems, by what each needs next\n\nStrong ideas (idea score 3.75 or more, no red flags) with fewer than 50 likes, claps or citations.\n")
        any_gem = False
        for key, label in CLASSES:
            if not gems.get(key): continue
            any_gem = True; L.append(f"### {label}\n")
            L.append("| Piece | By | Year | Idea | How | Evidence | Next |\n|---|---|---|---|---|---|---|")
            for s, i, h, e, nxt in sorted(gems[key], key=lambda g: (-g[1], -g[2], -g[3])):
                y = (srcinfo[s][4] or "")[:4]
                L.append(f"| {cell(link(s))} | {cell(byline(s))} | {y} | {i:g} | {h:g} | {e:g} | {cell(nxt)} |")
            L.append("")
        if not any_gem: L.append("None found in this scan yet.\n")
        L.append("## Runners-up\n\nLittle-read pieces (fewer than 50 likes or citations, no red flags) with an idea score of 3.5, the same as the median canon work, "
                 "and a how score of 3 or more. Worth reading; they fall just short of the gem bar.\n")
        if runners:
            L.append("| Piece | By | Year | Idea | How | Evidence |\n|---|---|---|---|---|---|")
            for s, i, h, e in sorted(runners, key=lambda g: (-g[1], -g[2], -g[3])):
                y = (srcinfo[s][4] or "")[:4]
                L.append(f"| {cell(link(s))} | {cell(byline(s))} | {y} | {i:g} | {h:g} | {e:g} |")
            L.append("")
        else: L.append("None yet.\n")
        tc = [cid for cid, C in colls.items() if C["topic"] == t]
        if tc:
            L.append("## Collections\n\nArguments that live in more than one text by the same author: a book that couldn't be read plus the author's own open texts on it, "
                     "or a series of closely related posts. The collection is scored once as one argument; each text keeps its own score.\n")
            L.append("| Collection | By | Idea | How | Evidence | Texts (own scores) |\n|---|---|---|---|---|---|")
            for cid in sorted(tc, key=lambda x: colls[x]["title"]):
                C = colls[cid]
                i = h = e = "–"
                if cid in main: i, h, e = (f"{x:g}" for x in axes(con, main[cid]))
                parts = []
                if C["kind"] == "closed-main" and C["main"] in work:
                    parts.append(f"{link(C['main'])}: cited but not available for analysis")
                for x in C["texts"]:
                    if x in main and x in work:
                        a_, b_, c_ = axes(con, main[x]); parts.append(f"{link(x)} ({(srcinfo[x][4] or '')[:4]}; {a_:g}/{b_:g}/{c_:g})")
                    elif x in work: parts.append(link(x))
                if C["about"]: parts.append("about it: " + "; ".join(f"[{lab}]({u})" for u, lab in C["about"]))
                common = [a for a in authors.get(C["texts"][0], []) if all(a in authors.get(x, []) for x in C["texts"])] if C["texts"] else []
                by = (byline(C["main"]) if C["main"] in work and authors.get(C["main"]) else "") or (", ".join(common[:3]) if common else byline(C["texts"][0]))
                L.append(f"| {cell(C['title'])} | {cell(by)} | {i} | {h} | {e} | {cell('; '.join(parts))} |")
            L.append("")
        ideas_path = os.path.join(out, "data", "ideas.csv")
        if os.path.exists(ideas_path):
            tid = [r for r in csv.DictReader(open(ideas_path)) if t in r["topics"].split(",")]
            if tid:
                L.append("## Key ideas\n\nThe institutions, mechanisms and methods this field's writing keeps returning to, traced back to the "
                         "earliest statement we have found so far (as of 17 Dec 2026) and scored for maturity: 1–2 emerging, 3 evolving, 4–5 mature. "
                         "Each origin was challenged by a separate check that tried to find an earlier one. These are the earliest known statements, "
                         "not claims about who was first: if you know an earlier source, [tell us](../../issues/new?template=earlier-source.yml).\n")
                L.append("| Idea | Earliest known statement | Later key statement | Borrowed from | Maturity | Record |\n|---|---|---|---|---|---|")
                for r in sorted(tid, key=lambda r: (-int(r["maturity_score"]), r["name"])):
                    mat = f"{r['maturity_score']} {r['maturity_class']}" + (" (contested)" if r["contested"] == "True" else "")
                    ek = f"[{r['earliest_known']}]({r['earliest_known_url']})" if r["earliest_known_url"] else r["earliest_known"]
                    L.append(f"| {cell(r['name'])} | {cell(ek)} | {cell(r['later_key_statement'] or '–')} | {cell(r['cross_field'] or '–')} | {mat} | [{r['idea_id']}](../{r['record']}) |")
                L.append("")
        L.append("## Protagonists\n\nThe people whose work this field's writing cites most, counted by distinct citing pieces. "
                 "Used to find work, never to score it.\n")
        L.append("| Person | Citing pieces | Key works |\n|---|---|---|")
        for n in prots:
            ws = sorted(pw[n] & set(citers), key=lambda w: (-cites[w], str(w)))[:3]
            L.append(f"| {cell(n)} | {len(pc[n])} | " + cell("; ".join(link(w) for w in ws)) + " |")
        if insts:
            L.append("\n**Institutions most cited:** " + "; ".join(f"{n} ({len(ic[n])})" for n in insts) + ".\n")
        L.append("## Field map\n")
        if concepts: L.append("**Main ideas:** " + "; ".join(f"{n} ({k})" for n, k in concepts) + ".\n")
        if claims:
            L.append("**Claims the field repeats:**\n")
            for text, k, v in claims: L.append(f"- {text} — made by {k} pieces; checked: {v}.")
            L.append("")
        if objs:
            L.append("**Objections left unanswered:**\n")
            for text, k in objs: L.append(f"- {text} ({k})")
            L.append("")
        if related:
            L.append("## Overlaps\n\n" + "\n".join(f"- [{topics[r]['name']}]({r}.md): {shared[r]} shared pieces" for r in related) + "\n")
        open(f"{out}/topics/{t}.md", "w").write("\n".join(L) + "\n")
        json.dump(dict(topic=t, canon=canon, expert_canon=exp, gems={k: [g[0] for g in v] for k, v in gems.items()},
                       needs_grounding=grounding, protagonists=prots,
                       institutions=insts, scored=scored), open(f"{out}/data/{t}.json", "w"), indent=1)
        index_rows.append((t, len(scored), len(canon), sum(len(v) for v in gems.values()), len(prots), len(concepts), len(related), len(runners)))
    # ---- index and exports
    I = ["# Best of the rest: open reading lists\n",
         "A curated list of the best thinking within a topic domain, including hidden gems, scored against a structured rubric: "
         "originality and grounding of the idea, how it would work, and whether the evidence holds. Each topic lists the canon, the hidden gems, "
         "runners-up, the key ideas (traced to the earliest known statement and scored for maturity) and the people doing the work. The first domain is governance. "
         "Every scored pick is judged on the idea, the how and the evidence, never on author, venue or popularity, "
         "and every score links to the sources behind it.\n", "## Topics\n"]
    for root in [t for t, x in topics.items() if x["parent"] == "gov"]:
        I.append(f"### {topics[root]['name']}\n")
        I.append("| Topic | Pieces scored | Hidden gems | Runners-up |\n|---|---|---|---|")
        for t in [l for l in leaves if topics[l]["parent"] == root]:
            r = next((x for x in index_rows if x[0] == t), None)
            if r and r[1] >= 30:
                I.append(f"| [{topics[t]['name']}](topics/{t}.md) | {r[1]} | {r[3]} | {r[7]} |")
            elif r and r[1]:
                I.append(f"| [{topics[t]['name']}](topics/{t}.md) | {r[1]} (early list) | {r[3]} | {r[7]} |")
            else:
                I.append(f"| {topics[t]['name']} | scan in progress | | |")
        I.append("")
    fund = os.path.join(out, ".github", "FUNDING.yml")
    if os.path.exists(fund):
        links = re.findall(r"https://[^\s\"\]]+", open(fund).read())
        if links:
            I.append("## Support this work\n\nThe lists are free and openly licensed. If they save you time, you can "
                     f"[support the project]({links[0]}) (US$5 one-off or US$3 a month).\n")
    open(f"{out}/README.md", "w").write("\n".join(I) + "\n")
    with open(f"{out}/data/works.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["work", "title", "url", "year", "authors", "publisher", "scanned"])
        for k, (t, u, y, sid) in work.items(): w.writerow([k, t, u, y, "; ".join(authors.get(k, [])), publisher.get(k, ""), "yes" if sid else ""])
    with open(f"{out}/data/sources.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["source", "title", "url", "first_public", "topics", "idea", "how", "evidence", "flags", "popularity_tier"])
        for s, card in main.items():
            i, h, e = axes(con, card)
            tps = ";".join(t for (t,) in q(con, "SELECT topic FROM source_topics WHERE source=? ORDER BY is_primary DESC", s))
            w.writerow([s, srcinfo[s][0], srcinfo[s][2], srcinfo[s][4], tps, i, h, e, len(q(con, "SELECT 1 FROM flags WHERE card=?", card)), tier.get(s, 0)])
    return index_rows


if __name__ == "__main__":
    a = sys.argv[1:]
    ann = a[a.index("--annotations") + 1] if "--annotations" in a else None
    for r in build(a[0], a[1], ann): print(r)
