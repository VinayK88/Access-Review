"""Resolve nested grants and evaluate least-disruptive review options."""

from collections import defaultdict
from functools import lru_cache
from graphlib import TopologicalSorter

from studio import sample


def demo():
    return dict(rows=sample(), inherits={"settle": ["release"], "release": ["approve"],
                "admin": ["release", "request", "read"], "deploy": ["publish"]},
                conflicts=[["request", "approve"], ["publish", "admin"]],
                protected=["read"])


def expand(graph):
    """Retain one shortest witness per root and effective permission."""
    paths = {}
    for root in TopologicalSorter(graph).static_order():
        paths[root] = {root: [root]}
        for child in sorted(graph.get(root, [])):
            for grant, path in paths[child].items():
                candidate = [root] + path
                if grant not in paths[root] or len(candidate) < len(paths[root][grant]):
                    paths[root][grant] = candidate
    return paths


def plan(roots, paths, pairs, protected):
    def effective(keep):
        return {p for root in keep for p in paths[root]}

    original = effective(roots)
    required = original & protected

    @lru_cache(None)
    def visit(keep):
        grants = effective(keep)
        if not required <= grants:
            return None
        for pair in pairs:
            if set(pair) <= grants:
                # At least one side must disappear through every remaining path.
                choices = [visit(tuple(r for r in keep if p not in paths[r])) for p in pair]
                return min((x for x in choices if x is not None), default=None)
        removed = sorted(set(roots)-set(keep))
        return len(original-grants), len(removed), removed, sorted(original-grants)

    return visit(tuple(sorted(roots)))


def evaluate(data, now):
    graph = data["inherits"]
    pairs = data["conflicts"]
    if not pairs or any(len(p) != 2 or len(set(p)) != 2 for p in pairs):
        raise ValueError("each conflict needs two distinct permissions")
    if any(not isinstance(v, list) for v in graph.values()):
        raise ValueError("inheritance values must be lists")
    paths = expand(graph)
    users = defaultdict(set)
    for row in data["rows"]:
        p = row["permission"]
        paths.setdefault(p, {p: [p]})
        users[row["user"]].add(p)
    evidence = []
    direct = 0
    for user, roots in sorted(users.items()):
        witnesses = defaultdict(list)
        for root in sorted(roots):
            for p, path in paths[root].items():
                witnesses[p].append(path)
        hits = [pair for pair in pairs if set(pair) <= witnesses.keys()]
        if not hits:
            continue
        direct_hit = any(set(pair) <= roots for pair in hits)
        direct += direct_hit
        action = plan(roots, paths, pairs, set(data["protected"]))
        evidence.append(dict(user=user, direct=direct_hit, conflicts=hits,
                             paths=dict(witnesses), review=None if action is None else
                             dict(remove_direct=action[2], lost_effective=action[3])))
    return dict(metrics={"Direct conflicts": direct, "Effective conflicts": len(evidence),
                         "Hidden identities": len(evidence)-direct,
                         "No safe option": sum(r["review"] is None for r in evidence)},
                evidence=evidence)
