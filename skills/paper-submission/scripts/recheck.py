"""Read back saved UTF-8 drafts against a named binomial count table. Never edit them."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import unicodedata


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and value.strip() == value and bool(value) and not any(c in value for c in '\r\n\0')


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate field {key}")
        obj[key] = value
    return obj


def digest(raw):
    return sha256(raw).hexdigest()


def signature(fields):
    return digest(json.dumps(fields, ensure_ascii=False, sort_keys=True).encode())


def counts(raw):
    rows = csv.reader(io.StringIO(raw), strict=True)
    require(next(rows, None) == ["id", "batch", "successes", "trials"],
            "Expected columns id,batch,successes,trials")
    out = {}
    for n, row in enumerate(rows, 2):
        require(len(row) == 4 and all(text(x) for x in row), f"Invalid evidence row {n}")
        key, batch, a, b = row
        require((key, batch) not in out, f"Ambiguous evidence row {n}")
        require(all(re.fullmatch(r"[0-9]+", x) for x in (a, b)), f"Invalid count at row {n}")
        success, total = int(a), int(b)
        require(0 <= success <= total and total > 0, f"Invalid denominator or successes at row {n}")
        out[key, batch] = (success, total, n)
    require(out, "Empty evidence table")
    return out


# Accept one count and/or one percentage per target. Do not guess a denominator,
# parse ratios inside another number or silently accept ranges and signed bounds.
NUMBER = re.compile(r"(?<![0-9A-Za-z_.])([0-9]+(?:\.[0-9]+)?)\s*(?:/\s*([0-9]+)(?![0-9A-Za-z_]|\.\d|\s*/)|(%))")
QUALIFIER = re.compile(r"不超过|至少|至多|低于|高于|超过|不低于|并非|并未|没有|未达到|未达|不是|不等于|[≥≤<>±~～]|"
                       r"\b(?:more than|less than|at least|at most|over|under|between|not|never|below|above)\b", re.I)


# The CSV gives successes and trials only. A numerically equal change, bound
# or failure rate cannot be verified from that pair. Keep endpoints ("to") valid.
OTHER_METRIC = re.compile(
    r"失败|失敗|错误率|误差率|出错率|失误率|未成功|不成功|"
    r"\b(?:fail(?:s|ed|ing|ures?)?|unsuccessful|errors?[- ]rates?)\b", re.I)
BOUND = re.compile(
    r"小于|大于|不少于|不多于|不高于|不足|至低|以上|以下|起码|"
    r"\b(?:up to|greater than|fewer than|or (?:more|less|higher|lower|above|below))\b", re.I)
CHANGE_BEFORE = re.compile(
    r"(?:提高|提升|增加|下降|上升|降低|减少|增长|增幅|降幅|涨幅|变动|变化|增益|改善)"
    r"(?:了|为|约|达|近|幅度|相对|大约|多达|:|\s)*$|"
    r"\b(?:increas(?:e[ds]?|ing)|decreas(?:e[ds]?|ing)|improv(?:e[ds]?|ement)|"
    r"rose|fell|grew|risen|drop(?:ped)?|gain(?:ed)?|reduction|reduced|change[ds]?|higher|lower)"
    r"(?:\s+(?:by|of|about|approximately|nearly))?\s*[:=]?\s*$", re.I)
CHANGE_AFTER = re.compile(
    r"\s*[- ]?(?:的?(?:相对)?(?:增幅|降幅|增长|提升|提高|下降|增益)|"
    r"(?:relative\s+)?(?:increase|decrease|improvement|gain|drop|reduction|higher|lower|more|less)\b)", re.I)


def inspect_value(line, success, total, *, anchor=""):
    value = unicodedata.normalize("NFKC", line).replace("\\%", "%").replace("−", "-")
    # Locators often include the metric ("Failure rate:") or the verb
    # ("increased by"). Use that language but leave section numbers out.
    context = unicodedata.normalize("NFKC", anchor) + value
    matches = list(NUMBER.finditer(value))
    residual = NUMBER.sub(" ", value)
    if (not matches or len(matches) > 2 or len({bool(m[2]) for m in matches}) != len(matches)
            or QUALIFIER.search(context) or OTHER_METRIC.search(context) or BOUND.search(context)
            or re.search(r"[%/]|[0-9]|百分点|\bpercentage points?\b", residual, re.I)
            or any(re.search(r"[+\-–—]\s*$", value[:m.start()]) for m in matches)):
        return "ambiguous"
    prefix_size = len(context) - len(value)
    if any(CHANGE_BEFORE.search(context[:prefix_size + m.start()])
           or CHANGE_AFTER.match(value[m.end():]) for m in matches):
        return "ambiguous"
    for m in matches:
        if m[2]:
            if "." in m[1] or int(m[2]) == 0:
                return "ambiguous"
            if (int(m[1]), int(m[2])) != (success, total):
                return "mismatch"
        else:
            # Round half up to the precision the author actually displayed.
            factor = 10 ** len(m[1].partition(".")[2])
            scaled = Fraction(100 * success * factor, total)
            if Fraction(m[1]) * factor != int(scaled + Fraction(1, 2)):
                return "mismatch"
    return "matched"


def recheck(manifest, previous=None):
    config = Path(manifest).resolve(strict=True)
    root = config.parent
    snapshot = {}

    def read(name):
        require(text(name) and not Path(name).is_absolute() and not Path(name).drive,
                "Use nonempty project-relative paths")
        path = (root / name).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file(), f"Not a local project file: {name}")
        if name not in snapshot:
            snapshot[name] = (path, path.read_bytes())
        return snapshot[name][1].decode("utf-8-sig")

    spec = json.loads(read(config.name), object_pairs_hook=unique)
    require(isinstance(spec, dict) and set(spec) == {"source", "files", "claims"},
            "Expected source, files and claims")
    for key in ("files", "claims"):
        require(isinstance(spec[key], list) and spec[key], f"Supply a nonempty {key} list")
    table = counts(read(spec["source"]))
    issues, documents, writable = [], {}, set()
    seen = {config, snapshot[spec["source"]][0]}
    for f in spec["files"]:
        require(isinstance(f, dict) and set(f) == {"before", "saved", "allow"},
                "Each file needs before, saved and allow")
        name, allowed = f["saved"], f["allow"]
        require(isinstance(allowed, list) and all(text(a) for a in allowed)
                and len(set(allowed)) == len(allowed), "Use unique nonempty line prefixes for allow")
        before, saved = read(f["before"]), read(name)
        before_path, saved_path = snapshot[f["before"]][0], snapshot[name][0]
        require(before_path != saved_path and before_path not in seen and saved_path not in seen
                and not before_path.samefile(saved_path), "Supply distinct before and saved files")
        seen.update((before_path, saved_path))
        require(before.strip() and saved.strip(), "Empty manuscript")
        old, new = before.splitlines(), saved.splitlines()
        documents[name] = (old, new)
        permitted = set()
        require(not any(a.startswith(b) for a in allowed for b in allowed if a != b),
                "Overlapping allow prefixes")
        for anchor in allowed:
            rows = [[i for i, s in enumerate(lines, 1) if s.startswith(anchor)] for lines in (old, new)]
            if len(rows[0]) == 1 and rows[0] == rows[1] and rows[0][0] not in permitted:
                permitted.add(rows[0][0])
                writable.add((name, anchor))
            else:
                issues.append(dict(file=name, anchor=anchor, check="scope_unresolved"))
        if len(old) != len(new):
            issues.append(dict(file=name, check="layout_changed"))
        for i, (a, b) in enumerate(zip(old, new), 1):
            if a != b and i not in permitted:
                issues.append(dict(file=name, line=i, check="outside_scope"))

    prior = {}
    if previous is not None:
        report = json.loads(Path(previous).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        require(isinstance(report, dict) and report.get("schema") == 1 and isinstance(report.get("claims"), list)
                and report["claims"], "Expected a previous recheck report")
        for item in report["claims"]:
            require(isinstance(item, dict) and text(item.get("id")) and text(item.get("batch"))
                    and isinstance(item.get("signature"), str) and re.fullmatch("[0-9a-f]{64}", item["signature"])
                    and item["id"] not in prior, "Invalid previous claim")
            require(isinstance(item.get("targets"), list) and item["targets"] and
                    all(isinstance(t, dict) and text(t.get("file")) and text(t.get("anchor"))
                        for t in item["targets"]), "Invalid prior targets")
            prior[item["id"]] = item

    findings, ids, covered = [], set(), set()
    for entry in spec["claims"]:
        require(isinstance(entry, dict) and set(entry) == {"id", "batch", "targets"}
                and text(entry["id"]) and text(entry["batch"]), "Each claim needs id, batch and targets")
        key, batch, targets = entry["id"], entry["batch"], entry["targets"]
        require(key not in ids, "Duplicate claim ID")
        ids.add(key)
        require(isinstance(targets, list) and targets, f"Missing targets for {key}")
        row = table.get((key, batch))
        claim = dict(id=key, batch=batch, targets=[])
        if row:
            a, b, n = row
            claim.update(source_row=n, counts=[a, b])
        else:
            issues.append(dict(id=key, batch=batch, check="evidence_unresolved"))
        evidence = [key, batch, spec["source"], row[:2] if row else None]
        for pair in targets:
            require(isinstance(pair, list) and len(pair) == 2 and all(text(s) for s in pair)
                    and pair[0] in documents, f"Invalid file or anchor for {key}")
            name, anchor = pair
            lines = documents[name][1]
            places = [(i, s[len(anchor):]) for i, s in enumerate(lines, 1) if s.startswith(anchor)]
            target = dict(file=name, anchor=anchor, allowed=(name, anchor) in writable)
            if len(places) != 1:
                status = "anchor_unresolved"
            else:
                i, body = places[0]
                target["line"] = i
                require((name, i) not in covered, "One claim per target line")
                require(not any(file == name and lines[i - 1].startswith(prefix) and prefix != anchor
                                for file, prefix in writable), "Use the same prefix for target and allow")
                covered.add((name, i))
                status = inspect_value(body, a, b, anchor=anchor) if row else "evidence_unresolved"
            target["status"] = status
            if status != "matched":
                issues.append(dict(id=key, file=name, anchor=anchor, check=status))
            claim["targets"].append(target)
            evidence.append([name, anchor, places])
        claim["signature"] = signature(evidence)
        if key in prior and prior[key]["batch"] != batch:
            issues.append(dict(id=key, check="batch_changed", previous=prior[key]["batch"], batch=batch))
        if key in prior:
            current = set(map(tuple, targets))
            for old in prior[key]["targets"]:
                if (old["file"], old["anchor"]) not in current:
                    issues.append(dict(id=key, file=old["file"], anchor=old["anchor"], check="target_removed"))
        findings.append(claim)
    if previous is not None:
        for missing in sorted(set(prior) - ids):
            issues.append(dict(id=missing, check="untracked"))
    for name, (path, raw) in snapshot.items():
        require((root / name).resolve(strict=True) == path and path.read_bytes() == raw,
                f"Changed during check: {name}")
    return dict(schema=1, status="review" if issues else "no_flag",
                inputs={n:digest(raw) for n, (_, raw) in snapshot.items()},
                changed_ids=sorted({c["id"] for c in findings
                                    if prior.get(c["id"], {}).get("signature") != c["signature"]} | (set(prior) - ids)),
                claims=findings, issues=issues)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--previous", type=Path)
    opts = parser.parse_args()
    try:
        output = recheck(opts.manifest, opts.previous)
        print(json.dumps(output, ensure_ascii=True, indent=2))
    except (ValueError, OSError, csv.Error) as error:
        sys.exit(str(error))
