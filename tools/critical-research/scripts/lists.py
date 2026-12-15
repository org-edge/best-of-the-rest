"""Build reading lists from a shared critical-research graph (v4).

    python3 lists.py GRAPH_DIR OUT_DIR [--annotations FILE]

Writes, for every leaf topic: OUT_DIR/topics/<topic>.md, and OUT_DIR/data/<topic>.json;
plus OUT_DIR/README.md (index) and OUT_DIR/data/{sources,works,people}.csv.
Scores are read from stored scorecards; nothing here changes a score.
"""
import csv, json, os, re, sqlite3, sys, collections

IDEA, HOW, EVID, HIDDEN_TIER = 3.75, 3.5, 4, 2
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

    def byline(w):
        a = authors.get(w) or []
        s = ", ".join(a[:3]) + (" et al." if len(a) > 3 else "")
        return s or publisher.get(w, "") or (srcinfo.get(w, ("",) * 5)[1] if w in srcinfo else "")

    def link(w):
        t, u, y, sid = work[w]
        return f"[{t}]({u})" if u else t

    for t in leaves:
        srcs = topic_sources(con, t)
        scored = [s for s in srcs if s in main]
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
        gems = collections.defaultdict(list); grounding = {}
        for s in scored:
            idea, how, ev = axes(con, main[s]); c = classify(idea, how, ev, main[s] in flagged)
            if c and tier.get(s, 0) <= HIDDEN_TIER:
                nxt = ann.get(s, {}).get("next") or next_step(con, main[s], c)
                miss = missing(s)
                if len(miss) >= 2:
                    grounding[s] = miss
                    nxt = (nxt + "; " if nxt else "") + "*Needs grounding:* read " + "; ".join(link(w) for w in miss[:3])
                gems[c].append((s, idea, how, ev, nxt))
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
                 "Scores (idea / how / evidence, 1–5) are shown where the work was scored in full.\n")
        for w in canon:
            sc = ""
            if w in main:
                i, h, e = axes(con, main[w]); sc = f" — idea {i:g}, how {h:g}, evidence {e:g}"
            src_ = []
            if w in exp: src_.append("on two or more independent expert reading lists")
            if cites[w]: src_.append(f"cited as prior work by {cites[w]} pieces")
            why = ann.get(w, {}).get("summary") or ("; ".join(src_) if src_ else "widely read")
            y = (work[w][2] or "")[:4]
            L.append(f"- **{link(w)}** ({byline(w)}{', ' + y if y else ''}). {why}{sc}.")
        L.append("\n## Hidden gems, by what each needs next\n\nStrong ideas (idea score 3.75 or more, no red flags) with fewer than 50 likes, claps or citations.\n")
        any_gem = False
        for key, label in CLASSES:
            if not gems.get(key): continue
            any_gem = True; L.append(f"### {label}\n")
            for s, i, h, e, nxt in sorted(gems[key], key=lambda g: -g[1]):
                y = (srcinfo[s][4] or "")[:4]
                L.append(f"- **{link(s)}** ({byline(s)}{', ' + y if y else ''}). Idea {i:g}, how {h:g}, evidence {e:g}."
                         + (f" *Next:* {nxt}" if nxt else ""))
            L.append("")
        if not any_gem: L.append("None found in this scan yet.\n")
        L.append("## Protagonists\n\nThe people whose work this field's writing cites most, counted by distinct citing pieces. "
                 "Used to find work, never to score it.\n")
        for n in prots:
            ws = sorted(pw[n] & set(citers), key=lambda w: -cites[w])[:3]
            L.append(f"- **{n}**: cited by {len(pc[n])} pieces. Key works: " + "; ".join(link(w) for w in ws) + ".")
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
        index_rows.append((t, len(scored), len(canon), sum(len(v) for v in gems.values()), len(prots), len(concepts), len(related)))
    # ---- index and exports
    I = ["# Best of the rest: open reading lists for governance\n",
         "Reading lists for governance fields: the canon, the hidden gems and the people doing the work. "
         "Every scored pick is judged on the idea, the how and the evidence, never on author, venue or popularity, "
         "and every score links to the sources behind it.\n", "## Topics\n"]
    for root in [t for t, x in topics.items() if x["parent"] == "gov"]:
        I.append(f"### {topics[root]['name']}\n")
        for t in [l for l in leaves if topics[l]["parent"] == root]:
            r = next((x for x in index_rows if x[0] == t), None)
            if r and r[1] >= 30:
                I.append(f"- [{topics[t]['name']}](topics/{t}.md): {r[1]} pieces scored, {r[3]} hidden gem{'s' if r[3] != 1 else ''}")
            elif r and r[1]:
                I.append(f"- [{topics[t]['name']}](topics/{t}.md): early list from {r[1]} pieces; full scan in progress")
            else:
                I.append(f"- {topics[t]['name']}: scan in progress")
        I.append("")
    fund = os.path.join(out, ".github", "FUNDING.yml")
    if os.path.exists(fund):
        links = re.findall(r"https://[^\s\"\]]+", open(fund).read())
        if links:
            I.append("## Support this work\n\nThe lists are free and openly licensed. If they save you time, you can "
                     f"[support the project]({links[0]}) with a one-off contribution of any amount.\n")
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
