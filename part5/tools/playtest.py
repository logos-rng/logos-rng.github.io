#!/usr/bin/env python3
"""Static playtest for part4/game.js — walks every branch and reports reachability.

Parses game.js with esprima (no JS runtime needed), rebuilds the scenario graph,
then explores all choice paths with dominance pruning on (trust, risk, clues).
Run:  python3 part4/tools/playtest.py
"""
import sys, os, re, json
import esprima

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "game.js")


def lit(node):
    if node.type == "UnaryExpression" and node.operator == "-":
        return -lit(node.argument)
    if node.type == "Literal":
        return node.value
    if node.type == "TemplateLiteral":
        return "".join(q.value.cooked if hasattr(q.value, "cooked") else q.value.raw for q in node.quasis)
    if node.type == "BinaryExpression" and node.operator == "+":
        return lit(node.left) + lit(node.right)
    if node.type == "Identifier":
        return {"undefined": None}.get(node.name, node.name)
    raise ValueError("cannot literal: " + node.type)


def obj(node):
    out = {}
    for p in node.properties:
        key = p.key.name if p.key.type == "Identifier" else p.key.value
        out[key] = p.value
    return out


def find_var(ast, name):
    stack = [ast]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
            continue
        if not hasattr(node, "type"):
            continue
        if node.type == "VariableDeclaration":
            for d in node.declarations:
                if d.id.type == "Identifier" and d.id.name == name:
                    return d.init
        for k, v in vars(node).items():
            if k in ("type", "range", "loc"):
                continue
            if isinstance(v, (list, esprima.nodes.Node)):
                stack.append(v)
    return None


def resolve_conditions(src_text):
    """Turn a resolver body into [(cond, target)] plus fallback."""
    body = src_text
    rules = []
    for m in re.finditer(r'if\s*\((.+?)\)\s*return\s*"([^"]+)";', body, re.S):
        cond = m.group(1)
        py = cond
        py = re.sub(r'has\("([^"]+)"\)', r'has("\1")', py)
        py = py.replace("s.clues.length", "len(clues)")
        py = py.replace("&&", " and ")
        py = re.sub(r'\bs\.trust\b', "trust", py)
        py = re.sub(r'\bs\.risk\b', "risk", py)
        rules.append((py, m.group(2)))
    fallback = re.findall(r'return\s*"([^"]+)";', body)
    return rules, fallback[-1] if fallback else None


def main():
    src = open(SRC, encoding="utf-8").read()
    ast = esprima.parseScript(src, {"range": True})

    nodes_raw = obj(find_var(ast, "NODES"))
    clues = {k: lit(obj(v)["label"]) for k, v in obj(find_var(ast, "CLUES")).items()}
    endings = [lit(obj(v)["id"]) for v in find_var(ast, "ENDING_LIST").elements]
    chapters = [lit(obj(v)["title"]) for v in find_var(ast, "CHAPTERS").elements]
    jumps_raw = obj(find_var(ast, "JUMPS"))
    start = lit(find_var(ast, "START_NODE"))

    nodes = {}
    resolvers = {}
    for k, v in nodes_raw.items():
        o = obj(v)
        if "resolve" in o:
            rules, fallback = resolve_conditions(src[o["resolve"].range[0]:o["resolve"].range[1]])
            resolvers[k] = (lit(o["ep"]), rules, fallback)
            continue
        n = {"ep": lit(o["ep"]) if "ep" in o else None,
             "pov": lit(o["pov"]) if "pov" in o else None,
             "tag": lit(o["tag"]) if "tag" in o else "",
             "choices": [], "ending": None, "answer": None}
        if "html" in o:
            n["html"] = lit(o["html"])
        if "ending" in o:
            e = obj(o["ending"])
            n["ending"] = {kk: lit(vv) for kk, vv in e.items()}
        if "answer" in o:
            n["answer"] = [lit(x) for x in o["answer"].elements]
            n["onCorrect"] = lit(o["onCorrect"])
            n["onWrong"] = lit(o["onWrong"])
            n["reward"] = {kk: lit(vv) for kk, vv in obj(o["reward"]).items()} if "reward" in o else {}
        for c in o.get("choices", esprima.parseScript("[]").body[0].expression).elements if "choices" in o else []:
            co = obj(c)
            d = obj(co["d"]) if "d" in co else {}
            n["choices"].append({
                "t": lit(co["t"]), "sub": lit(co["sub"]) if "sub" in co else "",
                "next": lit(co["next"]), "d": {kk: lit(vv) for kk, vv in d.items()}
            })
        nodes[k] = n

    errors = []

    # structural checks
    for k, n in nodes.items():
        targets = [c["next"] for c in n["choices"]]
        if n["answer"]:
            targets += [n["onCorrect"], n["onWrong"]]
        for t in targets:
            if t not in nodes and t not in resolvers:
                errors.append(f"{k}: missing target {t}")
        for c in n["choices"]:
            cid = c["d"].get("c")
            if cid and cid not in clues:
                errors.append(f"{k}: unknown clue {cid}")
            if not (c["t"] or "").strip():
                errors.append(f"{k}: empty choice label")
        if not n["choices"] and not n["ending"] and not n["answer"]:
            errors.append(f"{k}: dead end (no choices, no ending)")
        if n["ending"] and not (n["ending"].get("desc") or "").strip():
            errors.append(f"{k}: ending without desc")
    for k, (ep, rules, fb) in resolvers.items():
        for _, t in rules + [(None, fb)]:
            if t not in nodes and t not in resolvers:
                errors.append(f"{k}: resolver target {t} missing")

    # ending coverage
    end_ids = {n["ending"]["id"] for n in nodes.values() if n["ending"]}
    for e in endings:
        if e not in end_ids:
            errors.append(f"ending list id {e} has no node")
    if len(end_ids) != len(endings):
        errors.append(f"ending count mismatch {len(end_ids)} vs {len(endings)}")

    # graph walk with dominance pruning
    MAXC = len(clues)
    visited = {k: [] for k in list(nodes) + list(resolvers)}
    reached_nodes, reached_endings, paths = set(), {}, 0
    best = {}

    def dominated(key, trust, risk, cl):
        for (t2, r2, c2) in visited.get(key, []):
            if t2 >= trust and r2 <= risk and c2.issuperset(cl):
                return True
        return False

    def mark(key, trust, risk, cl):
        visited.setdefault(key, []).append((trust, risk, cl))

    seen_states = set()

    def walk(key, trust, risk, cl, depth=0, seen=None):
        nonlocal paths
        if seen is not None:
            seen.update(cl)
        if depth > 200:
            errors.append("possible infinite walk at " + key)
            return
        if dominated(key, trust, risk, cl):
            return
        mark(key, trust, risk, cl)
        if key in resolvers:
            ep, rules, fb = resolvers[key]
            target = fb
            for cond, tgt in rules:
                try:
                    ok = eval(cond, {}, {"has": lambda i: i in cl, "trust": trust, "risk": risk, "clues": cl})
                except Exception as ex:
                    errors.append(f"resolver {key}: cannot eval {cond}: {ex}")
                    ok = False
                if ok:
                    target = tgt
                    break
            walk(target, trust, risk, cl, depth + 1, seen)
            return
        n = nodes[key]
        reached_nodes.add(key)
        if n["ending"]:
            eid = n["ending"]["id"]
            reached_endings.setdefault(eid, (trust, risk, len(cl)))
            paths += 1
            return
        if n["answer"]:
            walk(n["onWrong"], trust, risk, cl, depth + 1, seen)
            rw = n["reward"]
            walk(n["onCorrect"], rw.get("t", 0) + trust, risk, set(cl) | ({rw["c"]} if "c" in rw else set()), depth + 1, seen)
        for c in n["choices"]:
            d = c["d"]
            t2 = max(0, min(100, trust + d.get("t", 0)))
            r2 = max(0, min(100, risk + d.get("r", 0)))
            c2 = set(cl) | ({d["c"]} if "c" in d else set())
            walk(c["next"], t2, r2, c2, depth + 1, seen)

    all_seen = set()
    walk(start, 50, 10, set(), 0, all_seen)
    missing_clues = sorted(set(clues) - all_seen)
    if missing_clues:
        errors.append("clues never obtained: " + ", ".join(missing_clues))

    unreachable = [k for k in list(nodes) + list(resolvers) if k not in reached_nodes and k not in reached_endings and not (k in nodes and nodes[k]["ending"])]
    unreachable = [k for k in unreachable if k not in visited or not visited[k]]

    # jump-start reachability
    jump_targets = {lit(obj(v)["node"]) for v in jumps_raw.values()}
    for v in jumps_raw.values():
        jo = obj(v)
        for cid in [lit(x) for x in jo["clues"].elements]:
            if cid not in clues:
                errors.append(f"jump clue unknown: {cid}")
    for jt in jump_targets:
        if jt not in nodes:
            errors.append(f"jump target {jt} missing")

    print(f"clues: {len(clues)}  chapters: {len(chapters)}  nodes: {len(nodes)}  resolvers: {len(resolvers)}")
    print(f"reached nodes: {len(reached_nodes)} / {len(nodes)}")
    print("endings reached:")
    for e in endings:
        if e in reached_endings:
            t, r, nc = reached_endings[e]
            print(f"  ✓ {e:6s} (example path: trust {t}, risk {r}, clues {nc})")
        else:
            print(f"  ✗ {e:6s} NOT REACHABLE")
    if unreachable:
        print("unreachable:", sorted(unreachable))
    print("errors:", len(errors))
    for e in errors[:40]:
        print("  -", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
