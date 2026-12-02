#!/usr/bin/env python3
# check_dict —— 合规字典校验器：解析 GLOBAL-MASTER.md 的"合规字典"节，对消息做零 LLM 机械匹配
#
# 用法：
#   check_dict.py --lint                  # 结构校验（字典节存在、条目格式合法），exit 0=通过 / 1=不通过
#   check_dict.py "消息内容"              # 匹配消息，exit 0=未命中 / 2=命中
#   check_dict.py --lint "消息内容"       # 先结构校验再匹配
#
# 命中时输出 JSON（条目/触发词/动作），供钩子脚本消费；
# 未命中时静默。本脚本只做匹配与报告，不执行动作。

import json
import re
import sys
from pathlib import Path

MASTER = Path.home() / "Developer" / "agent-os" / "GLOBAL-MASTER.md"
DICT_HEADING = "合规字典"
ENTRY_RE = re.compile(r"^-\s*(.+?)\s*→\s*(.+)$")


def extract_dict_section(text: str) -> str:
    """抽取字典节正文（含在 ```markdown 围栏内，按二级标题切）。"""
    lines = text.splitlines()
    out, inside = [], False
    for line in lines:
        if line.strip().startswith("## ") and DICT_HEADING in line:
            inside = True
            continue
        if inside and line.strip().startswith("## "):
            break  # 下一节开始
        if inside:
            out.append(line)
    return "\n".join(out)


def parse_entries(section: str) -> list[dict]:
    """解析条件式条目：- 触发词|触发词 → 动作。忽略空行与引用行。"""
    entries = []
    for line in section.splitlines():
        line = line.strip()
        if not line or line.startswith(">"):
            continue
        m = ENTRY_RE.match(line)
        if not m:
            entries.append({"raw": line, "valid": False})
            continue
        triggers = [t.strip() for t in m.group(1).split("|") if t.strip()]
        entries.append({"raw": line, "valid": bool(triggers),
                        "triggers": triggers, "action": m.group(2).strip()})
    return entries


def lint(entries: list[dict]) -> list[str]:
    """结构校验：返回问题列表，空列表=通过。"""
    problems = []
    if not entries:
        problems.append("字典节为空或不存在")
        return problems
    for i, e in enumerate(entries, 1):
        if not e["valid"]:
            problems.append(f"第 {i} 条格式非法（应为 `- 触发词|触发词 → 动作`）：{e['raw']}")
        elif "triggers" in e and len(e["triggers"]) == 0:
            problems.append(f"第 {i} 条触发词为空：{e['raw']}")
    return problems


def match(entries: list[dict], message: str) -> list[dict]:
    """返回命中的条目（触发词/动作），未命中返回空。"""
    hits = []
    for e in entries:
        if not e["valid"]:
            continue
        for t in e["triggers"]:
            if t.lower() in message.lower():
                hits.append({"trigger": t, "action": e["action"]})
                break  # 单条目内一个触发词命中即够
    return hits


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--lint"]
    do_lint = "--lint" in sys.argv[1:]
    message = " ".join(args).strip()

    if not MASTER.exists():
        print(f"找不到母版：{MASTER}", file=sys.stderr)
        return 1

    entries = parse_entries(extract_dict_section(MASTER.read_text(encoding="utf-8")))

    if do_lint:
        problems = lint(entries)
        if problems:
            for p in problems:
                print(f"[字典问题] {p}", file=sys.stderr)
            return 1
        print(f"字典结构 OK（{sum(1 for e in entries if e['valid'])} 条条目）")
        if not message:
            return 0

    if not message:
        print("用法：check_dict.py [--lint] \"消息内容\"", file=sys.stderr)
        return 1

    hits = match(entries, message)
    if hits:
        print(json.dumps({"hit": True, "matches": hits}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"hit": False}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
