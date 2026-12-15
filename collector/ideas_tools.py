#!/usr/bin/env python3
"""Helpers for BLOCKWATCH "Game ideas" editions.

Used two ways:
  * imported by collect.py every run, to score how much the market has shifted
    since the latest ideas edition (writes shift.json to the data branch);
  * from the command line, when writing a new edition:
        python3 collector/ideas_tools.py stats    <latest.json>        # market summary to write ideas from
        python3 collector/ideas_tools.py baseline <latest.json>        # JSON "baseline" block to put in the edition
        python3 collector/ideas_tools.py comp     <latest.json> ID ... # frozen competitor entries for an idea

All category sizes use 24h-average players (avg24) so the day/night cycle doesn't look like a market shift.
"""
import json, os, statistics as st, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
IDEAS_DIR = os.path.join(HERE, "..", "ideas")


def size(g):
    return g.get("avg24") or g.get("playing") or 0


def category_summary(games):
    cats = {}
    for g in games:
        for k in (g.get("cats") or [])[:3]:
            cats.setdefault(k, []).append(g)
    out = {}
    for k, gs in cats.items():
        gs = sorted(gs, key=lambda g: -size(g))
        total = sum(size(g) for g in gs) or 1
        young = [g for g in gs if (g.get("ageDays") or 999) <= 120 and size(g) >= 3000]
        out[k] = {"players": round(total), "games": len(gs), "top": gs[0]["name"], "topId": gs[0]["id"],
                  "top1": round(size(gs[0]) / total * 100, 1),
                  "top3": round(sum(size(g) for g in gs[:3]) / total * 100, 1),
                  "newHits": len(young)}
    return out


def baseline(latest):
    games = latest["games"]
    top10 = [g["id"] for g in sorted(games, key=lambda g: -size(g))[:10]]
    big = [g["id"] for g in games if size(g) >= 15000]
    return {"takenAt": latest.get("ts"), "cats": category_summary(games), "top10": top10, "over15k": big}


def comp(latest, ids):
    G = {g["id"]: g for g in latest["games"]}
    out = []
    for i in ids:
        g = G.get(int(i))
        if not g:
            continue
        out.append({"id": g["id"], "name": g["name"], "players": g["playing"], "stage": g.get("stage"),
                    "trend7": g.get("trend7"), "ageDays": round(g["ageDays"]) if g.get("ageDays") is not None else None,
                    "like": g.get("like")})
    return out


def latest_edition():
    idx = None
    try:
        with open(os.path.join(IDEAS_DIR, "index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        ed_file = idx["editions"][0]["file"]
        with open(os.path.join(IDEAS_DIR, ed_file), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def shift(latest, ed=None):
    """Score how much the market moved since the edition was written. Returns a dict for shift.json."""
    ed = ed or latest_edition()
    now = latest.get("ts") or int(time.time())
    if not ed or not ed.get("baseline"):
        return {"checkedAt": now, "level": "unknown", "score": 0, "reasons": ["No baseline in the latest edition."]}
    base, games = ed["baseline"], latest["games"]
    cur = category_summary(games)
    G = {g["id"]: g for g in games}
    score, reasons = 0, []

    # 1. big categories growing/shrinking a lot (24h averages)
    for k, b in base["cats"].items():
        c = cur.get(k)
        if not c or b["players"] < 100000:
            continue
        rel = (c["players"] - b["players"]) / b["players"]
        if abs(rel) >= 0.40:
            score += 2; reasons.append(f"{k}: players {'up' if rel > 0 else 'down'} {abs(rel) * 100:.0f}% since the edition")
        elif abs(rel) >= 0.25:
            score += 1; reasons.append(f"{k}: players {'up' if rel > 0 else 'down'} {abs(rel) * 100:.0f}%")
        # 2. a category flipped between dominated and open
        if (b["top1"] < 45) != (c["top1"] < 45) and c["players"] >= 100000:
            score += 2; reasons.append(f"{k}: {'now dominated by ' + c['top'] if c['top1'] >= 45 else 'no longer dominated'} ({c['top1']:.0f}% top share)")

    # 3. new breakouts that didn't exist (above 15K) when the edition was written
    old_big = set(base.get("over15k", []))
    fresh = [g for g in games if size(g) >= 15000 and g["id"] not in old_big and (g.get("ageDays") or 999) <= 120]
    for g in sorted(fresh, key=lambda g: -size(g))[:4]:
        pts = 2 if size(g) >= 50000 else 1
        score += pts; reasons.append(f"new breakout: {g['name']} ({round(size(g)):,} avg players, {round(g.get('ageDays') or 0)}d old)")

    # 4. new entries in the top 10
    for gid in [g["id"] for g in sorted(games, key=lambda g: -size(g))[:10]]:
        if gid not in base.get("top10", []):
            score += 1; reasons.append(f"top 10 newcomer: {G[gid]['name']}")

    # 5. the evidence behind each idea moved a lot
    for idea in ed.get("ideas", []):
        ratios = [size(G[c["id"]]) / c["players"] for c in idea.get("competitors", []) if c["id"] in G and c.get("players")]
        if len(ratios) >= 2:
            r = st.median(ratios)
            if r <= 0.5:
                score += 2; reasons.append(f"idea '{idea['title']}': its games are down {100 - r * 100:.0f}% (evidence weakening)")
            elif r >= 2:
                score += 1; reasons.append(f"idea '{idea['title']}': its games are up {r * 100 - 100:.0f}%")

    level = "large" if score >= 6 else "decent" if score >= 3 else "small"
    days = round((now - (base.get("takenAt") or now)) / 86400, 1)
    return {"checkedAt": now, "edition": ed.get("edition"), "daysSinceEdition": days, "score": score,
            "level": level, "reasons": reasons[:12]}


def stats(latest):
    """Human-readable market summary used when writing a new edition."""
    games = latest["games"]
    cs = category_summary(games)
    print("CATEGORIES (24h-avg players, top share, new hits)")
    for k, c in sorted(cs.items(), key=lambda kv: -kv[1]["players"]):
        gs = [g for g in games if k in (g.get("cats") or [])]
        both = [g for g in gs if g.get("avg24") and g.get("avg24wk")]
        gr = (sum(g["avg24"] for g in both) / sum(g["avg24wk"] for g in both) - 1) * 100 if len(both) >= 3 else None
        likes = [g["like"] for g in gs if g.get("like") and g["playing"] >= 1000]
        print(f"  {k:10} {c['players']:>9,}  top {c['top1']:>4.0f}% ({c['top']})  top3 {c['top3']:>3.0f}%  newHits {c['newHits']:>3}  7d {'' if gr is None else f'{gr:+.0f}%'}  likes {st.mean(likes) if likes else 0:.0f}%")
    print("\nYOUNG HITS (<=120 days, >=3K players)")
    young = sorted([g for g in games if (g.get("ageDays") or 999) <= 120 and g["playing"] >= 3000], key=lambda g: -g["playing"])
    for g in young[:50]:
        print(f"  {g['id']} {g['name'][:36]:36} {g['playing']:>8,} age {g['ageDays']:>4.0f}d {g.get('stage') or '':8} wk {g.get('trend7')} likes {g.get('like')} {g.get('cats')} genre2={g.get('genre2')}")
    print("\nFASTEST RISING YOUNG GAMES (<=60 days, >=1K players)")
    ry = [g for g in games if (g.get("ageDays") or 999) <= 60 and g["playing"] >= 1000 and g.get("stage") in ("rising", "new")]
    for g in sorted(ry, key=lambda g: -(g.get("trend7") or 0))[:30]:
        print(f"  {g['id']} {g['name'][:36]:36} {g['playing']:>8,} age {g['ageDays']:>4.0f}d wk {g.get('trend7')} likes {g.get('like')} {g.get('cats')}")
    print("\nFADING YOUNG GAMES (<=120 days, >=3K players, stage fading)")
    for g in [g for g in young if g.get("stage") == "fading"][:20]:
        print(f"  {g['id']} {g['name'][:36]:36} {g['playing']:>8,} age {g['ageDays']:>4.0f}d wk {g.get('trend7')}")


if __name__ == "__main__":
    cmd, path = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        latest = json.load(f)
    if cmd == "stats":
        stats(latest)
    elif cmd == "baseline":
        print(json.dumps(baseline(latest), ensure_ascii=False))
    elif cmd == "comp":
        print(json.dumps(comp(latest, sys.argv[3:]), ensure_ascii=False, indent=1))
    elif cmd == "shift":
        print(json.dumps(shift(latest), ensure_ascii=False, indent=1))
