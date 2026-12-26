"""Read one UTF-8 JSON object on stdin. Inspect a proposed local edit, never write it."""
import json
import re
import sys
import unicodedata
from collections import Counter
from fractions import Fraction

AUTHOR = r"我们|咱们|\b(?:we|our|ours)\b"
LIMIT = (r"未(?:做|进行|实施|施加|测量|测|改变|观察|能|验证)|没有|并非|仅限|不支持|"
         r"\b(?:without|no|not|never|only|didn't|cannot)\b")
SCOPE = r"所有|全部|每(?:一)?(?:个|组|类|种|项)|均(?:可|有|能|与|为|比较)|普遍|任何|全国|各个|一切|无论|\b(?:all|every|always|universal\w*)\b"
CAUSAL = (r"驱动|导致|造成|决定了|促成|引发|使得|使.{1,20}(?:提高|提升|降低|减少|增加)|独自贡献|证明.{0,18}(?:提高|提升|降低|减少|增加)|归因于|证明.{0,9}因果|"
          r"\b(?:causes?|caused|causing|drives?|driven|drove|driving|determines?|leads? to|led to|results? in|responsible for)\b")
ASSOCIATION = (r"自愿|横断面|同步|共变|正相关|负相关|相关性|一起变化|相关(?!工作|方法|研究)|伴随|观察性|相关联|"
               r"\b(?:correlat\w*|associat\w*|observational|co.var\w*)\b")
NO_INTERVENTION = (r"(?:没有|未|无|没做|不曾).{0,12}(?:干预|操纵|主动改变)|"
                   r"\b(?:without|no|not|never).{0,28}\b(?:interven\w*|manipulat\w*)")
DENIAL = (r"(?:不能|无法|尚不足|并非|未能|未证明|不能说明|不一定|不代表|不足以|不支持|是否|"
          r"\b(?:not|no|cannot|without|whether|insufficient)\b)[^，,；;。.!?]{0,30}$")
RESTRICT = r"实验室|室内|仿真|模拟器|一条|某市|只测|仅|只(?:与|有|比较|对|用|包含|在|测试|提供|针对)|部分|其余|另外|\b(?:only|subset|remaining|except)\b"
ATTRIBUTION = (r"\b[A-Z][a-zA-Z-]+(?: et al\.?|\s*等)|[一-龥]{1,4}等(?:人)?(?=在|报告|提出|发现|指出)|"
               r"\\cite[a-zA-Z]*\{[^}]+\}|\[\d+(?:[-, ]+\d+)*\]")
VALUE = re.compile(r"(?<![A-Za-z\d])[-−+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?:\s*/\s*\d+)?(?:\s*(?:%|百分点|milliseconds?|seconds?|minutes?|ms|mm|cm|kg|kHz|Hz|GB|MB|m|s)(?![A-Za-z]))?")
STAGE = r"计划|预期|将(?:在|要|对|测|评)|拟(?:在|对|用)|尚待|\b(?:plan|intend|will|propose|expect)\b"
SENTENCE = re.compile(r".+?(?:[。！？!?；;]|\.(?=\s|$)|$)", re.S)


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def positive(pattern, text):
    return any(not has(DENIAL, text[:m.start()]) for m in re.finditer(pattern, text, re.I))


def values(text):
    return Counter(re.sub(r"\s+", "", x).replace("−", "-") for x in VALUE.findall(text))


def rates(rows):
    """Compute both estimands. The experiment protocol determines which to report."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("counts must contain [successes, trials] pairs")
    for pair in rows:
        if (not isinstance(pair, list) or len(pair) != 2 or
                any(type(n) is not int for n in pair) or not 0 <= pair[0] <= pair[1] or pair[1] == 0):
            raise ValueError("counts require integer 0 <= successes <= trials, trials > 0")
    success = sum(x for x, _ in rows)
    trials = sum(n for _, n in rows)
    return {"successes": success, "trials": trials, "pooled": str(Fraction(success, trials)),
            "equal_weight": str(sum(Fraction(x, n) for x, n in rows) / len(rows))}


def review(data):
    if not isinstance(data, dict) or set(data) - {"original", "candidate", "counts", "protected"}:
        raise ValueError("Use original, candidate and optionally protected or counts")
    for key in ("original", "candidate"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"{key} must be nonempty text")
    keep = data.get("protected", [])
    if not isinstance(keep, list) or not all(isinstance(x, str) and x.strip() for x in keep):
        raise ValueError("protected must be a list of nonempty strings")
    src, dst = (unicodedata.normalize("NFKC", data[k]) for k in ("original", "candidate"))
    issues = []

    def warn(code, **detail):
        issues.append({"check": code, **detail})

    for x in keep:
        x = unicodedata.normalize("NFKC", x)
        if x not in src:
            raise ValueError("A protected phrase is absent from original")
        if dst.count(x) != src.count(x):
            warn("protected", phrase=x)
    if has(AUTHOR, src) != has(AUTHOR, dst):
        warn("author")
    if Counter(re.findall(ATTRIBUTION, src)) != Counter(re.findall(ATTRIBUTION, dst)):
        warn("attribution")
    for name, pattern in [("limitation", LIMIT), ("planned", STAGE), ("intervention", NO_INTERVENTION)]:
        if has(pattern, src) and not has(pattern, dst):
            warn(name)
    before, after = values(src), values(dst)
    if before != after:
        warn("values", removed=sorted((before - after).elements()), added=sorted((after - before).elements()))

    # Highlight risky claims even if a generator repeated the source unchanged.
    for i, sentence in enumerate(SENTENCE.findall(dst), 1):
        if positive(CAUSAL, sentence) and (has(NO_INTERVENTION, src) or has(ASSOCIATION, src)
                                            or has(r"同时加入|同时改变|联合使用", src) or not positive(CAUSAL, src)):
            warn("causal", sentence=i)
        if positive(SCOPE, sentence) and (has(RESTRICT, src) or not positive(SCOPE, src)):
            warn("scope", sentence=i)
    # Only a simple two-endpoint comparison. Do not infer a baseline from many rows.
    percents = re.findall(r"(?<![-−+\d.])(\d+(?:\.\d+)?)\s*%", src)
    diff = re.findall(r"(\d+(?:\.\d+)?)\s*个?百分点", dst)
    if len(percents) == 2 and len(diff) == 1:
        gap = abs(Fraction(percents[1]) - Fraction(percents[0]))
        if Fraction(diff[0]) != gap:
            warn("percentage_points", absolute_gap=str(gap))
    result = {"status": "review" if issues else "no_flag", "issues": issues}
    # Never silently replace the candidate. Offer a contiguous source excerpt
    # only when a final, unsupported inference can be reviewed separately.
    sentences = list(SENTENCE.finditer(data["original"]))
    if len(sentences) > 1 and any(i["check"] in {"scope", "causal"} for i in issues):
        last = sentences[-1].group().strip()
        observations = data["original"][:sentences[-1].start()].strip()
        causal = (positive(CAUSAL, last) and has(NO_INTERVENTION, observations))
        scope = (positive(SCOPE, last) and has(RESTRICT, observations))
        if (causal or scope) and not has(ATTRIBUTION, last) and all(
                observations.count(x) == data["original"].count(x) for x in keep):
            result["review_excerpt"] = observations
            result["verify_omission"] = last
            result["status"] = "review"
    if "counts" in data:
        result["rates"] = rates(data["counts"])
    return result


if __name__ == "__main__":
    try:
        report = review(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps(report, ensure_ascii=True))
