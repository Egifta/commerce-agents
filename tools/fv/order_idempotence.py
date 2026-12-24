"""Offline order_idempotence reference contract v1. Replaying a prior result requires matching request, order and terms with a settled prior success. False never implies permission to place another order.

--vectors prints input rows for an external adapter. Feed the resulting JSON
array with an added boolean 'observed' per row on stdin. A complete unique
truth table is mandatory. This is a proposed finite abstraction. It does
not authenticate observations, make runtime decisions or prove the product.
"""
import json
import sys
from itertools import product


FIELDS = "same_request same_order same_terms prior_success pending".split()
PATTERNS = "11110".split(",")


def reference(same_request, same_order, same_terms, prior_success, pending):
    return (same_request
            and same_order
            and same_terms
            and prior_success
            and not pending)


def cases():
    for bits in product((False, True), repeat=len(FIELDS)):
        yield dict(zip(FIELDS, bits))


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def compare(rows):
    if type(rows) is not list:
        return {"error": "expected array"}
    seen = set()
    for index, row in enumerate(rows):
        if (type(row) is not dict or set(row) != set(FIELDS) | {"observed"}
                or any(type(v) is not bool for v in row.values())):
            return {"error": "invalid observation", "row": index}
        values = tuple(row[k] for k in FIELDS)
        if values in seen:
            return {"error": "duplicate case", "row": index}
        seen.add(values)
        expected = reference(*values)
        if row["observed"] != expected:
            return {"counterexample": row, "expected": expected}
    if len(seen) != 2**len(FIELDS):
        return {"error": "incomplete table", "observed_count": len(seen)}
    return None


def self_test():
    rows = []
    for case in cases():
        bits = "".join(str(int(case[k])) for k in FIELDS)
        expected = any(len(p) == len(bits) and all(x in ("*", y) for x, y in zip(p, bits))
                       for p in PATTERNS)
        rows.append(dict(case, observed=expected))
    if compare(rows) or not any(r["observed"] for r in rows):
        raise AssertionError(compare(rows))
    for row in rows:
        row["observed"] = not row["observed"]
        if "counterexample" not in (compare(rows) or {}):
            raise AssertionError(row)
        row["observed"] = not row["observed"]
    for invalid in (rows[:-1], rows + rows[:1], [dict(rows[0], observed=1)] + rows[1:]):
        if not compare(invalid):
            raise AssertionError("invalid input accepted")
    print(f"PASS {len(rows)} vectors, {len(rows)} single-output mutations and 3 invalid batches")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif sys.argv[1:] == ["--vectors"]:
        print(json.dumps(list(cases())))
    elif sys.argv[1:]:
        sys.exit("Use --vectors, --self-test or JSON on stdin")
    else:
        try:
            problem = compare(json.load(sys.stdin, object_pairs_hook=unique))
        except (ValueError, RecursionError):
            problem = {"error": "invalid JSON"}
        print(json.dumps(problem or {"table": "MATCH", "contract": "order_idempotence.v1"}))
        sys.exit(int(bool(problem)))
