"""Local cross-checks for short, comparable passages. Findings require review."""
import re
from collections import Counter
from fractions import Fraction
from unicodedata import normalize

NUMBER = r"[-+−]?(?:\d+(?:\.\d+)?|\.\d+)"
VALUE = re.compile(
    r"(?<![A-Za-z0-9.])" + NUMBER +
    r"(?:[eE][-+]?\d+)?(?:\s*/\s*\d+)?"
    r"(?:\s*(?:%|个?百分点|毫秒|分钟|千克|毫米|厘米|小时|公里|千米|米|秒|克|天|倍|人次|人|单|次|件|份|台|条|组|帧|样本|"
    r"percentage points?|milliseconds?|seconds?|minutes?|ms|µs|μs|ns|mm|cm|kg|kHz|Hz|MHz|GHz|GB|MB|KB|kB|km|fps|kW|mW|W|N|kN|Pa|kPa|MPa|J|mJ|V|mV|K|°C|°F|rad|m/s|m|s)(?![A-Za-z]))?"
)
HEDGE = (r"可能|或许|尚不|有望|初步|似乎|推测|未必|提示|倾向于|"
         r"\b(?:may|might|could|possibly|potentially|preliminary|suggests?|appears?|seems?|likely)\b")
UP = r"上升|增加|增长|增幅|升高|升至|增至|延长|长于|提高|提升|高于|优于|超过|大于|\b(?:rose|risen|increase[ds]?|higher|greater|grew|outperform(?:ed|s)?)\b"
DOWN = r"下降|降低|减少|降幅|降至|缩短|短于|低于|小于|不及|\b(?:fell|fallen|decrease[ds]?|decline[ds]?|dropped|lower|less|reduced|shorter)\b"
OWNER = re.compile(r"我们|本研究|本文|[一-龥]{1,4}(?:器|模块|网络|模型|数据集|集)(?=仅?用于|负责|生成|输出|训练|识别|检测|计算|过滤|剔除|执行)|\b(?:[Ww]e|[Oo]ur|[Tt]hey|[Tt]heir|[Ee]ncoder|[Dd]ecoder|[Cc]ontroller|[Pp]lanner|[Tt]est set|[Vv]alidation set)\b|\b[A-Z][A-Za-z-]+(?: et al\.?|\s*等)|[\u4e00-\u9fff]{1,3}等人")
VERBS = re.compile(r"生成|过滤|剔除|计算|执行|识别|检测|输出|训练|测量|标注|评估|采集|收集|报道|报告|开发|验证|复现|提出|设计|测试|"
                   r"\b(?:generat|filter|predict|classif|train|measur|annotat|evaluat|collect|report|develop|validat|replicat|propos|design|test)\w*\b", re.I)
# A split on commas also separates independent "label: value" pairs.
BREAK = r"[,，;；。!?！？\n]|\.(?=\s|$)(?<!al\.)|\s+(?:whereas|while|and|but)\s+|而|以及"
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*|[甲乙丙丁][组类]?|[\u4e00-\u9fff]{2,}")
IGNORE = set("the a an in was is were of for by at on and to with from we are or scored achieved reached obtained had respectively".split())


def compact(s):
    return re.sub(r"\s+", "", s).replace("−", "-").replace("个百分点", "百分点")


def values(text):
    return Counter(compact(x) for x in VALUE.findall(text))


def pairs(text):
    """Conservative alignment for clauses with one quantity, or explicit '分别' pairs."""
    found = {}

    def add(word, value):
        if word.isascii():
            # Ignore shared predicates and common nouns attached to just one clause.
            if word not in {"A", "I"} and (word.lower() in IGNORE or (word.islower() and len(word) > 1)):
                return
        else:
            word = re.sub(r"(?:的|准确率|成功率|耗时|得分|为|达|是|分别|测得|有|长|占|共计|提供|约为).*$", "", word)
        if word:
            found.setdefault(word, set()).add(value)

    for clause in re.split(BREAK, text):
        numbers = values(clause)
        if numbers.total() != 1:
            continue
        for word in TOKEN.findall(VALUE.sub(" ", clause)):
            add(word, next(iter(numbers)))
    for clause in re.split(r"[。;!?，,\n]", text):
        if "分别" not in clause:
            continue
        names, quantities = clause.split("分别", 1)
        labels = re.split(r"与|和|及|、", names)
        nums = VALUE.findall(quantities)
        if len(labels) == len(nums) > 1 and not VALUE.search(names):
            for label, value in zip(labels, nums):
                add(label.strip(), compact(value))
    # The conjunction in "A and B scored 5 and 8, respectively" joins
    # subjects as well as quantities. Do not take the first quantity for B.
    for sentence in re.split(r"[。;!?\n]|\.(?=\s|$)", text):
        if not re.search(r"\brespectively\b", sentence, re.I):
            continue
        names = re.findall(r"\b[A-Z][A-Za-z0-9_-]*\b", sentence)
        nums = VALUE.findall(sentence)
        if len(nums) == len(names) == 2 and len(set(names)) == 2:
            for name, number in zip(names, nums):
                found[name] = {compact(number)}
    return {k: next(iter(v)) for k, v in found.items() if len(v) == 1}


def comparison(text):
    """Orient explicit pairwise comparisons, including reversed but equivalent wording."""
    label = r"(?:[A-Za-z][A-Za-z0-9_-]*|[\u4e00-\u9fff]{1,5}组|[甲乙丙丁])"
    rel = r"高于|大于|多于|长于|超过|低于|小于|少于|短于|higher than|greater than|more than|lower than|less than|shorter than"
    pattern = rf"({label})(?:的|报告的)?[^,。;.\n]{{0,16}}?({rel})\s*({label})"
    text = re.sub(r"\b(?:Model|Method|System|Group|Team|Robot)\s+(?=[A-Z]\b)|(?:方法|模型|组别|模块|策略|方案)\s*(?=[甲乙丙丁A-Z])", "", text)
    text = re.sub(r"\b(higher|greater|more|lower|less|shorter) (?:[a-z-]+ ){1,3}than\b", r"\1 than", text)
    m = re.search(pattern, text)
    if not m:
        return None
    a, rel, b = m.groups()
    if rel in ("低于", "小于", "少于", "短于", "lower than", "less than", "shorter than"):
        a, b = b, a
    return a, b


def compare_direction(src, dst, warn):
    a, b = comparison(src), comparison(dst)
    if a and b and set(a) == set(b):
        if a != b:
            warn("direction")
        return

    def trend(text):
        return bool(re.search(UP, text, re.I)), bool(re.search(DOWN, text, re.I))

    old, new = trend(src), trend(dst)
    if old != new and sum(old) == sum(new) == 1:
        warn("direction")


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
        if label in parsed or not VALUE.fullmatch(number) or re.search(r"/\s*0+(?:\D|$)", number):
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
        if len(labels) != 1:
            for label in set(labels):
                observed[label].append(None)
            continue
        label = labels[0]
        vals = values(clause.replace(label, " "))
        observed[label].append(next(iter(vals)) if vals.total() == 1 else None)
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
        purpose = re.search(r"(?:用于|负责|used for|used to)\s*(.+)$", clause, re.I)
        verbs = [purpose[1].strip()] if purpose else VERBS.findall(clause)
        if len(names) == len(verbs) == 1:
            result.setdefault(names[0].lower(), set()).add(verbs[0].lower())
    return result


SIM = r"仿真|模拟器|模拟环境|\b(?:simulat\w*|virtual environment)\b"
REAL = r"实机|真实(?:环境|场景|机器人|设备|硬件)|\b(?:physical (?:robot|hardware|device|system)|real[- ]world|real robots?|on hardware)\b"
VALIDATION = r"验证集|验证误差|验证准确率|\b(?:validation|dev set|development set)\b"
TEST = r"测试集|测试误差|测试准确率|\btest (?:set|data|accuracy|score|error|loss|split)\b"
SELECTION = (r"选[出取择]|挑选|早停|调参|停止训练|筛选|"
             r"\b(?:select\w*|choos\w*|chose|tuning|tune[ds]?|early stopping|pick\w*)\b")


def local_negation(text):
    """Bind common measurement denials to the object, even after reordering."""
    out = {}
    for clause in re.split(BREAK, text):
        negated = bool(re.search(r"并未|没有|未[能做测见发评记观检]|不曾|无显著|\b(?:not|never|no|without|didn't)\b", clause, re.I))
        for match in re.finditer(
                r"(?:测量?|测得|评估|检测|记录|观察到|发现|报告|计算)(?:到|得|了|过)?(?:其|该)?"
                r"(?P<zh>[\u4e00-\u9fffA-Za-z]{2,10})$|"
                r"\b(?:power consumption|latency|power|speed|accuracy|drift|difference|change|energy|memory|temperature|throughput|error)\b",
                clause.strip(), re.I):
            key = (match["zh"] or match[0]).lower()
            out.setdefault(key,set()).add(negated)
    return {k:next(iter(v)) for k,v in out.items() if len(v)==1}


def protocol_checks(src, dst, warn):
    """Ask for a source check when an evaluation protocol changes."""
    def matches(pattern, text):
        return bool(re.search(pattern, text, re.I))

    def purpose(text, split):
        return any(matches(split, clause) and matches(SELECTION, clause)
                   for clause in re.split(BREAK, text))

    old, new = local_negation(src), local_negation(dst)
    flipped = sorted(k for k in old.keys() & new.keys() if old[k] != new[k])
    if flipped:
        warn("negation_target", labels=flipped)
    splits = {"training": r"训练集|\btrain(?:ing)? (?:set|split|data)\b",
              "validation": VALIDATION, "test": TEST}
    before, after = [{k for k, pattern in splits.items() if matches(pattern, text)} for text in (src, dst)]
    if len(before) == len(after) == 1 and before != after:
        warn("data_split", previous=sorted(before), observed=sorted(after))
    restriction = r"(?:仅(?:限于|仅)?|只)(?:在|针对|对|使用|记录|观察|有|测试|测量|发现|报告|能|做|用|评估)|\bonly\b"
    if matches(restriction, src) and not matches(restriction + r"|仅|限于|只(?:测|有|在|能)|\brestricted to\b", dst):
        warn("restriction")
    if matches(SIM, src) and not matches(REAL, src) and matches(REAL, dst):
        warn("setting", previous="simulation", observed="physical")
    if matches(REAL, src) and not matches(SIM, src) and matches(SIM, dst):
        warn("setting", previous="physical", observed="simulation")
    if purpose(src, VALIDATION) and purpose(dst, TEST) and not purpose(src, TEST):
        warn("selection_split")
    if matches(r"\bwe\b|我们|本研究|本文", dst):
        # Preserve the actors behind a prior contribution even if "we" appears elsewhere.
        lead = r"\b([A-Z][a-zA-Z-]+(?: and [A-Z][a-zA-Z-]+)?) (?:introduced|proposed|reported|developed|designed|discovered|showed)\b"
        for name in re.findall(lead, src):
            if name not in {"We", "They", "It", "He", "She", "This", "That"} and name not in dst:
                warn("source", label=name)
    positive = r"翻倍|增加|升高|\b(?:doubl\w*|tripl\w*|increas\w*|rose|grew)\b"
    denial = r"没有增加|未(?:增加|升高)|(?:without|not|no)\s+(?:an?\s+)?(?:increas\w*|rise|rais\w*|growth)\b"
    if matches(positive, src) and not matches(denial, src) and matches(denial, dst):
        warn("change_denied")


def inspect_pairs(src, dst, warn):
    if src == dst:
        return
    if len(values(src)) >= 2 and len(values(dst)) >= 2:
        a, b = pairs(src), pairs(dst)
        for key in sorted(a.keys() & b.keys()):
            if a[key] != b[key] and b[key] in a.values():
                warn("association", label=key, previous=a[key], observed=b[key])
    old, new = owners(src), owners(dst)
    if len(old) >= 2 and old.keys() == new.keys() and old != new:
        # Only call out swaps of the same actions. A synonym alone is not a swap.
        if Counter(v for vs in old.values() for v in vs) == Counter(v for vs in new.values() for v in vs):
            warn("actor", labels=sorted(k for k in old if old[k] != new[k]))
    for tag, regex in [("certainty", HEDGE), ("negation", r"未见|未发现|未能|无显著|没有|并非|不显著|\b(?:not|no|never|without)\b")]:
        if re.search(regex, src, re.I) and not re.search(regex, dst, re.I):
            warn(tag)
    compare_direction(src, dst, warn)
    protocol_checks(src, dst, warn)
    lower = r"至少|不低于|不少于|下限|\bat least\b|\bno (?:less|fewer) than\b|≥|>="
    upper = r"至多|最多|不超过|上限|\bat most\b|\bno more than\b|≤|<="
    def bound(text):
        return bool(re.search(lower, text, re.I)), bool(re.search(upper, text, re.I))
    if bound(src) != bound(dst) and any(bound(src)):
        warn("bound")
    if re.search(r"(?:其中|中的|中有)\s*[一二两三四五六七八九十\d]+(?:种|个|组|次|项|类)", src):
        if re.search(r"均|全都|无一例外", dst) and not re.search(r"均|全都|无一例外", src):
            warn("coverage")
    # A named source may disappear even when the manuscript already contains “we”.
    if re.search(r"本文|本研究|我们|\bwe\b", dst, re.I):
        for name in re.findall(r"(?:^|[。;，,])([一-龥]{2,3}?)(?=在其|将.{0,12}推定|认为|指出|提出)", src):
            if name not in {"本文", "本研究", "我们", "这项", "研究者"} and name not in dst:
                warn("source", label=name)
    if re.search(r"显著|statistically significant", dst, re.I) and not re.search(r"显著|significan", src, re.I):
        warn("significance")


# The order of two adjacent numbers in an arbitrary sentence is not a baseline.
BRIDGE = re.compile(r"\s*(?:to|→|->|(?:提高|升|降|增加|减少|提升|降低|上升|下降|缩短|延长|增|减)?(?:至|到))\s*", re.I)
RELATIVE = re.compile(
    r"(?:相对(?:于基线|原水平)?(?:增幅|降幅|提高|提升|上升|下降|增加|减少|变化|降低|增长)?|增幅|降幅|"
    r"relative\s+(?:change|improvement|increase|decrease|gain|reduction))"
    r"(?:了|为|约| of| by|\s|:|=)*(\d+(?:\.\d+)?)\s*%|"
    r"(\d+(?:\.\d+)?)\s*%\s+(?:relative\b|compared to the initial)", re.I)
POINTS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:个?百分点|percentage points?\b)", re.I)


def endpoints(text):
    matches = list(VALUE.finditer(text))
    ranges = []
    for first, second in zip(matches, matches[1:]):
        if not BRIDGE.fullmatch(text[first.end():second.start()]):
            continue
        a, b = (compact(m[0]) for m in (first, second))
        left, right = re.match(NUMBER, a), re.match(NUMBER, b)
        if not left or not right:
            continue
        unit = b[right.end():]
        if unit.startswith(("/", "e", "E")) or a[left.end():] not in ("", unit):
            continue
        ranges.append((Fraction(left[0]), Fraction(right[0]), unit))
    return ranges[0] if len(ranges) == 1 else None


def shared_quantity(src, dst, number):
    """Only accept a shared number when every named member had that same value."""
    # Include weekdays, named groups and unambiguous short experiment identifiers.
    label = r"(?:周[一二三四五六日天]|星期[一二三四五六日天]|[甲乙丙丁][组队类线]?|[A-Z]\d*)"
    group = re.search(rf"({label})(?:与|和|、)({label})(?:均|各)(?:有|为|是|达到|录得|到访|完成|得到|取得)?\s*", dst)
    if not group or group[1] == group[2]:
        return False
    value = VALUE.match(dst, group.end())
    if not value or compact(value[0]) != number:
        return False
    clauses = re.split(BREAK, src)
    return all(sum(name in clause and values(clause) == Counter([number]) for clause in clauses) == 1
               for name in group.groups())


def numeric_checks(src, dst, warn):
    before, after = values(src), values(dst)
    removed, added = before - after, after - before
    source, target = endpoints(src), endpoints(dst)
    if source and target and source[:2] == (target[1], target[0]) and source[0] != source[1]:
        warn("reversed_endpoints", start=str(source[0]), end=str(source[1]))
    diff = list(POINTS.finditer(dst))
    claims = list(RELATIVE.finditer(dst))
    if source and source[2] == "%":
        gap = abs(source[1] - source[0])
    else:
        # No baseline: an unsigned gap can still be checked, never a relative change.
        pct = re.findall(r"(?<![-−+\d.])(\d+(?:\.\d+)?)\s*%", src)
        gap = abs(Fraction(pct[1]) - Fraction(pct[0])) if len(pct) == 2 else None
    if gap is not None and len(diff) == 1:
        if Fraction(diff[0][1]) != gap:
            warn("percentage_points", absolute_gap=str(gap))
        elif source and source == target:
            added.subtract([compact(diff[0][0])])
    if source:
        start, end, _ = source
        if len(claims) == 1:
            claim = claims[0]
            magnitude = claim[1] or claim[2]
            if not start:
                warn("relative_undefined", baseline="0" + source[2])
            elif start > 0:
                precision = len(magnitude.partition(".")[2])
                expected = abs(end - start) * 100 / start
                if abs(Fraction(magnitude) - expected) * 2 * 10**precision > 1:
                    warn("relative_change", expected_percent=str(expected), observed=magnitude)
                elif target == source:
                    added.subtract([magnitude + "%"])
        if start != end and (diff or claims):
            if re.search(DOWN if end > start else UP, dst, re.I):
                warn("change_direction", start=str(start), end=str(end))
    if removed.total() == 1 and not +added:
        number = next(iter(removed))
        if before[number] == 2 and shared_quantity(src, dst, number):
            removed.clear()
    if removed or +added:
        warn("values", removed=sorted(removed.elements()), added=sorted(added.elements()))
