"""Local cross-checks for short, comparable passages. Findings require review."""
import re
from collections import Counter
from fractions import Fraction
from unicodedata import normalize

NUMBER = r"[-+−]?(?:\d+(?:\.\d+)?|\.\d+)"
VALUE = re.compile(
    r"(?<![A-Za-z0-9.])" + NUMBER +
    r"(?:[eE][-+]?\d+)?(?:\s*/\s*\d+)?"
    r"(?:\s*(?:%|个?百分点|毫秒|分钟|千克|毫米|厘米|小时|秒|克|天|倍|"
    r"percentage points?|milliseconds?|seconds?|minutes?|ms|mm|cm|kg|kHz|Hz|GB|MB|m|s)(?![A-Za-z]))?"
)
HEDGE = (r"可能|或许|尚不|有望|初步|似乎|推测|未必|提示|倾向于|"
         r"\b(?:may|might|could|possibly|potentially|preliminary|suggests?|appears?|seems?|likely)\b")
UP = r"上升|增加|增长|升高|升至|提高|提升|高于|优于|超过|大于|\b(?:rose|risen|increase[ds]?|higher|greater|grew|outperform(?:ed|s)?)\b"
DOWN = r"下降|降低|减少|降至|低于|小于|不及|\b(?:fell|fallen|decrease[ds]?|decline[ds]?|dropped|lower|less|reduced)\b"
OWNER = re.compile(r"我们|本研究|本文|\b(?:[Ww]e|[Oo]ur)\b|\b[A-Z][A-Za-z-]+(?: et al\.?|\s*等)|[\u4e00-\u9fff]{1,3}等人")
VERBS = re.compile(r"训练|测量|标注|评估|采集|收集|报道|报告|开发|验证|复现|提出|设计|测试|"
                   r"\b(?:train|measur|annotat|evaluat|collect|report|develop|validat|replicat|propos|design|test)\w*\b", re.I)
# A split on commas also separates independent "label: value" pairs.
BREAK = r"[,，;；。!?！？\n]|\.(?=\s|$)(?<!al\.)|\s+(?:whereas|while|and|but)\s+|而|以及"
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*|[甲乙丙丁][组类]?|[\u4e00-\u9fff]{2,}")
IGNORE = set("the a an in was is were of for by at on and to with from we are or scored achieved reached obtained had respectively".split())


def compact(s):
    return re.sub(r"\s+", "", s).replace("−", "-").replace("个百分点", "百分点")


def values(text):
    return Counter(compact(x) for x in VALUE.findall(text))


def pairs(text):
    """Collect unambiguous, local, single-value contexts. Skip dense sentences."""
    found = {}
    for clause in re.split(BREAK, text):
        numbers = values(clause)
        if numbers.total() != 1:
            continue
        for word in TOKEN.findall(VALUE.sub(" ", clause)):
            if word.isascii() and (word.lower() in IGNORE and word.islower()):
                continue
            if not word.isascii():
                # Keep a stable group name when the predicate changes.
                word = re.sub(r"(的)?(?:准确率|成功率|耗时|得分|为|达|是|分别|达到了|测得).*$", "", word)
            if word:
                found.setdefault(word, set()).update(numbers)
    return {k: next(iter(v)) for k, v in found.items() if len(v) == 1}


def bindings(rows, dst, warn):
    """Verify user-supplied literal label/value pairs, including against an incorrect draft."""
    if not isinstance(rows, list):
        raise ValueError("bindings must be a list of [label, value] pairs")
    parsed = {}
    for row in rows:
        if (not isinstance(row, list) or len(row) != 2 or
                not all(isinstance(x, str) and x.strip() for x in row)):
            raise ValueError("Each binding needs two nonempty strings")
        label, number = [normalize("NFKC", x.strip()) for x in row]
        if label in parsed or not VALUE.fullmatch(number):
            raise ValueError("Use unique labels and a single numeric value with optional unit")
        parsed[label] = compact(number)
    if not parsed:
        return
    # Fail visibly on ambiguous labels or multiple measurements. Never guess by position.
    pat = re.compile("|".join((r"(?<![A-Za-z0-9_])" if name[0].isascii() and name[0].isalnum() else "")
                             + re.escape(name)
                             + (r"(?![A-Za-z0-9_])" if name[-1].isascii() and name[-1].isalnum() else "")
                             for name in sorted(parsed, key=len, reverse=True)))
    observed = {name: [] for name in parsed}
    for clause in re.split(BREAK, dst):
        labels = pat.findall(clause)
        for label in labels:
            vals = values(clause.replace(label, " "))
            observed[label].append(next(iter(vals)) if len(labels) == vals.total() == 1 else None)
    for label, expected in parsed.items():
        actual = observed[label]
        if len(actual) != 1 or actual[0] is None:
            warn("binding_unresolved", label=label, expected=expected)
        elif actual[0] != expected:
            warn("binding", label=label, expected=expected, observed=actual[0])


def owners(text):
    result = {}
    for clause in re.split(BREAK, text):
        names = OWNER.findall(clause)
        verbs = VERBS.findall(clause)
        if len(names) == len(verbs) == 1:
            result.setdefault(names[0].lower(), set()).add(verbs[0].lower())
    return result


def inspect_pairs(src, dst, warn):
    if src == dst:
        return
    if values(src) == values(dst) and len(values(src)) >= 2:
        a, b = pairs(src), pairs(dst)
        for key in sorted(a.keys() & b.keys()):
            if a[key] != b[key]:
                warn("association", label=key, previous=a[key], observed=b[key])
    old, new = owners(src), owners(dst)
    if len(old) >= 2 and old.keys() == new.keys() and old != new:
        # Only call out swaps of the same actions. A synonym alone is not a swap.
        if Counter(v for vs in old.values() for v in vs) == Counter(v for vs in new.values() for v in vs):
            warn("actor", labels=sorted(k for k in old if old[k] != new[k]))
    for tag, regex in [("certainty", HEDGE), ("negation", r"未见|未发现|未能|无显著|没有|并非|不显著|\b(?:not|no|never|without)\b")]:
        if re.search(regex, src, re.I) and not re.search(regex, dst, re.I):
            warn(tag)
    def trend(text):
        return bool(re.search(UP, text, re.I)), bool(re.search(DOWN, text, re.I))
    if trend(src) != trend(dst) and sum(trend(src)) == sum(trend(dst)) == 1:
        warn("direction")
    if re.search(r"显著|statistically significant", dst, re.I) and not re.search(r"显著|significan", src, re.I):
        warn("significance")


def percent_checks(src, dst, warn):
    # A "from ... to ..." relation supplies order. Without it only absolute gaps are inferred.
    pct = r"(?<![−+\d.-])(\d+(?:\.\d+)?)\s*%"
    endpoints = list(re.finditer(pct, src))
    relative = re.compile(r"(?:相对(?:于基线)?(?:增幅|降幅|提高|提升|上升|下降|增加|减少|变化|降低|增长)?|"
                          r"relative\s+(?:change|improvement|increase|decrease|gain|reduction))"
                          r"(?:了|为|约| of|\s|:|=)*(\d+(?:\.\d+)?)\s*%", re.I)
    claims = list(relative.finditer(dst))
    src_claims = [m.start(1) for m in relative.finditer(src)]
    endpoints = [m for m in endpoints if m.start(1) not in src_claims]
    if len(endpoints) != 2:
        return
    m1, m2 = endpoints
    start, end = Fraction(m1[1]), Fraction(m2[1])
    gap = abs(end - start)
    diff = re.findall(r"(\d+(?:\.\d+)?)\s*(?:个?百分点|percentage points?\b)", dst, re.I)
    if len(diff) == 1 and Fraction(diff[0]) != gap:
        warn("percentage_points", absolute_gap=str(gap))
    bridge = src[m1.end():m2.start()].strip()
    if not re.fullmatch(r"(?:to|→|->|(?:提高|升|降|增加|减少|提升|降低|上升|下降|增)?(?:至|到))", bridge, re.I):
        return
    for claim in claims:
        if not start:
            warn("relative_undefined", baseline="0%")
        else:
            # Compare to displayed precision, using exact arithmetic.
            precision = len(claim[1].partition(".")[2])
            expected = gap * 100 / start
            if abs(Fraction(claim[1]) - expected) * 2 * 10**precision > 1:
                warn("relative_change", expected_percent=str(expected), observed=claim[1])
    if start != end and not re.search(DOWN if end > start else UP, src[:m1.start()], re.I):
        # Inspect the claim next to the endpoints rather than inferring whether higher is better.
        if len(diff) + len(claims) == 1 and re.search(DOWN if end > start else UP, dst, re.I):
            warn("change_direction", start=str(start), end=str(end))
