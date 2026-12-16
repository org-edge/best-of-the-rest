#!/usr/bin/env python3
"""Critical research v3: per-domain knowledge graph and scorecard validator.

Each domain is a folder holding graph.db (SQLite). Ontology: references/ontology.md.

  cr.py init      DIR                       create DIR/graph.db
  cr.py load      DIR candidates.csv        load sources and popularity
  cr.py find      DIR KIND [TEXT]           list claims|concepts|precedents|objections matching TEXT
  cr.py add       DIR SCORECARD.json        validate, apply rules, store
  cr.py check     DIR SCORECARD.json        validate only
  cr.py unread    DIR SOURCE_ID REASON      record a source that could not be read in full
  cr.py report    DIR SOURCE_ID [SCORER]    explained scorecard (markdown)
  cr.py table     DIR                       CSV: source, scorer, idea, how, flags, popularity
  cr.py agree     DIR SCORER_A SCORER_B     Krippendorff's alpha on shared sources
  cr.py stats     DIR [SCORER]              quality vs popularity (Spearman)
  cr.py gems      DIR [MIN_IDEA] [MAX_TIER] best-of-the-rest shortlist
  cr.py export    DIR OUTDIR                Neo4j-ready nodes.csv and edges.csv (optional)
  cr.py tidy      DIR                       remove records no scorecard links to
  cr.py merge     DIR KIND KEEP DROP...     merge duplicate claims|concepts|precedents|objections

The scorer supplies judgements and records; this script applies every rule that
can be applied mechanically, so the same records always give the same scores.
"""
import re, csv, collections, json, os, sqlite3, statistics, sys

VERDICTS = ["fits", "overstated", "misused", "contradicted", "unverifiable", "superseded"]
FLAGS = ["misrepresentation", "sensationalism", "demeaning_group",
         "fails_own_values", "selective_evidence"]
JUDGED = ["novelty", "anchoring", "mechanism", "resilience"]
RELATIONS = ["proposes", "extends", "critiques", "describes"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics(id TEXT PRIMARY KEY, name TEXT, parent TEXT, description TEXT, cadence TEXT);
CREATE TABLE IF NOT EXISTS topic_links(a TEXT, b TEXT, rel TEXT, PRIMARY KEY(a, b, rel));
CREATE TABLE IF NOT EXISTS source_topics(source TEXT, topic TEXT, is_primary INTEGER DEFAULT 0, PRIMARY KEY(source, topic));
CREATE TABLE IF NOT EXISTS works(id TEXT PRIMARY KEY, title TEXT, url TEXT, year TEXT, kind TEXT, source_id TEXT);
CREATE TABLE IF NOT EXISTS work_refs(card INTEGER, local_id TEXT, work TEXT, PRIMARY KEY(card, local_id));
CREATE TABLE IF NOT EXISTS people(id TEXT PRIMARY KEY, name TEXT, key TEXT UNIQUE, url TEXT);
CREATE TABLE IF NOT EXISTS collections(id TEXT PRIMARY KEY, kind TEXT, title TEXT, main_work TEXT, author_key TEXT, topic TEXT, first_public TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS collection_items(collection TEXT, item TEXT, role TEXT, first_public TEXT, url TEXT, label TEXT, PRIMARY KEY(collection, item));
CREATE TABLE IF NOT EXISTS coverage(source TEXT, scorer TEXT, topic TEXT, fieldmap_date TEXT, item_kind TEXT, item_id TEXT, status TEXT, location TEXT, note TEXT, PRIMARY KEY(source, scorer, topic, item_kind, item_id));
CREATE TABLE IF NOT EXISTS institutions(id TEXT PRIMARY KEY, name TEXT, key TEXT UNIQUE, kind TEXT, url TEXT);
CREATE TABLE IF NOT EXISTS authored(person TEXT, work TEXT, PRIMARY KEY(person, work));
CREATE TABLE IF NOT EXISTS published_by(institution TEXT, work TEXT, PRIMARY KEY(institution, work));
CREATE TABLE IF NOT EXISTS affiliated(person TEXT, institution TEXT, PRIMARY KEY(person, institution));
CREATE TABLE IF NOT EXISTS forums(id TEXT PRIMARY KEY, name TEXT, kind TEXT, url TEXT, topic TEXT);
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, domain TEXT, title TEXT, author TEXT, year TEXT,
  url TEXT, venue TEXT, venue_type TEXT, access TEXT DEFAULT 'pending', access_note TEXT, fulltext_url TEXT);
CREATE TABLE IF NOT EXISTS popularity(source TEXT, metric TEXT, value REAL, tier INTEGER, verified TEXT,
  layer TEXT, PRIMARY KEY(source, metric));
CREATE TABLE IF NOT EXISTS claims(id TEXT PRIMARY KEY, text TEXT, kind TEXT);
CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY, claim TEXT, verdict TEXT, note TEXT,
  checked_by TEXT, source_context TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS evidence(check_id INTEGER, url TEXT, title TEXT, stance TEXT, read INTEGER);
CREATE TABLE IF NOT EXISTS concepts(id TEXT PRIMARY KEY, name TEXT, description TEXT);
CREATE TABLE IF NOT EXISTS precedents(id TEXT PRIMARY KEY, name TEXT, kind TEXT);
CREATE TABLE IF NOT EXISTS objections(id TEXT PRIMARY KEY, text TEXT);
CREATE TABLE IF NOT EXISTS scorecards(id INTEGER PRIMARY KEY, source TEXT, scorer TEXT, read_depth TEXT,
  contrary_engaged INTEGER, idea REAL, how REAL, style TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(source, scorer));
CREATE TABLE IF NOT EXISTS makes(card INTEGER, source TEXT, claim TEXT, local_id TEXT, use TEXT);
CREATE TABLE IF NOT EXISTS concept_links(card INTEGER, source TEXT, concept TEXT, relation TEXT);
CREATE TABLE IF NOT EXISTS precedent_links(card INTEGER, source TEXT, precedent TEXT, local_id TEXT, apt INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS objection_links(card INTEGER, source TEXT, objection TEXT, local_id TEXT,
  resolved INTEGER, raised_by_source INTEGER, how TEXT);
CREATE TABLE IF NOT EXISTS prior_work(card INTEGER, source TEXT, local_id TEXT, title TEXT, url TEXT, relation TEXT,
  target_source TEXT);
CREATE TABLE IF NOT EXISTS quotes(card INTEGER, local_id TEXT, text TEXT, location TEXT);
CREATE TABLE IF NOT EXISTS flags(card INTEGER, flag TEXT, reason TEXT, refs TEXT);
CREATE TABLE IF NOT EXISTS scores(card INTEGER, dimension TEXT, judged INTEGER, final REAL, reason TEXT,
  refs TEXT, rule TEXT, PRIMARY KEY(card, dimension));
"""

MIGRATIONS = [("sources", "first_public", "TEXT"), ("sources", "first_public_basis", "TEXT"),
              ("checks", "as_of", "TEXT"), ("checks", "current_verdict", "TEXT"),
              ("evidence", "date", "TEXT"), ("prior_work", "date", "TEXT"), ("prior_work", "found_by", "TEXT")]

def connect(d):
    con = sqlite3.connect(os.path.join(d, "graph.db"), timeout=120)
    con.executescript(SCHEMA)
    for t, c, typ in MIGRATIONS:
        if c not in [r[1] for r in con.execute(f"PRAGMA table_info({t})")]:
            con.execute(f"ALTER TABLE {t} ADD COLUMN {c} {typ}")
    return con

# ---------------------------------------------------------------- dates (v3)
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

def date_order(a, b):
    """Compare two partial ISO dates. Returns 'before', 'after' or 'same' (same at the coarser granularity)."""
    pa, pb = [int(x) for x in a.split("-")], [int(x) for x in b.split("-")]
    n = min(len(pa), len(pb))
    if pa[:n] < pb[:n]: return "before"
    if pa[:n] > pb[:n]: return "after"
    return "same"

def same_text(con, table, col, text):
    """Reuse a node whose text matches exactly (ignoring case and spacing), so resubmitted cards don't duplicate it."""
    if not text: return None
    key = " ".join(str(text).lower().split())
    for i, t in con.execute(f"SELECT id, {col} FROM {table}"):
        if t and " ".join(t.lower().split()) == key: return i
    return None

def next_id(con, table, prefix):
    """Never reuses an id: ids freed by merges stay retired (a high-water mark per prefix is kept)."""
    con.execute("CREATE TABLE IF NOT EXISTS id_counter(prefix TEXT PRIMARY KEY, last INTEGER)")
    hw = con.execute("SELECT last FROM id_counter WHERE prefix=?", (prefix,)).fetchone()
    nums = [int(r[0][len(prefix) + 1:]) for r in con.execute(f"SELECT id FROM {table} WHERE id LIKE ?", (prefix + "-%",))
            if r[0][len(prefix) + 1:].isdigit()]
    n = max([hw[0] if hw else 0] + nums) + 1
    con.execute("INSERT OR REPLACE INTO id_counter VALUES(?,?)", (prefix, n))
    return f"{prefix}-{n:04d}"

def tier(v):
    v = float(v)
    return 1 if v < 10 else 2 if v < 50 else 3 if v < 250 else 4 if v < 1000 else 5

# ---------------------------------------------------------------- loading
def load(d, path):
    con = connect(d); n = 0
    for r in csv.DictReader(open(path, newline="", encoding="utf-8")):
        con.execute("""INSERT INTO sources(id,domain,title,author,year,url,venue,venue_type,fulltext_url)
            VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, url=excluded.url,
            venue=excluded.venue, venue_type=excluded.venue_type, fulltext_url=excluded.fulltext_url""",
            (r["id"], r.get("domain"), r.get("title"), r.get("author"), r.get("year"), r.get("url"),
             r.get("venue"), r.get("venue_type"), r.get("fulltext_url") or r.get("url")))
        if r.get("pop_value") not in (None, ""):
            try:
                val = float(str(r["pop_value"]).replace(",", ""))
                t = int(r["pop_tier"]) if r.get("pop_tier") else tier(val)
            except ValueError:
                val, t = None, int(r["pop_tier"]) if r.get("pop_tier") else None
            layer = "academic" if (r.get("pop_metric") or "").lower().startswith("cit") else "general"
            con.execute("INSERT OR REPLACE INTO popularity VALUES(?,?,?,?,?,?)",
                        (r["id"], r.get("pop_metric"), val, t, r.get("pop_verified"), layer))
        elif r.get("pop_tier"):
            con.execute("INSERT OR REPLACE INTO popularity VALUES(?,?,?,?,?,?)",
                        (r["id"], r.get("pop_metric") or "estimate", None, int(r["pop_tier"]), "N", "general"))
        n += 1
    con.commit(); print(f"loaded {n} sources")

def find(d, kind, text=""):
    con = connect(d); t = f"%{text}%"
    if kind == "claims":
        q = """SELECT c.id, c.text, (SELECT verdict FROM checks k WHERE k.claim=c.id ORDER BY k.id DESC LIMIT 1),
               (SELECT COUNT(DISTINCT source) FROM makes m WHERE m.claim=c.id) FROM claims c WHERE c.text LIKE ?"""
        for r in con.execute(q, (t,)): print(f"{r[0]} [{r[2]}; used by {r[3]}] {r[1]}")
    elif kind == "concepts":
        for r in con.execute("SELECT id,name,description FROM concepts WHERE name LIKE ? OR description LIKE ?", (t, t)):
            print(f"{r[0]} {r[1]}: {r[2] or ''}")
    elif kind == "precedents":
        q = """SELECT p.id, p.name, p.kind, SUM(CASE WHEN l.apt=0 THEN 1 ELSE 0 END), COUNT(l.source)
               FROM precedents p LEFT JOIN precedent_links l ON l.precedent=p.id WHERE p.name LIKE ? GROUP BY p.id"""
        for r in con.execute(q, (t,)): print(f"{r[0]} {r[1]} ({r[2]}); judged inapt {r[3]} of {r[4]} uses")
    elif kind == "objections":
        q = """SELECT o.id, o.text, COUNT(l.source), SUM(l.resolved) FROM objections o
               LEFT JOIN objection_links l ON l.objection=o.id WHERE o.text LIKE ? GROUP BY o.id"""
        for r in con.execute(q, (t,)): print(f"{r[0]} (raised {r[2]}, resolved {r[3] or 0}) {r[1]}")
    else:
        print("KIND must be claims, concepts, precedents or objections")

def unread(d, sid, reason):
    con = connect(d)
    con.execute("UPDATE sources SET access='unread', access_note=? WHERE id=?", (reason, sid))
    con.commit(); print(f"{sid} recorded as unread: not scored")

# ---------------------------------------------------------------- validation
def latest_verdict(con, cid):
    r = con.execute("SELECT verdict FROM checks WHERE claim=? ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
    return r[0] if r else None

def validate(con, sc):
    e = []
    sid = sc.get("source_id")
    if not sid or not con.execute("SELECT 1 FROM sources WHERE id=?", (sid,)).fetchone():
        e.append("source_id missing or not loaded in this domain")
    if not sc.get("scorer"): e.append("scorer missing")
    if sc.get("read_depth") != "full":
        e.append("only full-text reads can be scored: use `cr.py unread` for this source")
    ids = {}
    claims = sc.get("claims", [])
    if not 1 <= len(claims) <= 5 and claims: e.append("1 to 5 load-bearing claims")
    for c in claims:
        lid = c.get("id")
        if not lid or not lid.startswith("C"): e.append("claim ids must start with C"); continue
        ids[lid] = c
        if c.get("ref"):
            if not con.execute("SELECT 1 FROM claims WHERE id=?", (c["ref"],)).fetchone():
                e.append(f"{lid}: ref {c['ref']} not in graph")
            elif not c.get("verdict") and not latest_verdict(con, c["ref"]):
                e.append(f"{lid}: ref {c['ref']} has no check yet; give a verdict and sources")
        else:
            if not c.get("text"): e.append(f"{lid}: text missing")
            if not c.get("verdict"): e.append(f"{lid}: verdict missing")
        if c.get("verdict"):
            if c["verdict"] not in VERDICTS: e.append(f"{lid}: bad verdict")
            if c["verdict"] != "unverifiable":
                srcs = c.get("sources", [])
                if not srcs: e.append(f"{lid}: a verdict needs sources")
                elif not any(s.get("read") is True for s in srcs):
                    e.append(f"{lid}: needs at least one source marked read: true (opened, not just a search title)")
    for kind, pre in [("prior_work", "P"), ("precedents", "A"), ("objections", "O"), ("quotes", "Q"), ("concepts", "K")]:
        for it in sc.get(kind, []):
            lid = str(it.get("id", ""))
            if not lid.startswith(pre): e.append(f"{kind} id {lid} must start with {pre}")
            ids[lid] = it
            if it.get("ref"):
                table = {"precedents": "precedents", "objections": "objections", "concepts": "concepts"}.get(kind)
                if table and not con.execute(f"SELECT 1 FROM {table} WHERE id=?", (it["ref"],)).fetchone():
                    e.append(f"{lid}: ref {it['ref']} not in graph")
    for q in sc.get("quotes", []):
        if len(q.get("text", "").split()) >= 15: e.append(f"quote {q['id']} must be under 15 words")
    for k in sc.get("concepts", []):
        if k.get("relation") not in RELATIONS: e.append(f"concept {k.get('id')}: relation must be one of {RELATIONS}")
    if not sc.get("prior_work"): e.append("novelty needs at least one named prior work")
    # v3: time-aware rules
    fp = str(sc.get("first_public", ""))
    if not DATE_RE.match(fp): e.append("first_public missing or not YYYY[-MM[-DD]] (date of the first public version)")
    if not str(sc.get("first_public_basis", "")).strip(): e.append("first_public_basis missing (e.g. 'arXiv v1', 'post date')")
    for c in claims:
        for s_ in c.get("sources", []):
            if s_.get("date") and not DATE_RE.match(str(s_["date"])): e.append(f"{c.get('id')}: evidence date must be YYYY[-MM[-DD]]")
        if c.get("verdict") == "superseded" and DATE_RE.match(fp):
            later = [s_ for s_ in c.get("sources", []) if s_.get("read") and DATE_RE.match(str(s_.get("date", ""))) and date_order(str(s_["date"]), fp) == "after"]
            if not later: e.append(f"{c.get('id')}: superseded needs a read source dated after first_public showing what changed")
        if c.get("current_verdict") and c["current_verdict"] not in VERDICTS: e.append(f"{c.get('id')}: bad current_verdict")
    pw = {p.get("id"): p for p in sc.get("prior_work", [])}
    for p in pw.values():
        if not DATE_RE.match(str(p.get("date", ""))): e.append(f"{p.get('id')}: prior work needs a date (first public version)")
    if DATE_RE.match(fp) and "novelty" in sc.get("scores", {}):
        nov = sc["scores"]["novelty"]; prefs = [r for r in nov.get("refs", []) if r in pw]
        order = {}
        for r in prefs:
            p = pw[r]
            if p.get("relation") == "echoes": e.append(f"novelty cites {r}, an echo (later work); echoes cannot count against novelty"); continue
            if DATE_RE.match(str(p.get("date", ""))):
                order[r] = date_order(str(p["date"]), fp)
                if order[r] == "after": e.append(f"novelty cites {r} dated {p['date']}, after the source ({fp}); only earlier work counts")
        if prefs and order and all(v == "same" for v in order.values()) and nov.get("score", 5) < 3:
            e.append("novelty below 3 rests only on contemporaneous work (same period, order unknown); that cannot by itself push novelty below 3")
    s = sc.get("scores", {})
    for dname in JUDGED:
        x = s.get(dname)
        if not x: e.append(f"score {dname} missing"); continue
        if x.get("score") not in (1, 2, 3, 4, 5): e.append(f"{dname}: score must be 1-5")
        if not str(x.get("reason", "")).strip(): e.append(f"{dname}: reason missing")
        if not x.get("refs"): e.append(f"{dname}: refs missing")
        for r in x.get("refs", []):
            if r not in ids: e.append(f"{dname}: ref {r} not in this scorecard")
    if "novelty" in s and not any(str(r).startswith("P") or str(r).startswith("K") for r in s["novelty"].get("refs", [])):
        e.append("novelty must cite prior work (P*) or a concept (K*)")
    for f in sc.get("flags", []):
        if f.get("flag") not in FLAGS: e.append(f"unknown flag {f.get('flag')}")
        if not f.get("refs") or any(r not in ids for r in f.get("refs", [])): e.append(f"flag {f.get('flag')}: refs missing or unknown")
    return e

# ---------------------------------------------------------------- rules
def consistency_from(verdicts, contrary_engaged):
    verdicts = ["fits" if v == "superseded" else v for v in verdicts]
    if not verdicts: return 3, "no checkable load-bearing claims: unsupported, not contradicted"
    n = verdicts.count("contradicted")
    if n >= 2 or n / len(verdicts) >= 0.5: return 1, "core claims contradicted"
    if n or "misused" in verdicts: return 2, "a load-bearing claim is misused or contradicted"
    if "overstated" in verdicts or "unverifiable" in verdicts: return 3, "some claims overstated or unverifiable"
    if not contrary_engaged: return 4, "all claims fit; main contrary evidence not engaged"
    return 5, "all claims fit and main contrary evidence engaged"

def apply_rules(sc, verdicts):
    s = sc["scores"]; out = {}
    out["novelty"] = (s["novelty"]["score"], s["novelty"]["score"], "")
    a = s["anchoring"]["score"]; rule = ""
    bad = [p["id"] for p in sc.get("precedents", []) if p.get("apt") is False]
    if bad and a > 3: a, rule = 3, f"capped at 3: precedent judged inapt or misused ({', '.join(bad)})"
    out["anchoring"] = (s["anchoring"]["score"], a, rule)
    c, crule = consistency_from(verdicts, sc.get("contrary_engaged", False))
    flags = sc.get("flags", [])
    if flags and c > 2: c, crule = 2, crule + "; capped at 2 by red flag"
    out["consistency"] = (None, c, "computed: " + crule)
    out["mechanism"] = (s["mechanism"]["score"], s["mechanism"]["score"], "")
    r = s["resilience"]["score"]; rule = ""
    obj = sc.get("objections", []); res = sum(1 for o in obj if o.get("resolved"))
    cap = 2 if not obj or res == 0 else 3 if res < len(obj) / 2 else 5
    if r > cap: r, rule = cap, f"capped at {cap}: {res} of {len(obj)} objections resolved"
    out["resilience"] = (s["resilience"]["score"], r, rule)
    idea = round(statistics.mean(out[k][1] for k in ("novelty", "anchoring")), 2)  # v3: evidence is its own axis
    how = round(statistics.mean(out[k][1] for k in ("mechanism", "resilience")), 2)
    if len(flags) >= 2 and idea > 2: idea = 2.0
    return out, idea, how

# ---------------------------------------------------------------- add
def add(d, path, dry=False):
    sc = json.load(open(path, encoding="utf-8"))
    con = connect(d)
    con.isolation_level = None
    con.execute("BEGIN IMMEDIATE")
    try:
        errs = validate(con, sc)
        if errs:
            con.execute("ROLLBACK"); print("INVALID: " + "; ".join(errs)); return False
        if dry:
            con.execute("ROLLBACK"); print("VALID"); return True
        sid, scorer = sc["source_id"], sc["scorer"]
        old = con.execute("SELECT id FROM scorecards WHERE source=? AND scorer=?", (sid, scorer)).fetchone()
        if old:
            for t in ("makes", "concept_links", "precedent_links", "objection_links", "prior_work", "quotes", "flags", "scores"):
                con.execute(f"DELETE FROM {t} WHERE card=?", old)
            con.execute("DELETE FROM scorecards WHERE id=?", old)
        cur = con.execute("INSERT INTO scorecards(source,scorer,read_depth,contrary_engaged,style) VALUES(?,?,?,?,?)",
                          (sid, scorer, sc["read_depth"], int(bool(sc.get("contrary_engaged"))), json.dumps(sc.get("style", {}))))
        card = cur.lastrowid
        verdicts = []; local_map = {}
        for c in sc.get("claims", []):
            cid = c.get("ref")
            if not cid:
                cid = same_text(con, "claims", "text", c["text"])
            if not cid:
                cid = next_id(con, "claims", "CL")
                con.execute("INSERT INTO claims VALUES(?,?,?)", (cid, c["text"], c.get("kind", "")))
            if c.get("verdict"):
                k = con.execute("INSERT INTO checks(claim,verdict,note,checked_by,source_context,as_of,current_verdict) VALUES(?,?,?,?,?,?,?)",
                                (cid, c["verdict"], c.get("note", ""), scorer, sid, sc.get("first_public"), c.get("current_verdict")))
                for s_ in c.get("sources", []):
                    con.execute("INSERT INTO evidence(check_id,url,title,stance,read,date) VALUES(?,?,?,?,?,?)",
                                (k.lastrowid, s_.get("url"), s_.get("title"), s_.get("stance"), int(bool(s_.get("read"))), s_.get("date")))
            verdicts.append(latest_verdict(con, cid))
            con.execute("INSERT INTO makes VALUES(?,?,?,?,?)", (card, sid, cid, c["id"], c.get("use", "")))
            local_map[c["id"]] = cid
        for k in sc.get("concepts", []):
            kid = k.get("ref")
            if not kid:
                kid = same_text(con, "concepts", "name", k.get("name"))
            if not kid:
                kid = next_id(con, "concepts", "K")
                con.execute("INSERT INTO concepts VALUES(?,?,?)", (kid, k.get("name"), k.get("description", "")))
            con.execute("INSERT INTO concept_links VALUES(?,?,?,?)", (card, sid, kid, k["relation"]))
            local_map[k["id"]] = kid
        for p in sc.get("precedents", []):
            pid = p.get("ref")
            if not pid:
                pid = same_text(con, "precedents", "name", p.get("name"))
            if not pid:
                pid = next_id(con, "precedents", "PR")
                con.execute("INSERT INTO precedents VALUES(?,?,?)", (pid, p.get("name"), p.get("kind", "")))
            con.execute("INSERT INTO precedent_links VALUES(?,?,?,?,?,?)",
                        (card, sid, pid, p["id"], int(p.get("apt") is not False), p.get("note", "")))
            local_map[p["id"]] = pid
        for o in sc.get("objections", []):
            oid = o.get("ref")
            if not oid:
                oid = same_text(con, "objections", "text", o.get("text"))
            if not oid:
                oid = next_id(con, "objections", "OB")
                con.execute("INSERT INTO objections VALUES(?,?)", (oid, o.get("text")))
            con.execute("INSERT INTO objection_links VALUES(?,?,?,?,?,?,?)",
                        (card, sid, oid, o["id"], int(bool(o.get("resolved"))), int(bool(o.get("raised_by_paper", True))), o.get("how", "")))
            local_map[o["id"]] = oid
        for p in sc.get("prior_work", []):
            con.execute("INSERT INTO prior_work(card,source,local_id,title,url,relation,target_source,date,found_by) VALUES(?,?,?,?,?,?,?,?,?)",
                        (card, sid, p["id"], p.get("title"), p.get("url"), p.get("relation", ""), p.get("source_ref"), p.get("date"), p.get("found_by")))
        for q in sc.get("quotes", []):
            con.execute("INSERT INTO quotes VALUES(?,?,?,?)", (card, q["id"], q["text"], q.get("where", "")))
        for f in sc.get("flags", []):
            con.execute("INSERT INTO flags VALUES(?,?,?,?)", (card, f["flag"], f.get("reason", ""),
                        json.dumps([local_map.get(r, r) for r in f["refs"]])))
        out, idea, how = apply_rules(sc, verdicts)
        for dname, (j, fin, rule) in out.items():
            src = sc["scores"].get(dname, {})
            refs = src.get("refs") or [c["id"] for c in sc.get("claims", [])]
            con.execute("INSERT INTO scores VALUES(?,?,?,?,?,?,?)",
                        (card, dname, j, fin, src.get("reason", ""), json.dumps([local_map.get(r, r) for r in refs]), rule))
        con.execute("UPDATE scorecards SET idea=?, how=? WHERE id=?", (idea, how, card))
        con.execute("UPDATE sources SET access='full', first_public=?, first_public_basis=? WHERE id=?",
                    (sc.get("first_public"), sc.get("first_public_basis"), sid))
        con.execute("COMMIT")
        print(f"stored {sid} / {scorer}: idea {idea}, how {how}")
        return True
    except Exception:
        con.execute("ROLLBACK"); raise

# ---------------------------------------------------------------- outputs
def report(d, sid, scorer=None):
    con = connect(d)
    s = con.execute("SELECT title,url,venue,venue_type FROM sources WHERE id=?", (sid,)).fetchone()
    pop = con.execute("SELECT metric,value,tier,verified FROM popularity WHERE source=?", (sid,)).fetchall()
    L = [f"# {sid}: {s[0]}", f"<{s[1]}> · {s[2] or ''} ({s[3]})",
         "Popularity: " + ("; ".join(f"{m} {v:g} (tier {t}, verified {vf})" if v is not None else f"{m} tier {t}" for m, v, t, vf in pop) or "none recorded"), ""]
    q = "SELECT id,scorer,read_depth,contrary_engaged,idea,how,style FROM scorecards WHERE source=?"
    args = [sid] + ([scorer] if scorer else [])
    if scorer: q += " AND scorer=?"
    for card, sc, depth, ce, idea, how, style in con.execute(q, args).fetchall():
        L += [f"## Scorer {sc} — idea {idea} · how {how}", "", "| Dimension | Score | Why | Records |", "| --- | --- | --- | --- |"]
        for dname in ("novelty", "anchoring", "consistency", "mechanism", "resilience"):
            fin, reason, refs, rule = con.execute("SELECT final,reason,refs,rule FROM scores WHERE card=? AND dimension=?", (card, dname)).fetchone()
            why = (reason or "") + (f" [{rule}]" if rule else "")
            L.append(f"| {dname} | {fin:g} | {why.strip()} | {', '.join(json.loads(refs))} |")
        L += ["", "| Claim | Verdict | Note | Evidence |", "| --- | --- | --- | --- |"]
        for cid, text, use in con.execute("SELECT m.claim, c.text, m.use FROM makes m JOIN claims c ON c.id=m.claim WHERE m.card=?", (card,)):
            k = con.execute("SELECT id,verdict,note,checked_by FROM checks WHERE claim=? ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
            ev = con.execute("SELECT url,stance,read FROM evidence WHERE check_id=?", (k[0],)).fetchall()
            evs = "; ".join(f"[{st}{'' if r else ', unread'}]({u})" for u, st, r in ev)
            L.append(f"| {cid}: {text} | {k[1]} (by {k[3]}) | {k[2]} | {evs} |")
        L += [""]
        for label, qq in [("Concepts", "SELECT c.id||' '||c.name||' ('||l.relation||')' FROM concept_links l JOIN concepts c ON c.id=l.concept WHERE card=?"),
                          ("Precedents", "SELECT p.id||' '||p.name||CASE WHEN l.apt=0 THEN ' (inapt)' ELSE '' END||' '||COALESCE(l.note,'') FROM precedent_links l JOIN precedents p ON p.id=l.precedent WHERE card=?"),
                          ("Objections", "SELECT o.id||' '||o.text||CASE WHEN l.resolved=1 THEN ' (resolved: '||COALESCE(l.how,'')||')' ELSE ' (unresolved)' END FROM objection_links l JOIN objections o ON o.id=l.objection WHERE card=?"),
                          ("Prior work", "SELECT local_id||' '||title||' — '||COALESCE(relation,'') FROM prior_work WHERE card=?"),
                          ("Red flags", "SELECT flag||': '||reason FROM flags WHERE card=?")]:
            rows = [r[0] for r in con.execute(qq, (card,))]
            L.append(f"**{label}:** " + ("; ".join(rows) if rows else "none"))
        st = json.loads(style or "{}")
        if st.get("description"): L.append(f"**Style (not scored):** {st['description']}")
        L.append(f"Contrary evidence engaged: {'yes' if ce else 'no'}\n")
    print("\n".join(L))

def rows(con, scorer=None):
    q = """SELECT s.id, s.venue_type, c.scorer, c.idea, c.how,
           (SELECT COUNT(*) FROM flags f WHERE f.card=c.id),
           (SELECT MAX(tier) FROM popularity p WHERE p.source=s.id),
           (SELECT MAX(verified) FROM popularity p WHERE p.source=s.id)
           FROM scorecards c JOIN sources s ON s.id=c.source"""
    if scorer: q += " WHERE c.scorer=?"; return con.execute(q, (scorer,)).fetchall()
    return con.execute(q).fetchall()

def table(d):
    con = connect(d); print("source,venue_type,scorer,idea,how,flags,pop_tier,pop_verified")
    for r in rows(con): print(",".join("" if x is None else str(x) for x in r))
    n = con.execute("SELECT COUNT(*) FROM sources WHERE access='unread'").fetchone()[0]
    print(f"# unread (not scored): {n}")

def agree(d, a, b):
    import krippendorff, numpy as np
    con = connect(d)
    for dim in ("idea", "how", "novelty", "anchoring", "consistency", "mechanism", "resilience"):
        def v(s):
            if dim in ("idea", "how"):
                return dict(con.execute(f"SELECT source,{dim} FROM scorecards WHERE scorer=?", (s,)).fetchall())
            return dict(con.execute("SELECT c.source,x.final FROM scorecards c JOIN scores x ON x.card=c.id WHERE c.scorer=? AND x.dimension=?", (s, dim)).fetchall())
        va, vb = v(a), v(b); keys = sorted(set(va) & set(vb))
        if len(keys) < 3: print(f"{dim}: fewer than 3 shared sources"); continue
        data = np.array([[va[k] for k in keys], [vb[k] for k in keys]], float)
        print(f"{dim}: alpha={krippendorff.alpha(reliability_data=data, level_of_measurement='interval'):.2f} n={len(keys)}")

def stats(d, scorer=None):
    from scipy.stats import spearmanr
    con = connect(d); R = [r for r in rows(con, scorer) if r[6] is not None]
    def show(label, sub):
        if len(sub) < 5: print(f"{label}: n={len(sub)} (too few)"); return
        rho, p = spearmanr([r[3] for r in sub], [r[6] for r in sub])
        print(f"{label}: rho={rho:.2f} p={p:.3f} n={len(sub)}")
    show("all", R); show("verified popularity", [r for r in R if r[7] == "Y"])
    for vt in sorted({r[1] for r in R}): show(f"  {vt}", [r for r in R if r[1] == vt])

def gems(d, min_idea=3.75, max_tier=2):
    con = connect(d)
    q = """SELECT s.id, s.title, s.url, s.venue_type, AVG(c.idea), AVG(c.how), MAX(p.tier),
           SUM((SELECT COUNT(*) FROM flags f WHERE f.card=c.id))
           FROM sources s JOIN scorecards c ON c.source=s.id LEFT JOIN popularity p ON p.source=s.id
           GROUP BY s.id HAVING AVG(c.idea)>=? AND (MAX(p.tier)<=? OR MAX(p.tier) IS NULL) AND SUM((SELECT COUNT(*) FROM flags f WHERE f.card=c.id))=0
           ORDER BY AVG(c.idea) DESC"""
    print("source,title,url,venue_type,idea,how,pop_tier")
    for r in con.execute(q, (float(min_idea), int(max_tier))):
        print(",".join(f'"{x}"' if isinstance(x, str) else ("" if x is None else f"{x:.2f}" if isinstance(x, float) else str(x)) for x in r[:7]))

def tidy(d):
    """Remove records no scorecard links to (left behind by resubmitted cards)."""
    con = connect(d); n = {}
    orphan_claims = [r[0] for r in con.execute("SELECT id FROM claims WHERE id NOT IN (SELECT claim FROM makes)")]
    for cid in orphan_claims:
        for (kid,) in con.execute("SELECT id FROM checks WHERE claim=?", (cid,)).fetchall():
            con.execute("DELETE FROM evidence WHERE check_id=?", (kid,))
        con.execute("DELETE FROM checks WHERE claim=?", (cid,)); con.execute("DELETE FROM claims WHERE id=?", (cid,))
    n["claims"] = len(orphan_claims)
    for table, link, col in [("concepts", "concept_links", "concept"), ("precedents", "precedent_links", "precedent"),
                             ("objections", "objection_links", "objection")]:
        n[table] = con.execute(f"DELETE FROM {table} WHERE id NOT IN (SELECT {col} FROM {link})").rowcount
    con.commit(); print("removed orphans:", n)

def merge(d, kind, keep, drops):
    """Merge duplicate nodes into KEEP. kind: claims|concepts|precedents|objections."""
    con = connect(d)
    link = {"claims": ("makes", "claim"), "concepts": ("concept_links", "concept"),
            "precedents": ("precedent_links", "precedent"), "objections": ("objection_links", "objection")}[kind]
    for x in drops:
        con.execute(f"UPDATE {link[0]} SET {link[1]}=? WHERE {link[1]}=?", (keep, x))
        if kind == "claims": con.execute("UPDATE checks SET claim=? WHERE claim=?", (keep, x))
        con.execute(f"DELETE FROM {kind} WHERE id=?", (x,))
        for (card, refs) in con.execute("SELECT card, refs FROM scores").fetchall():
            if x in refs:
                con.execute("UPDATE scores SET refs=? WHERE card=? AND refs=?", (refs.replace(f'"{x}"', f'"{keep}"'), card, refs))
    con.commit(); print(f"merged {len(drops)} into {keep}")

def export(d, out):
    con = connect(d); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "nodes.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id:ID", "label:LABEL", "name", "detail"])
        for r in con.execute("SELECT id,title,venue_type FROM sources"): w.writerow([r[0], "Source", r[1], r[2]])
        for r in con.execute("SELECT id,text,(SELECT verdict FROM checks k WHERE k.claim=claims.id ORDER BY k.id DESC LIMIT 1) FROM claims"): w.writerow([r[0], "Claim", r[1], r[2]])
        for r in con.execute("SELECT id,name,description FROM concepts"): w.writerow([r[0], "Concept", r[1], r[2]])
        for r in con.execute("SELECT id,name,kind FROM precedents"): w.writerow([r[0], "Precedent", r[1], r[2]])
        for r in con.execute("SELECT id,text,'' FROM objections"): w.writerow([r[0], "Objection", r[1], ""])
    with open(os.path.join(out, "edges.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow([":START_ID", ":END_ID", ":TYPE", "detail"])
        for r in con.execute("SELECT DISTINCT source,claim,use FROM makes"): w.writerow([r[0], r[1], "MAKES", r[2]])
        for r in con.execute("SELECT DISTINCT source,concept,relation FROM concept_links"): w.writerow([r[0], r[1], r[2].upper(), ""])
        for r in con.execute("SELECT DISTINCT source,precedent,apt FROM precedent_links"): w.writerow([r[0], r[1], "USES_PRECEDENT", "apt" if r[2] else "inapt"])
        for r in con.execute("SELECT DISTINCT source,objection,resolved FROM objection_links"): w.writerow([r[0], r[1], "RESOLVES" if r[2] else "RAISES", ""])
        for r in con.execute("SELECT DISTINCT source,target_source,relation FROM prior_work WHERE target_source IS NOT NULL"): w.writerow([r[0], r[1], "DERIVES_FROM", r[2]])
    print(f"exported to {out}")

# ---------------------------------------------------------------- v4: topics
def load_topics(d, path):
    con = connect(d); o = json.load(open(path))
    for t in o["topics"]:
        con.execute("INSERT OR REPLACE INTO topics VALUES(?,?,?,?,?)", (t["id"], t["name"], t.get("parent"), t.get("description"), t.get("cadence")))
        if t.get("parent"):
            con.execute("INSERT OR IGNORE INTO topic_links VALUES(?,?,?)", (t["id"], t["parent"], "broader"))
            con.execute("INSERT OR IGNORE INTO topic_links VALUES(?,?,?)", (t["parent"], t["id"], "narrower"))
    for a, b in o.get("related", []):
        con.execute("INSERT OR IGNORE INTO topic_links VALUES(?,?,?)", (a, b, "related"))
        con.execute("INSERT OR IGNORE INTO topic_links VALUES(?,?,?)", (b, a, "related"))
    con.commit(); print("topics", len(o["topics"]))

def tag(d, path):
    """CSV: source,topic,is_primary. Each source needs exactly one primary topic; topics must be leaves."""
    con = connect(d); n = 0; errs = []
    leaves = {r[0] for r in con.execute("SELECT id FROM topics WHERE id NOT IN (SELECT parent FROM topics WHERE parent IS NOT NULL)")}
    prim = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r["topic"] not in leaves: errs.append(f"{r['source']}: {r['topic']} is not a leaf topic"); continue
        if not con.execute("SELECT 1 FROM sources WHERE id=?", (r["source"],)).fetchone(): errs.append(f"{r['source']}: unknown source"); continue
        p = int(r.get("is_primary") or 0); prim[r["source"]] = prim.get(r["source"], 0) + p
        con.execute("INSERT OR REPLACE INTO source_topics VALUES(?,?,?)", (r["source"], r["topic"], p)); n += 1
    errs += [f"{s_}: {k} primary topics" for s_, k in prim.items() if k != 1]
    if errs: con.rollback(); print("INVALID:", "; ".join(errs[:20])); return False
    con.commit(); print("tagged", n, "rows for", len(prim), "sources"); return True


def _wkey(url, title):
    u = (url or "").strip().lower().rstrip("/")
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u if u else "t:" + " ".join(re.findall(r"[a-z0-9]+", (title or "").lower()))[:120]

def build_works(d):
    """One Work node per distinct publication: every scored source, plus every distinct prior work."""
    con = connect(d); keys = {}
    for wid, url, title in con.execute("SELECT id, url, title FROM works"):
        keys[_wkey(url, title)] = wid
    n = 0
    for sid, title, url, year in con.execute("SELECT id, title, url, year FROM sources").fetchall():
        if not con.execute("SELECT 1 FROM works WHERE id=?", (sid,)).fetchone():
            con.execute("INSERT INTO works VALUES(?,?,?,?,?,?)", (sid, title, url, year, "source", sid)); n += 1
        keys[_wkey(url, title)] = sid
    for card, lid, title, url, tgt, date in con.execute("SELECT card, local_id, title, url, target_source, date FROM prior_work").fetchall():
        cur = con.execute("SELECT r.work FROM work_refs r JOIN works w ON w.id=r.work WHERE r.card=? AND r.local_id=?", (card, lid)).fetchone()
        wid = cur[0] if cur else (tgt if tgt and con.execute("SELECT 1 FROM works WHERE id=?", (tgt,)).fetchone() else keys.get(_wkey(url, title)))
        if not wid:
            wid = next_id(con, "works", "W")
            con.execute("INSERT INTO works VALUES(?,?,?,?,?,?)", (wid, title, url, (date or "")[:4], "prior", None))
            keys[_wkey(url, title)] = wid; n += 1
        con.execute("INSERT OR REPLACE INTO work_refs VALUES(?,?,?)", (card, lid, wid))
    con.commit(); print("works added", n, "total", con.execute("SELECT count(*) FROM works").fetchone()[0])

def load_people(d, path):
    """CSV: work,person,affiliation,institution_kind,publisher. One row per author (or one row with person empty for an institutional author)."""
    con = connect(d); n = 0
    def key(x): return " ".join(re.findall(r"[a-z0-9]+", x.lower()))
    def get(table, pre, name, kind=None):
        k = key(name); r = con.execute(f"SELECT id FROM {table} WHERE key=?", (k,)).fetchone()
        if r: return r[0]
        i = next_id(con, table, pre)
        if table == "people": con.execute("INSERT INTO people(id,name,key) VALUES(?,?,?)", (i, name, k))
        else: con.execute("INSERT INTO institutions(id,name,key,kind) VALUES(?,?,?,?)", (i, name, k, kind))
        return i
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        w = r["work"].strip()
        if not con.execute("SELECT 1 FROM works WHERE id=?", (w,)).fetchone(): continue
        if r.get("person", "").strip():
            pid = get("people", "PE", r["person"].strip()); con.execute("INSERT OR IGNORE INTO authored VALUES(?,?)", (pid, w)); n += 1
            if r.get("affiliation", "").strip():
                iid = get("institutions", "IN", r["affiliation"].strip(), r.get("institution_kind"))
                con.execute("INSERT OR IGNORE INTO affiliated VALUES(?,?)", (pid, iid))
        if r.get("publisher", "").strip():
            iid = get("institutions", "IN", r["publisher"].strip(), r.get("institution_kind"))
            con.execute("INSERT OR IGNORE INTO published_by VALUES(?,?)", (iid, w))
    con.commit(); print("authorship rows", n, "people", con.execute("SELECT count(*) FROM people").fetchone()[0],
                        "institutions", con.execute("SELECT count(*) FROM institutions").fetchone()[0])


def merge_works(d, threshold=0.5):
    """Merge Work nodes that are the same publication cited differently: same year (or one blank),
    a shared author or publisher, and overlapping title words. The scanned-source node wins."""
    con = connect(d)
    stop = set("the of and a an in on for to by with from is what about at as its their how".split())
    def toks(t): return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in stop and not w.isdigit() and len(w) > 2}
    W = {r[0]: dict(title=r[1], url=r[2], year=(r[3] or "")[:4], src=r[4]) for r in con.execute("SELECT id,title,url,year,source_id FROM works")}
    who = collections.defaultdict(set)
    for p, w in con.execute("SELECT person, work FROM authored"): who[w].add(p)
    for i, w in con.execute("SELECT institution, work FROM published_by"):
        if not who[w]: who[w].add(i)
    ids = sorted(W, key=lambda w: (W[w]["src"] is None, not W[w]["url"], w)); gone = set(); merged = 0
    for a in ids:
        if a in gone: continue
        ta = toks(W[a]["title"])
        for b in ids:
            if b == a or b in gone or W[b]["src"]: continue
            if W[a]["year"] and W[b]["year"] and W[a]["year"] != W[b]["year"]: continue
            if not (who[a] & who[b]): continue
            tb = toks(W[b]["title"])
            if not ta or not tb or len(ta & tb) / min(len(ta), len(tb)) < threshold: continue
            con.execute("UPDATE work_refs SET work=? WHERE work=?", (a, b))
            for t in ("authored", "published_by"):
                col = "person" if t == "authored" else "institution"
                for (x,) in con.execute(f"SELECT {col} FROM {t} WHERE work=?", (b,)).fetchall():
                    con.execute(f"INSERT OR IGNORE INTO {t} VALUES(?,?)", (x, a))
                con.execute(f"DELETE FROM {t} WHERE work=?", (b,))
            con.execute("DELETE FROM works WHERE id=?", (b,)); gone.add(b); merged += 1
    con.commit(); print("works merged", merged, "remaining", con.execute("SELECT count(*) FROM works").fetchone()[0])


CADENCE_DAYS = {"quarterly": 91, "semiannual": 182, "annual": 365}

def refresh_plan(d, topic, today=None):
    """List the work a refresh of TOPIC needs: unscored candidates tagged to it, and factual claims
    whose latest check is older than the topic's cadence (re-checked for current_verdict only;
    as-of verdicts and scores never change on refresh)."""
    import datetime
    con = connect(d)
    today = datetime.date.fromisoformat(today) if today else datetime.date.today()
    cad = (con.execute("SELECT cadence FROM topics WHERE id=?", (topic,)).fetchone() or [""])[0]
    days = CADENCE_DAYS.get(cad, 182)
    new = [r[0] for r in con.execute("""SELECT s.id FROM sources s JOIN source_topics t ON t.source=s.id
              WHERE t.topic=? AND s.id NOT IN (SELECT source FROM scorecards)""", (topic,))]
    stale = []
    for cid, kind, created in con.execute("""SELECT cl.id, cl.kind, max(k.created) FROM claims cl JOIN checks k ON k.claim=cl.id
              JOIN makes m ON m.claim=cl.id JOIN source_topics t ON t.source=m.source
              WHERE t.topic=? GROUP BY cl.id""", (topic,)):
        if kind not in ("fact", "statistic", "empirical"): continue
        if (today - datetime.date.fromisoformat(created[:10])).days >= days: stale.append(cid)
    scored = con.execute("SELECT count(DISTINCT s.source) FROM scorecards s JOIN source_topics t ON t.source=s.source WHERE t.topic=?", (topic,)).fetchone()[0]
    print(json.dumps({"topic": topic, "cadence": cad or "default", "window_days": days, "already_scored": scored,
                      "score_new": new, "recheck_claims_current_verdict": stale}, indent=1))


def add_coverage(d, path):
    """Validate and store a coverage card (v5): one record per field-map item."""
    card = json.load(open(path)); con = connect(d)
    src, scorer, topic = card["source"], card["scorer"], card["topic"]
    fm = json.load(open(os.path.join(d, f"fieldmap_{topic}.json")))
    want = {("canon", x["id"]) for x in fm["canon"]} | {("idea", x["id"]) for x in fm["ideas"]} | {("objection", x["id"]) for x in fm["objections"]}
    errs = []
    if card.get("fieldmap_date") != fm["date"]: errs.append(f"fieldmap_date must be {fm['date']}")
    got = {}
    for it in card["items"]:
        k = (it["kind"], it["id"])
        if k not in want: errs.append(f"unknown field-map item {k}")
        if it["status"] not in ("fair", "misrepresented", "absent"): errs.append(f"bad status {it['status']} for {k}")
        if it["status"] != "absent" and not it.get("location"): errs.append(f"{k}: location needed when present")
        got[k] = it
    miss = want - set(got)
    if miss: errs.append(f"{len(miss)} field-map items not assessed, e.g. {sorted(miss)[:3]}")
    if errs:
        print("INVALID"); [print(" -", e) for e in errs]; return False
    con.execute("DELETE FROM coverage WHERE source=? AND scorer=? AND topic=?", (src, scorer, topic))
    for (kind, iid), it in got.items():
        con.execute("INSERT INTO coverage VALUES(?,?,?,?,?,?,?,?,?)", (src, scorer, topic, fm["date"], kind, iid, it["status"], it.get("location", ""), it.get("note", "")))
    con.commit()
    fair = sum(1 for it in got.values() if it["status"] == "fair"); mis = sum(1 for it in got.values() if it["status"] == "misrepresented")
    print(f"stored {src} {topic}: coverage {fair}/{len(want)} = {fair/len(want):.2f}, misrepresented {mis}"); return True


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    cmd = a[0]
    if cmd == "init": connect(a[1]); print("ok")
    elif cmd == "load": load(a[1], a[2])
    elif cmd == "find": find(a[1], a[2], a[3] if len(a) > 3 else "")
    elif cmd == "add": sys.exit(0 if add(a[1], a[2]) else 1)
    elif cmd == "check": add(a[1], a[2], dry=True)
    elif cmd == "unread": unread(a[1], a[2], " ".join(a[3:]))
    elif cmd == "report": report(a[1], a[2], a[3] if len(a) > 3 else None)
    elif cmd == "table": table(a[1])
    elif cmd == "agree": agree(a[1], a[2], a[3])
    elif cmd == "stats": stats(a[1], a[2] if len(a) > 2 else None)
    elif cmd == "gems": gems(a[1], *a[2:4])
    elif cmd == "export": export(a[1], a[2])
    elif cmd == "tidy": tidy(a[1])
    elif cmd == "merge": merge(a[1], a[2], a[3], a[4:])
    elif cmd == "topics": load_topics(a[1], a[2])
    elif cmd == "tag": sys.exit(0 if tag(a[1], a[2]) else 1)
    elif cmd == "works": build_works(a[1])
    elif cmd == "mergeworks": merge_works(a[1])
    elif cmd == "refresh": refresh_plan(a[1], a[2], a[3] if len(a) > 3 else None)
    elif cmd == "people": load_people(a[1], a[2])
    elif cmd == "coverage": sys.exit(0 if add_coverage(a[1], a[2]) else 1)
    else: print(__doc__)
