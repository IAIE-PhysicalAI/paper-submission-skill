"""Read one UTF-8 JSON object on stdin. Inspect a proposed local edit, never write it."""
import json
import re
import sys
import unicodedata
from collections import Counter
from fractions import Fraction

if __package__:
    from .claim_checks import bindings, inspect_pairs, numeric_checks
else:
    from claim_checks import bindings, inspect_pairs, numeric_checks

AUTHOR = r"我们|咱们|\b(?:we|our|ours)\b"
LIMIT = (r"未(?:做|进行|实施|施加|测量|测|改变|观察|能|验证)|没有|并非|仅限|不支持|"
         r"\b(?:without|no|not|never|only|didn't|cannot)\b")
SCOPE = r"所有|全部|任意|每(?:一)?(?:个|组|类|种|项)|均(?:可|有|能|与|为|比较)|普遍|任何|全国|各个|一切|无论|\b(?:all|every|always|universal\w*)\b"
CAUSAL = (r"驱动|导致|造成|引起|致使|决定了|促成|引发|决定着|直接控制|能让|促使|证明.{0,12}使|使得|使.{1,20}(?:提高|提升|降低|减少|增加)|独自贡献|证明.{0,18}(?:提高|提升|降低|减少|增加)|归因于|证明.{0,9}因果|"
          r"\b(?:causes?|caused|causal effect|induces?|induced|triggers?|triggered|causing|drives?|driven|drove|driving|determines?|leads? to|led to|results? in|responsible for)\b")
ASSOCIATION = (r"自愿|横断面|同步|共变|正相关|负相关|相关性|一起变化|随.{0,8}变化|相关(?!工作|方法|研究)|伴随|观察性|相关联|"
               r"\b(?:correlat\w*|associat\w*|observational|co.var\w*)\b")
NO_INTERVENTION = (r"(?:没有|未|无|没做|不曾).{0,12}(?:干预|操纵|主动改变)|"
                   r"\b(?:without|no|not|never).{0,28}\b(?:interven\w*|manipulat\w*)")
DENIAL = (r"(?:不能|无法|尚不足|并非|未能|未证明|不能说明|不可据此|不能据此|不意味着|不一定|不代表|不足以|不支持|是否|"
          r"\b(?:not|no|cannot|without|whether|insufficient)\b)[^，,；;。.!?]{0,30}$")
RESTRICT = r"实验室|室内|仿真|模拟器|所测|一条|某市|只测|仅|只(?:与|有|比较|对|用|包含|在|测试|提供|针对)|部分|其余|另外|\b(?:only|subset|remaining|except|simulated|simulation)\b"
ATTRIBUTION = (r"\b[A-Z][a-zA-Z-]+(?: et al\.?|\s*等)|[一-龥]{1,4}等(?:人)?(?=在|报告|提出|发现|指出|训练|验证|测试|测量)|"
               r"\\cite[a-zA-Z]*\{[^}]+\}|\[\d+(?:[-, ]+\d+)*\]")
STAGE = r"计划|预期|拟议|将于|将(?:在|要|对|测|评)|拟(?:在|对|用)|尚待|\b(?:plan|intend|will|propose|expect)\b"
SENTENCE = re.compile(r".+?(?:[。！？!?；;]|\.(?=\s|$)|$)", re.S)


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def positive(pattern, text):
    return any(not has(DENIAL, text[:m.start()]) for m in re.finditer(pattern, text, re.I))


def voice_change(src, dst):
    """Keep attribution risks separate from a change to an impersonal voice."""
    if not has(AUTHOR, src):
        return "review"  # a newly claimed action needs evidence
    # Do not downgrade a change to a different explicit actor or citation.
    other = (r"他们|她们|他人|别人|前人|前作|研究者|团队|作者|对方|等人|他组|另一个|"
             r"\b(?:they|their|theirs|others|another|authors?|team|researchers?)\b")
    if has(other, dst) or re.search(ATTRIBUTION, dst + "\n" + src):
        return "review"
    # A passive clause with an explicit agent, or a named actor, is not just punctuation.
    if re.search(r"\bby\s+[A-Z]|\b[A-Z][a-zA-Z-]+\s+(?!(?:is|was|were|are|been|has)\b)\w+(?:ed|s)\b|"
                 r"(?:由|据)[\u4e00-\u9fffA-Za-z]{1,6}(?:等|执行|进行|完成|测量|报告)|(?:^|[，。；])\s*(?:由|据|[\u4e00-\u9fff]{2,4}(?:报告|发现|测量|指出|认为|采集|提出))", dst):
        return "review"
    passive = r"\b(?:was|were|is|are|been)\s+(?:\w+ly\s+)?(?:\w+ed|shown|found|seen|taken|done|made|held|run)\b"
    # Only demote clear impersonal reports and subjectless actions.
    impersonal = (r"^(?:在|经|将|对|观察到|发现|测得|测量|采用|使用|进行了|收集|记录|测试|报告|分析|统计|得到|结果显示)|"
                  r"^(?:这|上述|所测)?[一二三四五六七八九十\d]+(?:个|种|项|次|组|类|条|处|例|台)")
    return "style" if has(passive, dst) or re.search(impersonal, dst.strip()) else "review"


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
    if not isinstance(data, dict) or set(data) - {"original", "candidate", "counts", "protected", "bindings"}:
        raise ValueError("Use original, candidate and optionally protected, counts or bindings")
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

    keep = [unicodedata.normalize("NFKC", x) for x in keep]
    for x in keep:
        if x not in src:
            raise ValueError("A protected phrase is absent from original")
        if dst.count(x) != src.count(x):
            warn("protected", phrase=x)
    style_notes = []
    if has(AUTHOR, src) != has(AUTHOR, dst):
        if voice_change(src, dst) == "style":
            style_notes.append({"check": "author"})
        else:
            warn("author")
    if Counter(re.findall(ATTRIBUTION, src)) != Counter(re.findall(ATTRIBUTION, dst)):
        warn("attribution")
    for name, pattern in [("limitation", LIMIT), ("planned", STAGE), ("intervention", NO_INTERVENTION)]:
        if has(pattern, src) and not has(pattern, dst):
            warn(name)
    # Highlight risky claims even if a generator repeated the source unchanged.
    for i, sentence in enumerate(SENTENCE.findall(dst), 1):
        if positive(CAUSAL, sentence) and (has(NO_INTERVENTION, src) or has(ASSOCIATION, src)
                                            or has(r"同时加入|同时改变|联合使用", src) or not positive(CAUSAL, src)):
            warn("causal", sentence=i)
        if positive(SCOPE, sentence) and (has(RESTRICT, src) or not positive(SCOPE, src)):
            warn("scope", sentence=i)
    inspect_pairs(src, dst, warn)
    numeric_checks(src, dst, warn)
    bindings(data.get("bindings", []), dst, warn)
    result = {"status": "review" if issues else "no_flag", "issues": issues}
    if style_notes:
        result["style_notes"] = style_notes
    elif issues and all(i["check"] == "author" for i in issues):
        result["note"] = "Verify who performed the action and whether the first-person claim is supported."
    # Never silently replace the candidate. Offer a contiguous source excerpt
    # only when a final, unsupported inference can be reviewed separately.
    sentences = list(SENTENCE.finditer(data["original"]))
    if len(sentences) > 1 and any(i["check"] in {"scope", "causal"} for i in issues):
        last = sentences[-1].group().strip()
        observations = data["original"][:sentences[-1].start()].strip()
        causal = (positive(CAUSAL, last) and has(NO_INTERVENTION, observations))
        scope = (positive(SCOPE, last) and has(RESTRICT, observations))
        if (causal or scope) and not re.search(ATTRIBUTION, last) and all(
                unicodedata.normalize("NFKC", observations).count(x) == src.count(x) for x in keep):
            result["review_excerpt"] = observations
            result["verify_omission"] = last
    if "counts" in data:
        result["rates"] = rates(data["counts"])
    return result


if __name__ == "__main__":
    try:
        report = review(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps(report, ensure_ascii=True))
