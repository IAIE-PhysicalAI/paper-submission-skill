"""Read a request (not a manuscript) on stdin. Return a local reading plan."""
import json
import re
import sys
import unicodedata

# Rules describe deliverables. A manuscript noun alone does not authorize editing.
TOPIC = (r"论文|稿件|正文|文稿|改稿|修改稿|初稿|全文|段落|提案|申请书|摘要|引言|绪论|相关工作|"
         r"方法(?:段|部分|章节|节)|实验(?:段|结果|部分|章节)|结果段|结果节|结果部分|段结果|结果分析|实证分析|分析段|段话|段文字|研究计划|研究方案|讨论|结论|提纲|大纲|"
         r"abstract|introduction|manuscript|paper\b|proposal|discussion|conclusion|"
         r"results?\b|methods?\b|paragraph|section|outline")
ACTION = (r"写|拟|起草|审[查阅核稿]?|评[审阅]|润色|修改|修订|改|整理|生成|优化|精简|"
          r"压缩|扩[充写]|翻译|给出.{0,8}替换|评一下|纠正|检查|重组|梳理|重构|打磨|"
          r"\b(?:draft|write|revise|edit|rewrite|review|polish|improve|translate|"
          r"reword|tighten|shorten|proofread|check|summari[sz]e|outline)\b")
SPECIAL = {
    "submission-checklist.md": r"时区|截止|倒排|征稿|选会|投稿要求|页数限制|匿名|校样|版权转让|投稿系统|deadline|time ?zone|\butc\b|page limit|submission plan",
    "manuscript-review.md": r"孤[行词]|末行|单词独占|留白|排版|断行|换行|分页|栏宽|字号|\b(?:orphan|widow|layout|line break)s?\b",
    "figures/README.md": r"画图|绘图|制图|作图|审图|方法图|动机图|架构图|流程图|配色|框图|画.{0,6}图|diagram|figure design|(?:draw|design|sketch|plot).{0,24}figure",
    "evidence-audit.md": r"参考文献|文献表|引用|引文|核[查对实]统计|创新性|基线|分母|校验数据|\bdoi\b|bibtex|bibliograph|citation|references?\b|baseline",
    "mechanistic-evidence.md": r"因果|探针|干预|共变|causal|causation|intervention|probe\b",
    "quick-check.md": r"核[查对实].{0,9}(?:断言|主张|数值|数字|说法|句)|验算|[复核]算|fact.check|verify.{0,16}claim",
    "style.md": r"文风|样稿|作者风格|写作风格|写作习惯|author.s (?:voice|style)",
    "handoff.md": r"接续|交接|上次|上轮|handoff|previous session",
    "openreview.md": r"openreview|公开评审|独立初审",
    "revision.md": r"返修|回复评审|回复审稿|提纲|大纲|rebuttal|outline",
}
DIRECT = r"图注|图题|图例|函数|代码|算出|计算|换算|多少|caption|legend|function|calculate|convert|\b(?:python|pandas|code)\b"
NEGATIVE = r"(?:不要|无需|不用|(?<![分区差])别|不必|禁止|暂不|不改|不写|不润色|do not\b|don't\b|without\b|skip\b|no need to\b)"
SPLIT = r"[，,。？！!?；;\n]|\.(?=\s|$)|(?=同时|但|并且|并(?=[核检修改写润审画查整])|然后|再(?=[核检修改写润审画查整])|只(?:要|需|用|改|查|修|做)|\b(?:and then|and (?=write|review|polish|edit|check|revise|draw|plot|rewrite)|then|but|only)\b)"


def plan(request):
    """Keep conflicting/unspecified tasks open for judgement. Never grant write access."""
    text = unicodedata.normalize("NFKC", request).lower().strip()
    if not text:
        raise ValueError("Supply a request on stdin.")
    files = set()
    writing = direct = False
    context = re.sub(r"[。.!?；;\n]", ",", text)
    for part in re.split(SPLIT, text):
        # Ignore explicitly excluded work, e.g. "do not rewrite the abstract".
        part = re.split(NEGATIVE, part, maxsplit=1)[0].strip()
        if not part:
            continue
        hits = {name for name, regex in SPECIAL.items() if re.search(regex, part)}
        files.update(hits)
        task = bool(re.search(DIRECT, part))
        direct |= task
        prose = bool(re.search(TOPIC, part) and re.search(ACTION, part))
        prose |= bool(re.search(r"(?:^|请|帮我|一下)审稿(?:$|一下)|全文审[读稿]|写作提纲|起草提案|peer.review (?:this|the) manuscript", part))
        # A named location ("abstract") may merely locate a line break or citation.
        narrow = hits - {"handoff.md", "style.md", "openreview.md", "revision.md"}
        concrete = re.search(r"(?:改写|撰写|起草|改好|润色|重写|修订|rewrite|draft|revise|polish).{0,16}(?:" + TOPIC + r")(?!中?的?(?:图注|参考文献|排版|孤词|留白|格式|末行|图例|图题))", part)
        if prose and not task and (not narrow or concrete):
            writing = True
    # A separate clause can identify the target of an otherwise vague edit.
    if not writing and not files and not direct and not re.search(NEGATIVE, context):
        writing = bool(re.search(TOPIC, context) and re.search(r"润色|改得|改成|重写|替换原文|写成|改为", context))
    if writing:
        files.add("paper-writing.md")
    mode = "writing" if writing else "specialist" if files or direct else "undetermined"
    return {"mode": mode, "read": ["references/" + name for name in sorted(files)]}


if __name__ == "__main__":
    try:
        print(json.dumps(plan(sys.stdin.buffer.read().decode("utf-8-sig"))))
    except ValueError as error:
        sys.exit(str(error))
