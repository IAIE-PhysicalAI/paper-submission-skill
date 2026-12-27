"""Advise which references a request needs. The plan never grants editing permission."""
import json
import re
import sys
import unicodedata

TOPIC = (
    r"论文|文章|研究报告|开题报告|稿件|正文|文稿|改稿|初稿|全文|段落|这.{0,2}段|提案|申请书|摘要|引言|绪论|综述|"
    r"局限|贡献|结语|研究问题|研究背景|研究目标|研究目的|研究假设|文献回顾|小节|相关工作|"
    r"方法(?:段|部分|章节|节)|实验(?:段|结果|部分|章节)|结果(?:段|节|部分|分析)|段结果|"
    r"实证分析|分析段|段话|段文字|研究计划|研究方案|讨论|结论|提纲|大纲|推论|学术表达|期刊表达|"
    r"\b(?:abstract|introduction|limitations?|related work|background|literature review|"
    r"research (?:questions?|hypotheses)|contributions?|manuscript|paper|proposal|discussion|"
    r"conclusion|results?|methods?|paragraph|section|outline|dissertation|article|thesis)\b"
)
ACTION = (
    r"写|撰|拟|起草|讲给|讲清|说清|讲明白|解释给|补充|扩展|评价|评估|点评|建议|审视|读一下|读一遍|把关|调整措辞|精炼|"
    r"压到|缩短|列出.{0,18}(?:提纲|大纲)|组织|规划|设计|通读|评议|评析|校对|审[查阅核稿读]|评[审阅]|润色|修改|修订|改|"
    r"整理|生成|优化|精简|压缩|扩充|翻译|译成|给出.{0,8}替换|评一下|纠正|检查|重组|梳理|理顺|重构|打磨|"
    r"\b(?:draft|sketch|turn|write|revise|edit|rewrite|review|polish|improve|translate|"
    r"critique|assess|evaluate|outline|compose|condense|expand|refine|rework|restructure|"
    r"rephrase|reword|tighten|shorten|proofread|check|summari[sz]e)\b"
)
SPECIAL = {
    "submission-checklist.md": (
        r"时区|截止|倒排|征稿|选会|投稿要求|投稿须知|首投|备投|投稿日程|投稿计划|匿名(?!审稿意见)|双盲|字数限制|注册时间|页数|投稿清单|会务|截稿|"
        r"提交时间|校样|版权转让|投稿系统|投稿文件|deadline|time ?zone|\butc\b|word limit|page limit|"
        r"due date|anonymi|submission (?:plan|checklist|portal|rules)|upload|call for papers|camera.ready deadline"
    ),
    "manuscript-review.md": (
        r"孤[行词]|末行|单词独占|留白|空白页|分节符|排版|版式|格式|对齐方式|行距|页边距|断行|换行|分页|"
        r"单栏|双栏|栏宽|跨.{0,2}栏|字号|\b(?:orphan|widow|layout|formatting|line break|font size|margin|spacing|two.column)s?\b"
    ),
    "figures/README.md": (
        r"画图|绘图|制图|作图|审图|图例|矢量图|示意图|曲线图|分布图|坐标轴|方法图|动机图|架构图|流程图|配色|框图|比例尺|折线图|柱状图|散点图|"
        r"画.{0,8}图|(?:draw|make|design|sketch|create|plot).{0,15}chart|flowchart|plot\b|diagram|figure design|(?:review|check|critique|create|make|draw|design|sketch|plot).{0,24}figure(?! caption)"
    ),
    "evidence-audit.md": (
        r"参考文献|文献条目|查文献|文献表|文献标注|引用|引文|出版信息|专著|找.{0,10}文献|核[查对实]统计|创新性|基线|分母|"
        r"校验数据|\b(?:doi|apa|mla|bibtex|crossref|zotero)\b|bibliograph|citation|references?\b|baseline"
    ),
    "mechanistic-evidence.md": r"因果|探针|干预|共变|causal|causation|intervention|probe\b",
    "quick-check.md": (
        r"只核实|核实.{0,8}事|官方出处|(?:核[查对实]|复核|查|验证|核验|核一下).{0,16}(?:断言|主张|事实|数值|数字|百分|比例|数目|计数|说法|句|"
        r"数据|差值|准确率|正确率|是否属实)|验算|[复核]算|fact.check|check whether|"
        r"(?:verify|validate|check).{0,25}(?:claim|statistic|percentage|numbers?|figures? in|calculation|assertion|arithmetic)"
    ),
    "style.md": r"文风|样稿|作者风格|写作风格|写作习惯|(?:保留|沿用|按照|模仿|保持)(?:我|我的|作者|原文|原稿|原有|之前|一贯|惯用|自己|的){0,4}(?:语气|口吻|人称|语态|句式)|author.s (?:voice|style)",
    "handoff.md": (
        r"接续|交接|延续|续上|上次|上轮|上一轮|新旧稿|前后两版|旧稿|已保存.{0,3}稿|二稿|(?:核对|检查|复查|重读|比对).{0,6}修订稿|旧值|"
        r"改后复查|复验|漏改|越权改|(?:更新|修正|新版本|新版|换了|更正).{0,5}(?:表格|表[一二三四五\d]|数据|记录)|"
        r"(?:表格|表\s*[一二三四五\d]+|实验数据).{0,5}(?:更新|更正|修正|变了)|"
        r"handoff|previous (?:session|version|draft)|(?:new|updated|revised) (?:data|table|draft)|"
        r"saved (?:draft|revision|manuscript)|recheck (?:the )?(?:edits|revision)"
    ),
    "openreview.md": r"openreview|公开评审|独立初审|peer review",
    "revision.md": r"返修|回复评审|回复审稿|答复评审|回复意见|审稿回复|提纲|大纲|段落顺序|rebuttal|response to reviewers|outline",
}
DIRECT = (r"图注|图题|图例|函数|公式|代码|语法错误|编译报错|算出|计算|算一下|只算|重算|换算|多少|求平均|置信区间|增幅|几个百分点|"
          r"caption|legend|function|calculat|how (?:many|much)|compute|convert|percentage point|\b(?:python|pandas|code|sql|excel|syntax|pseudocode|compiler)\b")
NEGATIVE = (r"不要|无需|不需要|勿|不必|不做|不动|不用|(?<![分区差类])别(?=[把替改写查画动做让去再提])|"
            r"禁止|暂不|不改|不写|不润色|do not\b|don['’]t\b|without\b|skip\b|no need to\b")
SPLIT = (r"[,。？！!?；;\n]|\.(?=\s|$)|(?=同时|但|另(?:请|外)|以及(?=[改写核画查审])|并且|"
         r"并(?=[核检修改写润审画查整])|然后|再(?=[核检修改写润审画查整])|只(?:要|需|用|改|查|修|做)|"
         r"\b(?:and then|and (?=write|review|polish|edit|check|revise|draw|plot|rewrite|draft|verify|"
         r"assess|summarize|translate|calculate)|then|but|only)\b)")
FORM = (r"图注|图题|单栏|双栏|参考文献|文献条目|代码|字号|排版|孤词|孤行|留白|格式|末行|图例|"
        r"caption|bibliograph|citation|references?\b|layout|line break|formatting")
NARRATIVE = (r"逻辑|论证|说服力|表述|措辞|推理|审稿意见|主要问题|证据是否|观点|贡献是否|"
             r"argument|logic|coherence|overclaim|tone|clarity|causal claims?|reasoning")
COMBINED = (r"(?:摘要|引言|正文|结论|方法段|结果段|讨论|段落)\s*(?:和|与|及|以及|、)\s*(?:图注|图例|代码|图表|方法图)|"
            r"(?:图注|图例|图表|代码|方法图)\s*(?:和|与|及|以及|、)\s*(?:摘要|引言|正文|结论|方法段|结果段|讨论)|"
            r"(?:abstract|introduction|conclusion|section|paragraph)\s+and\s+(?:the )?(?:figure |table )?caption|"
            r"caption\s+and\s+(?:the )?(?:abstract|introduction|conclusion|discussion)")
BACKGROUND = r"^(?:我|我们|这篇|论文|稿件|摘要|结果段|结论|引言)?(?:已(?:经)?|刚|正在|我在)(?:写|改|完成)|\b(?:i|we) (?:have|wrote|am writing|are writing)\b"
FOLLOWUP = r"review (?:its|the) (?:organization|logic|structure|argument)|reorganize|重组|改写|润色|改得|改成|重写|替换原文|写成|改为|理顺|译成|给.{0,5}改句|rephrase it|rewrite it|revise it"


def prose_target(part, direct, hits):
    if re.search(BACKGROUND, part):
        return False
    if not re.search(TOPIC, part):
        return bool(re.search(r"(?:^|请|帮我)审稿(?:$|一下)|全文审[读稿]", part))
    if not re.search(ACTION, part) and "提纲" not in part and "大纲" not in part:
        return False
    if re.search(COMBINED, part) or re.search(r"(?:修改|润色|改写|重写).{0,9}(?:段|节|摘要|引言).{0,16}(?:描述|表述|措辞|解释|论述)", part):
        return True
    if direct or re.search(FORM, part) or re.search(r"(?:draw|sketch|plot).{0,16}(?:chart|diagram|figure)", part):
        return False
    if re.search(NARRATIVE, part):
        return True
    if not hits - {"handoff.md", "style.md", "openreview.md", "revision.md"}:
        return True
    return bool(re.search(r"(?:改写|撰写|起草|写成|润色|重写|修订|rewrite|draft|revise|polish).{0,16}(?:" + TOPIC + ")", part)
                or re.search(r"(?:审阅|评审|审读|通读|review|critique|assess).{0,16}(?:论文|稿件|manuscript|paper\b)", part))


def plan(request):
    """Return advice, not write permission. Explicit user scope always wins."""
    text = unicodedata.normalize("NFKC", request).lower().strip()
    if not text:
        raise ValueError("Supply a request on stdin.")
    # Quoted examples are data, not extra requests.
    text = re.sub(r'“[^”]*”|‘[^’]*’|"[^"]*"|\x60[^\x60]*\x60', " ", text)
    # An explanation of an earlier edit is not a fresh instruction to edit.
    if re.search(r"为什么.{0,20}(?:改成|换成|删掉|改为|这么改)|解释.{0,6}(?:修改原因|改动理由)|why did you (?:edit|change|remove|replace)", text):
        if not re.search(r"(?:再|另|同时|然后|并|请|and |then )\s*(?:改写|修订|润色|重写|修改|核对|rewrite|revise|edit|check)", text):
            return {"mode": "specialist", "read": ["references/handoff.md"]}
    files = set()
    writing = direct = False
    clauses = []
    for part in re.split(SPLIT, text):
        part = re.split(NEGATIVE, part, maxsplit=1)[0].strip()
        if not part:
            continue
        clauses.append(part)
        hits = {name for name, regex in SPECIAL.items() if re.search(regex, part)}
        files.update(hits)
        task = bool(re.search(DIRECT, part))
        direct |= task
        writing |= prose_target(part, task, hits)
    if not writing and any(re.search(TOPIC, c) for c in clauses):
        writing = any(re.search(FOLLOWUP, c) and not re.search(FORM + "|" + DIRECT, c)
                      and not re.search(BACKGROUND, c) and not re.search(r"排版|字号|单词|格式|单栏|双栏|行距|栏宽|分页|字体", c) for c in clauses)
    # A request to inspect a saved diff does not itself request prose review.
    if "handoff.md" in files and re.search(r"只(?:核对|比较|检查|复查).{0,12}(?:差异|范围|有没有漏改)|only (?:check|compare).{0,12}diff", text):
        if not any(re.search(FOLLOWUP, c) and not re.search(r"标出|列出|指出", c) for c in clauses):
            writing = False
    if writing:
        files.add("paper-writing.md")
    mode = "writing" if writing else "specialist" if files or direct else "undetermined"
    return {"mode": mode, "read": ["references/" + name for name in sorted(files)]}


if __name__ == "__main__":
    try:
        print(json.dumps(plan(sys.stdin.buffer.read().decode("utf-8-sig"))))
    except ValueError as error:
        sys.exit(str(error))
