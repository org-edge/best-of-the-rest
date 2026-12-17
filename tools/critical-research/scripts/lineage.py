#!/usr/bin/env python3
"""Idea lineage cards (v8 pilot): check and table.

  lineage.py check CARD.json [...]
  lineage.py table CARD_DIR [ADV_DIR] OUT.md
"""
import json, sys, glob, os

CLASSES = {1: "emerging", 2: "emerging", 3: "evolving", 4: "mature", 5: "mature"}


def check(p):
    d = json.load(open(p)); e = []
    for k in ("idea", "concept", "name", "definition", "merges", "origin", "precursors", "origin_searches",
              "graph_earliest", "uptake", "adoption", "maturity"):
        if k not in d: e.append(f"missing {k}")
    if e: return d, e
    b = d.get("boundary") or {}
    if not (b.get("nearest") and b.get("difference")): e.append("boundary needs nearest and difference")
    o = d["origin"]
    for k in ("originator", "date", "title", "url", "quote"):
        if not o.get(k): e.append(f"origin missing {k}")
    if o.get("quote") and len(o["quote"].split()) > 30: e.append("origin quote over 30 words")
    if len(d["origin_searches"]) < 3: e.append("fewer than 3 origin searches")
    for m in d["merges"]:
        if m.get("decision") not in ("merge", "keep separate") or not m.get("reason"):
            e.append(f"merge {m.get('concept')} needs decision and reason")
    for a in d["adoption"]:
        if not (a.get("name") and a.get("year") and a.get("url")): e.append("adoption entry needs name, year, url")
    ms = d["maturity"]
    if ms.get("score") not in (1, 2, 3, 4, 5) or not ms.get("rationale"): e.append("maturity needs score 1-5 and rationale")
    u = d["uptake"]
    for k in ("by_year", "author_groups", "extends", "critiques"):
        if k not in u: e.append(f"uptake missing {k}")
    return d, e


def contested(d):
    return d["uptake"]["critiques"] >= max(1, d["uptake"]["extends"])


def main():
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "check":
        bad = 0
        for p in a:
            d, e = check(p)
            if e:
                bad += 1; print("FAIL", p); [print("  -", x) for x in e]
            else:
                s = d["maturity"]["score"]
                print(f"ok   {d['idea']} {d['name'][:50]}: origin {d['origin']['originator']} {d['origin']['date']}"
                      f"{' (cross-field: ' + d['origin']['cross_field'] + ')' if d['origin'].get('cross_field') else ''};"
                      f" maturity {s} {CLASSES[s]}{' contested' if contested(d) else ''}")
        sys.exit(1 if bad else 0)
    if cmd == "table":
        cards, out = a[0], a[-1]
        adv = a[1] if len(a) == 3 else None
        L = ["| Idea | Origin | Cross-field | Graph earliest | Maturity | Adopted | Adversarial |", "|---|---|---|---|---|---|---|"]
        for p in sorted(glob.glob(os.path.join(cards, "*.json"))):
            d, e = check(p)
            if e: continue
            s = d["maturity"]["score"]
            av = ""
            if adv and os.path.exists(os.path.join(adv, os.path.basename(p))):
                r = json.load(open(os.path.join(adv, os.path.basename(p))))
                av = "; ".join(f"{k}: {v.get('verdict')}" for k, v in r.get("checks", {}).items())
            L.append(f"| {d['name']} | {d['origin']['originator']}, {d['origin']['date']} | {d['origin'].get('cross_field') or '–'} | "
                     f"{d['graph_earliest'].get('date','')} | {s} {CLASSES[s]}{' (contested)' if contested(d) else ''} | "
                     f"{len(d['adoption'])} | {av} |")
        open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
