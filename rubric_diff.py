"""Paired ordinal grader regression checks. Python 3.10+, standard library."""
import argparse
import json
import sys
from pathlib import Path


def compare(rows, threshold=7, cuts=(4,), tolerance=1):
    bounds = (*cuts, threshold)
    if any(type(x) is not int or not 1 <= x <= 10 for x in bounds) or list(bounds) != sorted(set(bounds)):
        raise ValueError("band boundaries must increase between 1 and 10")
    if type(tolerance) is not int or not 0 <= tolerance <= 10:
        raise ValueError("invalid tolerance")

    def band(x):
        return sum(x >= b for b in bounds)

    def measures(score, ref):
        delta = abs(score - ref)
        return dict(false_pass=int(score >= threshold > ref),
                    false_fail=int(score < threshold <= ref),
                    strict_miss=int(delta > tolerance or band(score) != band(ref)),
                    large_error=int(delta >= 3), absolute_error=delta)

    seen, groups = set(), {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) - {"id", "reference", "before", "after", "group"}:
            raise ValueError(f"unexpected fields at row {i}")
        key, group = row.get("id"), row.get("group", "default")
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError(f"invalid or duplicate id at row {i}")
        seen.add(key)
        if not isinstance(group, str) or not group.strip() or group == "all":
            raise ValueError(f"invalid group at row {i}")
        ref, old, new = (row.get(k) for k in ("reference", "before", "after"))
        if any(type(x) is not int or not 0 <= x <= 10 for x in (ref, old, new)):
            raise ValueError(f"expected integer scores 0..10 at row {i}")
        a, b = measures(old, ref), measures(new, ref)
        for label in ("all", group):
            stats = groups.setdefault(label, {"n": 0, "changed": 0, "metrics": {}})
            stats["n"] += 1
            stats["changed"] += old != new
            for name in a:
                bucket = stats["metrics"].setdefault(name, dict(before=0, after=0, improved=0, worsened=0))
                bucket["before"] += a[name]
                bucket["after"] += b[name]
                bucket["improved"] += b[name] < a[name]
                bucket["worsened"] += b[name] > a[name]
    if not seen:
        raise ValueError("empty benchmark")
    return groups


def read_rows(src):
    """Reject ambiguous objects instead of silently keeping the final score."""
    def unique(pairs):
        row = dict(pairs)
        if len(row) != len(pairs):
            raise ValueError("duplicate field")
        return row

    for number, line in enumerate(src, 1):
        try:
            yield json.loads(line, object_pairs_hook=unique)
        except (ValueError, RecursionError) as exc:
            # Never include untrusted keys or private input values in CI logs.
            reason = "duplicate field" if str(exc) == "duplicate field" else "invalid JSON"
            raise ValueError(f"{reason} at row {number}") from None


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="Paired scores in JSON Lines")
    cli.add_argument("--threshold", type=int, default=7)
    cli.add_argument("--cuts", type=int, nargs="*", default=[4], help="Optional lower band boundaries")
    cli.add_argument("--tolerance", type=int, default=1)
    cli.add_argument("--gate", choices=["off", "net", "each"], default="net")
    opts = cli.parse_args(args)
    try:
        with opts.input.open(encoding="utf-8-sig") as src:
            groups = compare(read_rows(src), opts.threshold, opts.cuts, opts.tolerance)
    except (ValueError, OSError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(groups, indent=2, sort_keys=True))
    for segment in groups.values():
        for metric in segment["metrics"].values():
            if (opts.gate == "net" and metric["after"] > metric["before"]) or (
                    opts.gate == "each" and metric["worsened"]):
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
