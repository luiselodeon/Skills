#!/usr/bin/env python3
"""
check_keywords.py
Verifica qué keywords/must-haves de la vacante aparecen en cv.json con la escritura exacta (lo que compara un ATS).
Uso:
  python check_keywords.py --cv cv.json --vacante vacante.json
  python check_keywords.py --cv cv.json "Power BI" "scikit-learn" "LLMs"
Sale con código 1 si falta algún must-have (o keyword posicional).
"""

import argparse
import json
import re
import sys


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)


def found(term, text):
    # Palabra completa e insensible a mayúsculas; "exact" indica si además coincide la capitalización.
    pat = rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])"
    m = re.search(pat, text, re.I)
    return (bool(m), bool(re.search(pat, text)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cv", required=True)
    p.add_argument("--vacante", help="vacante.json con must_have, nice_to_have y keywords")
    p.add_argument("terms", nargs="*")
    a = p.parse_args()
    with open(a.cv, encoding="utf-8") as f:
        text = "\n".join(strings(json.load(f)))

    groups = {"must_have": list(a.terms), "nice_to_have": [], "keywords": []}
    if a.vacante:
        with open(a.vacante, encoding="utf-8") as f:
            v = json.load(f)
        for k in groups:
            groups[k] += v.get(k, [])

    report, missing_must = {}, []
    for k, terms in groups.items():
        rows = []
        for t in dict.fromkeys(terms):
            ok, exact = found(t, text)
            rows.append({"term": t, "found": ok, "exact_case": exact})
            if k == "must_have" and not ok:
                missing_must.append(t)
        report[k] = rows
    total = len(report["must_have"])
    report["must_have_coverage"] = f"{total - len(missing_must)}/{total}"
    report["words"] = len(text.split())
    print(json.dumps(report, indent=2, ensure_ascii=False))
    sys.exit(1 if missing_must else 0)


if __name__ == "__main__":
    main()
