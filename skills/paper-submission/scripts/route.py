"""Read a request (not a manuscript) on stdin. Return a local reading plan."""
import json
import re
import sys
import unicodedata

# Rules describe deliverables. A manuscript noun alone does not authorize editing.
TOPIC = (r"论文|文章|研究报告|稿件|正文|文稿|改稿|修改稿|初稿|全文|段落|提案|申请书|摘要|引言|绪言|综述|局限(?:性)?|贡献段|贡献点|结语|研究问题|研究背景|研究目标|研究目的|研究假设|文献回顾|小节|段落|绪论|相关工作|"
         r"方法(?:段|部分|章节|节)|实验(?:段|结果|部分|章节)|结果段|结果节|结果部分|段结果|结果分析|实证分析|分析段|段话|段文字|研究计划|研究方案|讨论|结论|提纲|大纲|"
         r"abstract|introduction|limitations?|related work|background|literature review|research (?:questions?|hypotheses)|contributions?|manuscript|paper\b|proposal|discussion|conclusion|"
         r"results?\b|methods?\b|paragraph|section|outline")
ACTION = (r"写|撰|拟|起草|起个|补充|扩展|续写|评价|评估|点评|建议|审视|读一下|读一遍|把关|调整措辞|精炼|压到|缩短|组织|通读|评议|评析|优化|校对|审[查阅核稿]?|评[审阅]|润色|修改|修订|改|整理|生成|优化|精简|"
          r"压缩|扩[充写]|翻译|给出.{0,8}替换|评一下|纠正|检查|重组|梳理|重构|打磨|"
          r"\b(?:draft|write|revise|edit|rewrite|review|polish|improve|translate|"
          r"critique|assess|evaluate|outline|compose|improve|condense|expand|refine|rework|restructure|rephrase|reword|tighten|shorten|proofread|check|summari[sz]e|outline)\b")
SPECIAL = {
    "submission-checklist.md": r"时区|截止|倒排|征稿|选会|投稿要求|页数限制|匿名|双盲|字数限制|注册时间|页数|投稿清单|会务|截稿|提交时间|校样|版权转让|投稿系统|deadline|time ?zone|\butc\b|word limit|page limit|due date|anonym|submission (?:plan|checklist|portal|rules)|call for papers|camera.ready deadline",
    "manuscript-review.md": r"孤[行词]|末行|单词独占|留白|排版|版式|格式|对齐方式|行距|页边距|断行|换行|分页|栏宽|字号|\b(?:orphan|widow|layout|formatting|line break|font size|margin|spacing)s?\b",
    "figures/README.md": r"画图|绘图|制图|作图|审图|方法图|动机图|架构图|流程图|配色|框图|画.{0,6}图|chart|plot\b|diagram|figure design|(?:review|check|critique|create|make).{0,18}(?:diagram|figure\b|plot\b)|(?:draw|design|sketch|plot).{0,24}figure",
    "evidence-audit.md": r"参考文献|文献条目|查文献|文献表|引用|引文|核[查对实]统计|创新性|基线|分母|校验数据|\bdoi\b|bibtex|crossref|bibliograph|citation|references?\b|baseline",
    "mechanistic-evidence.md": r"因果|探针|干预|共变|causal|causation|intervention|probe\b",
    "quick-check.md": r"(?:核[查对实]|复核|查|验证|核验).{0,16}(?:断言|主张|事实|数值|数字|百分|比例|数目|计数|说法|句|数据|差值|准确率|正确率|是否属实)|验算|[复核]算|fact.check|(?:verify|validate|check).{0,25}(?:claim|statistic|percentage|numbers?|figures? in|calculation|assertion|arithmetic)",
    "style.md": r"文风|样稿|作者风格|写作风格|写作习惯|author.s (?:voice|style)",
    "handoff.md": r"接续|交接|延续|续上|上次|上轮|handoff|previous session",
    "openreview.md": r"openreview|公开评审|独立初审|peer review",
    "revision.md": r"返修|回复评审|回复审稿|答复评审|回复意见|审稿回复|提纲|大纲|rebuttal|response to reviewers|outline",
}
DIRECT = r"图注|图题|图例|函数|代码|算出|计算|算一下|重算|换算|多少|求平均|置信区间|增幅|几个百分点|caption|legend|function|calculat|how (?:many|much)|compute|convert|percentage point|\b(?:python|pandas|code)\b"
NEGATIVE = r"(?:不要|无需|不需要|勿|不必|不做|不动|不用动|不用写|不用|(?<![分区差])别|不必|禁止|暂不|不改|不写|不润色|do not\b|don['’]t\b|without\b|skip\b|no need to\b)"
SPLIT = r"[，,。？！!?；;\n]|\.(?=\s|$)|(?=同时|但|另(?:请|外)|以及(?=[改写核画查审])|并且|并(?=[核检修改写润审画查整])|然后|再(?=[核检修改写润审画查整])|只(?:要|需|用|改|查|修|做)|\b(?:and then|and (?=write|review|polish|edit|check|revise|draw|plot|rewrite|draft|verify|assess|summarize|translate|calculate)|then|but|only)\b)"


# Distinguish the target of an edit from its location or source.
FORM = (r"图注|图题|参考文献|文献条目|代码|字号|排版|孤词|孤行|留白|格式|末行|图例|"
        r"caption|bibliograph|citation|references?\b|layout|line break|formatting")
NARRATIVE = (r"逻辑|论证|说服力|表述|措辞|推理|语言|主要问题|证据是否|观点|贡献是否|"
             r"argument|logic|coherence|overclaim|tone|clarity|causal claims?|reasoning")
COMBINED = (r"(?:摘要|引言|正文|结论|方法段|结果段|讨论|段落)\s*(?:和|与|及|以及|、)\s*(?:图注|图例|代码|图表|方法图)|"
            r"(?:图注|图例|图表|代码|方法图)\s*(?:和|与|及|以及|、)\s*(?:摘要|引言|正文|结论|方法段|结果段|讨论)|"
            r"(?:abstract|introduction|conclusion|section|paragraph)\s+and\s+(?:the )?(?:figure |table )?caption|"
            r"caption\s+and\s+(?:the )?(?:abstract|introduction|conclusion|discussion)")


def is_prose(part, direct, narrow, concrete):
    if re.search(COMBINED, part):
        return True
    if re.search(FORM, part):
        return False
    if re.search(NARRATIVE, part) and not direct:
        return True
    if direct:
        return False
    if concrete or not narrow:
        return True
    # A request to review a manuscript remains a review when it names a focus.
    return bool(re.search(r"(?:审阅|评审|审读|通读|review|critique|assess).{0,16}(?:论文|稿件|manuscript|paper\b)", part)
                and not re.search(r"只|仅|only\b", part))


def plan(request):
    """Keep conflicting/unspecified tasks open for judgement. Never grant write access."""
    text = unicodedata.normalize("NFKC", request).lower().strip()
    if not text:
        raise ValueError("Supply a request on stdin.")
    files = set()
    writing = direct = False
    clauses = []
    for part in re.split(SPLIT, text):
        # Ignore explicitly excluded work, e.g. "do not rewrite the abstract".
        part = re.split(NEGATIVE, part, maxsplit=1)[0].strip()
        if not part:
            continue
        clauses.append(part)
        hits = {name for name, regex in SPECIAL.items() if re.search(regex, part)}
        files.update(hits)
        task = bool(re.search(DIRECT, part))
        direct |= task
        prose = bool(re.search(TOPIC, part) and re.search(ACTION, part))
        prose |= bool(re.search(r"(?:^|请|帮我|一下)审稿(?:$|一下)|全文审[读稿]|写作提纲|起草提案|peer.review (?:this|the) manuscript", part))
        # A named location ("abstract") may merely locate a line break or citation.
        narrow = hits - {"handoff.md", "style.md", "openreview.md", "revision.md"}
        concrete = re.search(r"(?:改写|撰写|起草|改好|润色|重写|修订|rewrite|draft|revise|polish).{0,16}(?:" + TOPIC + r")(?!中?的?(?:图注|参考文献|排版|孤词|留白|格式|末行|图例|图题))", part)
        if prose and is_prose(part, task, narrow, concrete):
            writing = True
    # A separate clause can identify the target of an otherwise vague edit.
    context = " ".join(clauses)
    if not writing and not files and not direct:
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
