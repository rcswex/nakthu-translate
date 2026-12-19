#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
nakthu_lex.py - 梦天语译写辅助（仅标准库）

子命令
  where                         显示解析到的档案路径
  lookup <词形或汉字> [...]      查词：按转写词形（忽略调符也行）或按汉义；汉字另查《汉字—梦天语词典》；--all 连释义正文里的提及也列出
  check  <文件|->               校验一段梦天语转写：词形是否在册、一格一音节、冒号误用、复合长度、小词叠放、临时词占比
  coin   --form ... --gloss ... 把新铸 ✧ 词登记到 _temp/新铸词列表.md（先查撞形；--kind 限五类）
  gap    --zh ... --handled ... 把词典里查不到的汉义登记到 _temp/缺词候选.md（给词典编委）

档案根目录解析顺序：--root > 环境变量 NAKTHU_ROOT > 随 skill 打包的 ../archive
（根目录下应有 language/ 子目录；传入 language 目录本身也行）

新铸词列表位置（文件名固定为 新铸词列表.md）：
  --temp > 环境变量 NAKTHU_TEMP > 自当前目录向上找到含 language/梦天语词典.md 的目录，取其 _temp
  > 当前目录/_temp
"""
import argparse
import datetime as _dt
import os
import re
import sys
import unicodedata
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

BUNDLED = Path(__file__).resolve().parent.parent / "archive"
SUPPLEMENT = Path(__file__).resolve().parent.parent / "data" / "backfill-glosses.md"
GAP_NAME = "缺词候选.md"
KINDS = ("复合", "专名", "变调", "变核", "声训新形")
SHORT_TEXT = 40   # 词符数低于此值视为短文
SHORT_CAP = 3     # 短文每篇已登记 ✧ 的上限
COIN_NAME = "新铸词列表.md"

# 档案文件名：随包快照用 ASCII 名（Chat 上传不接受含中文的 zip 路径）；
# 作者的活档案仍用中文名。两种都认，先 ASCII 后中文。
GRADED = ("graded-dictionary.md", "梦天语分级词典.md")
DICT = ("dictionary.md", "梦天语词典.md")
LEDGER = ("provisional-ledger.md", "临时词账.md")
MAIN_BOOK = ("main-book.md", "梦天语（Nakthu）：一门旨在加速人类进步的造语.md")
COMPENDIUM = ("compendium.md", "梦天语（Nakthu）文学与翻译汇编【上册】.md")
REGISTER_SAMPLES = ("register-samples.md", "梦天语文体示例集.md")
HANDBOOK = ("grammar-handbook.md", "梦天语词法手册.md")
HAN = ("han-dictionary.md", "汉字—梦天语词典.md")
STYLISTICS = ("stylistics-handbook.md", "梦天语文体学手册.md")
VERB_ENDINGS = ("verb-endings.md", "动词的收尾.md")


def find_file(base_dir: Path, names) -> Path:
    """在 base_dir 下按候选名找文件；都不在就返回第一个候选（供报错显示）。"""
    for n in names:
        p = base_dir / n
        if p.exists():
            return p
    return base_dir / names[0]

TONE_MARKS = {"\u0304", "\u0300", "\u0301", "\u0309", "\u0303", "\u0323", "\u0302"}
CJK = re.compile(r"[\u4e00-\u9fff]")
HEAD_OK = re.compile(r"^[A-Za-zəɣʃθʔŋ\u0300-\u036f'ʼ:\-… !?]+$")
# 转写里的词素字符（含连字符与长音符）
TOKEN = re.compile(r"[A-Za-zəɣʃθʔŋ\u0300-\u036f'ʼ:\-]+")
VOWELS = set("aeiouəAEIOU")

# 词典未必逐条收、但正字法规定存在的封闭成分（零调，分写或连写）
FREE_ZERO = {
    # 座架 15
    "iu", "əu", "iə", "əi", "ei", "ui", "uə", "io", "uo", "eo", "əo", "oi", "ou", "oe", "oə",
    # 模态（座架长音形）
    "iu:", "əu:", "iə:", "əi:", "ei:", "ui:", "uə:", "io:", "uo:", "eo:", "əo:", "oi:", "ou:", "oe:", "oə:",
    # 量词
    "i:", "u:", "e:", "o:",
    # 真值算子
    "ʔaʔ", "ʔiʔ", "ʔuʔ", "ʔeʔ", "ʔoʔ", "ʔəʔ", "ʔa:ʔ", "ʔi:ʔ", "ʔu:ʔ", "ʔe:ʔ", "ʔo:ʔ", "ʔə:ʔ",
}
CLITIC_ZERO = {
    # 判据
    "i:", "u:", "e:", "mu:", "ui", "ei", "əu", "əi", "iu", "iə", "o:",
    # 信息结构 五短五长
    "əe", "ie", "ue", "eə", "eu", "əe:", "ie:", "ue:", "eə:", "eu:",
    # 其他附着
    "və", "ʃroθ", "nəm", "nem", "nam", "na:m", "num", "nim", "v", "w", "də",
}
# 循格（本形与三个域形）与过程、相互、能力、程度、虚拟、重复、延续、受八族小词：载调形都算。
# 循格确指的两格 -num（从）、-nim（第）只有零调形，在 CLITIC_ZERO 里，不进这一张
CLITIC_BASES = {"nəm", "nem", "nam", "na:m", "lə", "vlə", "zə", "tə", "ʃə", "rə", "sə", "hə"}
# 界标：挂在整个成分上（数、时间、处所的区间、一列东西的首尾），不计入内容段，只进总段
BOUNDARY = {unicodedata.normalize("NFD", x) for x in ("rīŋ", "rūŋ")}


def nfd(s: str) -> str:
    return unicodedata.normalize("NFD", s)


def key(s: str) -> str:
    s = nfd(s.strip())
    return s.rstrip("…!?").strip()


def base(s: str) -> str:
    return "".join(ch for ch in nfd(s) if ch not in TONE_MARKS)


def vowel_groups(s: str) -> int:
    n, prev = 0, False
    for ch in base(s):
        v = ch in VOWELS
        if v and not prev:
            n += 1
        prev = v
    return n


def resolve_root(arg):
    for c in (arg, os.environ.get("NAKTHU_ROOT"), str(BUNDLED)):
        if not c:
            continue
        p = Path(c)
        if p.name == "language" and p.is_dir():
            p = p.parent
        if (p / "language").is_dir():
            return p
    sys.exit("找不到梦天语档案根目录（应含 language/ 子目录）。请用 --root 或设置环境变量 NAKTHU_ROOT；随 skill 打包的 archive/ 也缺失。")


def coin_path_info(arg=None, name=COIN_NAME):
    """返回 (路径, 来由)。来由说明为什么落在这里，免得静默跟着 cwd 走。"""
    if arg:
        p = Path(arg)
        return (p if p.suffix == ".md" else p / name), "来自 --temp"
    e = os.environ.get("NAKTHU_TEMP")
    if e:
        return Path(e) / name, "来自环境变量 NAKTHU_TEMP"
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if find_file(d / "language", DICT).exists():
            return d / "_temp" / name, f"自当前目录向上找到含 language/ 的目录：{d}"
    return here / "_temp" / name, ("⚠ 当前目录及其上级都没有 language/，回落到当前目录的 _temp。"
                                   "若这不是你要的位置，请用 --temp 或设 NAKTHU_TEMP 指定。")


def resolve_coin_path(arg=None) -> Path:
    return coin_path_info(arg)[0]


class Lex:
    def __init__(self, root: Path, coin_path: Path = None):
        self.root = root
        self.coin_path = coin_path or resolve_coin_path()
        self.lang = root / "language"
        self.entries = {}   # key -> [entry]
        self.by_base = {}   # base -> set(form)
        self.coined = {}    # key -> row dict  (新铸词列表 + 词账 ✧)
        self.loaded = []
        self._load_dict(find_file(self.lang, GRADED), "分级", graded=True)
        self._load_dict(find_file(self.lang, DICT), "词典", graded=False)
        # 回补词义补遗：2026-11-29 回补已全部落进词典正文，本文件现为空表；保留载入，备日后再有「在册而正文未收」的词
        self._load_dict(SUPPLEMENT, "补遗", graded=True)
        self._load_ledger(find_file(self.lang, LEDGER))
        self._load_coin_list(self.coin_path)

    # -- 加载 -------------------------------------------------------
    def _add(self, form, level, src, text, gloss=""):
        k = key(form)
        e = {"form": form, "level": level, "src": src, "text": text, "gloss": gloss}
        self.entries.setdefault(k, []).append(e)
        self.by_base.setdefault(base(k), set()).add(form)

    def _load_dict(self, path: Path, src: str, graded: bool):
        if not path.exists():
            print(f"[警告] 缺少 {path}", file=sys.stderr)
            return
        self.loaded.append(str(path))
        level = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^#\s*第\s*(\d+)\s*级", line)
            if m:
                level = int(m.group(1))
                continue
            m = re.match(r"^\*\*([^*\n]+?)\*\*(.*)$", line)
            if not m:
                continue
            head, rest = m.group(1).strip(), m.group(2)
            if CJK.search(head) or "`" in head or not HEAD_OK.match(nfd(head)):
                continue
            g = re.search(r"【([^】]*)】", rest)
            self._add(head, level if graded else None, src, rest.strip(), g.group(1) if g else "")

    def _load_ledger(self, path: Path):
        if not path.exists():
            return
        self.loaded.append(str(path))
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|\s*✧\s*`([^`]+)`\s*\|(.*)$", line)
            if m:
                cells = [c.strip() for c in m.group(2).split("|")]
                self._add(m.group(1), None, "词账✧", " | ".join(cells))
                self.coined[key(m.group(1))] = {"src": "词账✧"}
                continue
            m = re.match(r"^\|\s*\*\*第\s*(\d+)\s*级\*\*\s*\|", line)
            if m:  # 回补候选表：37 枚在册但未进本地词典正文
                lv = int(m.group(1))
                for f in re.findall(r"`([^`]+)`", line):
                    if key(f) not in self.entries:
                        self._add(f, lv, "词账·回补", "（回补之一；若词典正文未收，释义见主书/词账）")

    def han_rows(self):
        """《汉字—梦天语词典》的正条：(字头, 拼音, 例词, 译词, 释义)。按需载入，只供 lookup 用；
        卷中所增的词头都已收进《梦天语词典》，check 不必读它。"""
        path = find_file(self.lang, HAN)
        rows, head = [], ""
        if not path.exists():
            return rows
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 5 or not re.fullmatch(r"`[^`]+`", cells[3]):
                continue
            m = re.search(r"\*\*([^*]+)\*\*", cells[0])
            if m:
                head = m.group(1)
            rows.append((head, cells[1], cells[2], cells[3].strip("`"), cells[4]))
        return rows

    def _load_coin_list(self, path: Path):
        if not path.exists():
            return
        self.loaded.append(str(path))
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|\s*✧\s*`([^`]+)`\s*\|(.*)$", line)
            if m:
                cells = [c.strip() for c in m.group(2).split("|")]
                gloss = cells[1] if len(cells) > 1 else ""
                self.coined[key(m.group(1))] = {"src": "新铸词列表", "gloss": gloss, "cells": cells}
                self._add(m.group(1), None, "新铸词列表✧", " | ".join(cells), gloss)

    # -- 判定 -------------------------------------------------------
    def known(self, form):
        return key(form) in self.entries

    def coined_only(self, form):
        """只在 ✧ 账上（词账、新铸词列表）、词典没有收的形。"""
        k = key(form)
        return k in self.coined and all(e["src"].endswith("✧") for e in self.entries.get(k, []))

    def variants(self, form):
        return sorted(self.by_base.get(base(key(form)), set()))


# ---------------------------------------------------------------- lookup
def cmd_lookup(args):
    lex = Lex(resolve_root(args.root), resolve_coin_path(args.temp))
    han_cache = None
    for q in args.query:
        print(f"== {q}")
        hits = []
        body = 0   # 仅在释义正文里提到（不算命中，除非 --all）
        if CJK.search(q):
            # 命中分层：0 【】恰好是它 · 1 【】含它 · 2 释义开头一小句含它 · 3 释义正文里提到
            for k, es in lex.entries.items():
                for e in es:
                    t = e["text"]
                    after = re.sub(r"^\s*(?:✦\s*)?【[^】]*】", "", t).lstrip()
                    head = re.split(r"[。；;，,]", after, maxsplit=1)[0][:14]
                    if q == e["gloss"]:
                        hits.append((0, e))
                    elif q in e["gloss"]:
                        hits.append((1, e))
                    elif q in head:
                        hits.append((2, e))
                    elif q in t:
                        if args.all:
                            hits.append((3, e))
                        else:
                            body += 1
        else:
            qk, qb = key(q), base(key(q))
            for k, es in lex.entries.items():
                for e in es:
                    if k == qk:
                        hits.append((0, e))
                    elif base(k) == qb:
                        hits.append((1, e))
                    elif qb and qb in base(k):
                        hits.append((2, e))
        # 同层内：复合短的在前（更接近本词），再按级
        hits.sort(key=lambda t: (t[0], len(base(key(t[1]["form"]))), t[1]["level"] or 99))
        seen, n = set(), 0
        for tier, e in hits:
            sig = (e["form"], e["src"], e["text"][:40])
            if sig in seen:
                continue
            seen.add(sig)
            lv = f"L{e['level']}" if e["level"] else "  "
            t = e["text"].replace("\n", " ")
            print(f"  [{lv:>3}|{e['src']}] {e['form']}  {t[:args.width]}")
            n += 1
            if n >= args.limit:
                print(f"  …（已截断，共 ≥{len(hits)} 条；加 --limit 看更多）")
                break
        if body and not args.all:
            print(f"  （另有 {body} 条仅在释义正文里提到「{q}」，未列出；加 --all 查看。）")
        han = []
        if CJK.search(q):
            if han_cache is None:
                han_cache = lex.han_rows()
            # 字头恰好是它的在前，例词恰好是它的次之，例词里含它的再次
            han = sorted(((0 if q == h else 1 if q == w else 2), i, (h, py, w, f, g))
                         for i, (h, py, w, f, g) in enumerate(han_cache) if q == h or q in w)
            if han:
                print(f"  —— 《汉字—梦天语词典》（字头、读音、例词、译词、释义；先读例词选义）")
                for _, _, (h, py, w, f, g) in han[:args.limit]:
                    print(f"  [汉字卷] {h} {py}  {w}  {f}  {g[:args.width]}")
                if len(han) > args.limit:
                    print(f"  …（已截断，共 {len(han)} 行；加 --limit 看更多）")
        if not hits and not han:
            print("  （【】栏与释义开头都没有它。这不等于语言缺这个词：\n"
                  "   先试同义字、上位词、本名与限定复合，再加 --all 翻释义正文；\n"
                  "   确认真缺，用 `gap` 登记缺词候选，用 `coin` 登记你选的 ✧ 处理。）")


# ---------------------------------------------------------------- check
def is_clitic(lex: Lex, part: str) -> bool:
    k = key(part)
    return k in CLITIC_ZERO or k in BOUNDARY or base(k) in CLITIC_BASES or ("-" + k) in lex.entries


# 复合的三条上限（词法手册四 · 6、二 · 7）：常规线之内随便用，过了常规线要有名目，硬上限之外一律拆
CONTENT_NORM, CONTENT_MAX = 3, 4    # 内容段：载调的词根
TOTAL_NORM, TOTAL_MAX = 5, 6        # 整串：连限定前位、语域前缀、载调小词、零调后附一起数
PARTICLE_NORM, PARTICLE_MAX = 2, 3  # 载调小词（循格的载调形算在内）
# 叠放的四层，由里到外；同层二取一。程度小词 -tə 挂性质词，不进这张表
PARTICLE_LAYER = {"vlə": 1, "hə": 1, "rə": 2, "sə": 2, "lə": 3, "zə": 3, "ʃə": 4}
PARTICLE_NAME = {"vlə": "相互", "hə": "受", "rə": "重复", "sə": "延续", "lə": "过程", "zə": "能力", "ʃə": "虚拟"}
PARTICLE_ORDER = "由里到外：相互 -vlə 或受 -hə，重复 -rə 或延续 -sə，过程 -lə 或能力 -zə，虚拟 -ʃə；同层二取一，虚拟不与过程相叠"
PROVISIONAL_LINE = 20               # 临时词占全篇词符的健康线（%）；实义的 CCV 动词不计入
DENSITY_LINE = 30                   # 复合词符占全篇词符的参考线（%），只作自查
DETERMINERS = {unicodedata.normalize("NFD", x) for x in ("nā", "nī", "sə̀k", "mām", "dīk", "dūk", "wā")}


def has_tone(part: str) -> bool:
    return any(ch in TONE_MARKS for ch in nfd(part))


def count_segments(lex: Lex, parts):
    """一个连字符串里各段分类。返回 (内容段数, 总段数, 载调小词的骨架列表)。

    限定前位（人称词、指示词、wā，连写在最前）、语域前缀、载调小词、零调后附、界标都不计入内容段，只进总段。
    """
    n, content, toned, lead = len(parts), 0, [], True
    for i, p in enumerate(parts):
        k = key(p)
        if lead and i < n - 1 and k in DETERMINERS:
            continue
        lead = False
        if i < n - 1 and not has_tone(p) and (k + "-") in lex.entries:
            continue  # 语域前缀
        if i > 0:
            if k in BOUNDARY:
                continue
            b = base(k)
            if b in CLITIC_BASES and has_tone(p):
                toned.append(b)
                continue
            if k in CLITIC_ZERO or b in CLITIC_BASES or ("-" + k) in lex.entries:
                continue
        content += 1
    return content, n, toned


def stacking_errors(toned):
    """载调小词的叠放次序：四层由里到外，同层不叠，虚拟不与过程相叠。返回说明列表，合规则为空。"""
    seq = [b for b in toned if b in PARTICLE_LAYER]
    errs = []
    for a, b in zip(seq, seq[1:]):
        la, lb = PARTICLE_LAYER[a], PARTICLE_LAYER[b]
        if a == b:
            errs.append(f"{PARTICLE_NAME[a]}小词 -{a} 叠了两枚")
        elif la == lb:
            errs.append(f"{PARTICLE_NAME[a]} -{a} 与{PARTICLE_NAME[b]} -{b} 同层，二取一，不相叠")
        elif la > lb:
            errs.append(f"{PARTICLE_NAME[a]} -{a} 不在{PARTICLE_NAME[b]} -{b} 之前")
    if "lə" in seq and "ʃə" in seq:
        errs.append("虚拟 -ʃə 不与过程 -lə 相叠")
    if errs:
        errs.append(PARTICLE_ORDER)
    return errs


def is_ccv_verb(lex: Lex, form: str) -> bool:
    """CCV 动词的形：起首成簇、单元音、无韵尾；连同挂 -w（减弱）、-v（说成性质）的派生形（去掉 w、v 之后的 CCV 须在册）。

    只凭形认。是不是实义的动作，脚本判不了。
    """
    b = base(key(form))
    m = re.fullmatch(r"([^aeiouə:\-]{2,}[aeiouə]:?)([wv]?)", b.replace("'", "").replace("ʼ", ""))
    if not m:
        return False
    return not m.group(2) or bool(lex.by_base.get(b[:-1]))


def is_rhetorical_long(lex: Lex, parts, attached: bool) -> bool:
    """修辞长读（词法手册四 · 1）：独立成词、没有连字符、单元音的在册实词，韵核 `i` `ə` `u` 延长，原调不变。
    `i:` 点重，`ə:` 强调，`u:` 隔时隔地仍接原指。去掉冒号之后的短形须在册。"""
    if attached or len(parts) != 1:
        return False
    k = key(parts[0])
    if not re.search(r"[iəu][\u0300-\u036f]*:", k):
        return False
    short = k.replace(":", "")
    return short in lex.entries and sum(ch in VOWELS for ch in base(short)) == 1


def classify_part(lex: Lex, part: str, idx: int, attached: bool):
    """返回 (状态, 说明)。状态: ok / coined / variant / unknown"""
    k = key(part)
    if k in lex.entries or (k + "-") in lex.entries or ("-" + k) in lex.entries:
        return "ok", ""
    if k in lex.coined or (k + "-") in lex.coined:
        return "coined", ""
    if k in FREE_ZERO:
        return "ok", ""
    if (idx > 0 or attached) and (k in CLITIC_ZERO or base(k) in CLITIC_BASES):
        return "ok", ""
    vs = lex.variants(part)
    if vs:
        return "variant", "同骨架在册：" + "、".join(vs[:8])
    # 带前缀骨架的 -X 形（如 -nə́m）
    if base(k) in CLITIC_BASES:
        return "ok", ""
    return "unknown", ""


def cmd_check(args):
    root = resolve_root(args.root)
    lex = Lex(root, resolve_coin_path(args.temp))
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    problems, new_compounds, variants, coined_used = [], [], [], {}
    long_forms = []
    content_tokens = compound_tokens = 0
    for ln, line in enumerate(text.splitlines(), 1):
        # 去掉 〔〕 注记与汉字
        clean = nfd(re.sub(r"〔[^〕]*〕", " ", line))
        for m in TOKEN.finditer(clean):
            tok = m.group(0)
            if tok.strip("-:'") == "":
                continue
            if re.fullmatch(r"[A-Z]{1,3}", tok):  # 变量 A B
                continue
            attached = tok.startswith("-")
            core = tok.strip("-")
            if not core:
                continue
            parts = [p for p in core.split("-") if p]
            content_tokens += 1
            # 长音符 `:` 只能跟在元音后；跟在辅音后几乎必是把冒号当标点用（转写禁用冒号作标点）
            colon_bad = [p for p in parts if p.endswith(":") and (len(base(p)) < 2 or base(p)[-2] not in VOWELS)]
            if colon_bad:
                problems.append((ln, tok, f"`{colon_bad[0]}`：长音符 `:` 跟在辅音后，疑似把冒号当标点；转写中冒号只作长音符，立宗靠位置，引语靠 « »"))
                continue
            # 结构：每个连字符段恰一个韵核
            for p in parts:
                vg = vowel_groups(p)
                if vg != 1 and not re.fullmatch(r"[ʔ…]*", p):
                    problems.append((ln, tok, f"段 `{p}` 含 {vg} 个韵核：疑似多音节未加连字符"))
            whole = key(core)
            # 剥掉词尾的附着成分（循格、判据、复数、过程小词…）：它们是能产的，不算新词
            stem = list(parts)
            while len(stem) > 1 and is_clitic(lex, stem[-1]):
                stem.pop()
            skey = key("-".join(stem))
            # 复合的三条上限
            if not any(re.fullmatch(r"[A-Z]{1,3}", p) for p in parts):
                n_content, n_total, toned = count_segments(lex, parts)
                if n_content >= 2:
                    compound_tokens += 1
                registered = whole in lex.entries or whole in lex.coined or (
                    len(stem) > 1 and (skey in lex.entries or skey in lex.coined))
                over, near, bad_particles = [], [], []
                if n_content > CONTENT_MAX:
                    over.append(f"内容 {n_content} 段，过了上限 {CONTENT_MAX}：拆成短语或句子（前位改循格短语；先立一句再用 dīk-、dūk- 指回；题名写成短语）")
                elif n_content > CONTENT_NORM:
                    near.append(f"内容 {n_content} 段：只许两个在册的词相接，或题名、专名、术语、亲属链")
                if n_total > TOTAL_MAX:
                    over.append(f"整串 {n_total} 段，过了上限 {TOTAL_MAX}")
                elif n_total > TOTAL_NORM:
                    near.append(f"整串 {n_total} 段：只有内容四段的串才到六")
                stack = stacking_errors(toned)
                if len(toned) > PARTICLE_MAX:
                    bad_particles.append(f"载调小词 {len(toned)} 枚，过了上限 {PARTICLE_MAX}")
                elif len(toned) > PARTICLE_NORM and not stack:
                    near.append(f"载调小词 {len(toned)} 枚：到了上限，在校记里注一句")
                if stack:
                    bad_particles.append("小词叠放：" + "；".join(stack))
                if over and registered:
                    near.append("；".join(over) + "（已登记的旧形，不作先例）")
                    over = []
                if over or bad_particles:
                    problems.append((ln, tok, "；".join(over + bad_particles)))
                if near:
                    long_forms.append((ln, tok, "；".join(near)))
            if lex.coined_only(whole):  # ✧ 也载入了 entries，先认它，不然数不到
                coined_used[whole] = ln
                continue
            if whole in lex.entries:
                continue
            if len(stem) < len(parts) and (skey in lex.entries or skey in lex.coined):
                if lex.coined_only(skey):
                    coined_used[skey] = ln
                continue
            if is_rhetorical_long(lex, parts, attached):
                continue
            statuses = [classify_part(lex, p, i, attached) for i, p in enumerate(stem)]
            kinds = [s for s, _ in statuses]
            if len(stem) == 1:
                s, note = statuses[0]
                if s == "ok":
                    continue
                if s == "coined":
                    coined_used[whole] = ln
                elif s == "variant":
                    variants.append((ln, tok, note))
                else:
                    problems.append((ln, tok, "未登记：词典/新铸词列表都没有"))
            else:
                if "unknown" in kinds:
                    bad = [p for p, (s, _) in zip(stem, statuses) if s == "unknown"]
                    problems.append((ln, tok, "素未登记：" + "、".join(f"`{b}`" for b in bad)))
                elif "variant" in kinds:
                    for p, (s, n) in zip(stem, statuses):
                        if s == "variant":
                            variants.append((ln, f"{tok} 中的 {p}", n))
                else:
                    new_compounds.append((ln, "-".join(stem) + (("  〔+附着 " + "-".join(parts[len(stem):]) + "〕") if len(stem) < len(parts) else "")))
    print(f"档案根：{root}")
    print(f"已载入：{len(lex.entries)} 个词头；校验词符 {content_tokens} 个\n")
    def block(title, rows, fmt):
        print(f"{title}（{len(rows)}）")
        for r in rows:
            print("  " + fmt(r))
        if not rows:
            print("  无")
        print()
    block("✗ 必须处理", problems, lambda r: f"L{r[0]}  {r[1]}  —  {r[2]}")
    seen, uniq = set(), []
    for r in new_compounds:
        if r[1] not in seen:
            seen.add(r[1]); uniq.append(r)
    block("◇ 复合词，各素在册、整体未登记（待判：命名新概念/专名 → coin 登记；当场的透明限定复合 → 不必另立账）", uniq, lambda r: f"L{r[0]}  {r[1]}")
    block("△ 变调/变形：骨架在册，需人工核该调形是否真实可用", variants, lambda r: f"L{r[0]}  {r[1]}  —  {r[2]}")
    seen_l, uniq_l = set(), []
    for r in long_forms:
        if r[1] not in seen_l:
            seen_l.add(r[1]); uniq_l.append(r)
    block(f"◆ 过了常规线的长串（内容段 {CONTENT_NORM}、整串 {TOTAL_NORM}、载调小词 {PARTICLE_NORM}），要有名目", uniq_l, lambda r: f"L{r[0]}  {r[1]}  —  {r[2]}")
    print(f"✧ 已登记临时词在本稿中出现：{len(coined_used)} 枚" + ("：" + "、".join(coined_used) if coined_used else ""))
    if content_tokens:
        # 实义的 CCV 动词（连同 -w、-v 派生形）不计入临时词的线
        ccv = [k for k in coined_used if is_ccv_verb(lex, k)]
        n_c, n_p = len(coined_used) - len(ccv), len(uniq)
        if ccv:
            print(f"  其中 CCV 动词 {len(ccv)} 枚不计入临时词的线：{'、'.join(ccv)}"
                  "（须是实义的动作；语法意思不铸成 CCV，这一点脚本判不了）")
        if content_tokens >= SHORT_TEXT:
            ratio = 100 * (n_c + n_p) / content_tokens
            flag = f"  ← 超过 {PROVISIONAL_LINE}%，须重配弯，少铸" if ratio > PROVISIONAL_LINE else ""
            print(f"临时词占词符：≤{ratio:.1f}%（上限估计，含待判复合；健康线 {PROVISIONAL_LINE}%，CCV 动词不计入）{flag}")
        else:
            # 短文（< SHORT_TEXT 词符）：一枚就越线，百分比没有意义，改用绝对数
            flag = f"  ← 超过 {SHORT_CAP} 枚，须重配弯" if n_c > SHORT_CAP else ""
            print(f"临时词：已登记 {n_c} 枚，待判复合 {n_p} 个（全文仅 {content_tokens} 词符，属短文，"
                  f"不看百分比；线是每篇已登记 ✧ ≤ {SHORT_CAP} 枚，且逐枚过铸词四关）{flag}")
        density = 100 * compound_tokens / content_tokens
        flag = f"  ← 过了 {DENSITY_LINE}% 的参考线：回头看哪些可以换成单词根，哪些可以摊开说" if density > DENSITY_LINE and content_tokens >= SHORT_TEXT else ""
        print(f"复合词符（内容两段以上）占词符：{density:.1f}%（参考线 {DENSITY_LINE}%，只作自查；诗题、术语密的文章天然偏高）{flag}")
    print("\n注：本脚本只核词形、一格一音节、复合的长度与小词的叠放次序；座架位置、否定位置、判据辖域、事化等语法须人工对照词法手册。")


# ---------------------------------------------------------------- coin
COIN_HEAD = """# 新铸词列表

**译写过程中产生的 ✧ 临时词。** 不是词典：进不了词典、词表、考级。规矩：

1. **铸之前先查**（`nakthu_lex.py lookup`）：词典、分级词典、本列表。撞形即并，不许同一个形两个义。
2. **级由形算出**：四个槽逐一读，取最晚那一项资源的级。
3. **「例句不够」与「语言缺词」是两件事**：真缺的标 ✦ 候选，另交词典编委，不在此账停留。
4. 过铸词四关：格点核查（骨架空）· 不添新簇 · 年代落位 · 听感回避。
5. **行首标 ✦ 的已收入《分级词典》《词典》**，不再是临时词：`check` 按词典词算，`coin` 不许重铸。行留在这里，作首见记录。
6. **复合守三条上限**：内容段常规三、至多四（四段只许两个在册的词相接，或题名、专名、术语、亲属链），五段不许；整串连限定前位、语域前缀、小词、后附常规五、至多六；载调小词常规两枚、至多三枚。超限的拆成短语或句子。
7. **当场的透明复合，第二篇再用即登记**：头一次用、中心语在册的可以不立账，在译解里拆开说一遍；别的篇目再用到，就登进本列表，形与义从此固定。`nā-X`、`dīk-X` 之类的所属与指示连写不是构词，不登记。

| ✧形 | 构成（逐槽或构拟） | 义 | 类 | 级 | 首见（篇目·日期） |
|---|---|---|---|---|---|
"""


def cmd_coin(args):
    root = resolve_root(args.root)
    path = resolve_coin_path(args.temp)
    lex = Lex(root, path)
    form = args.form.strip()
    k = key(form)
    path.parent.mkdir(parents=True, exist_ok=True)
    # 撞形检查
    if k in lex.entries and k not in lex.coined and not args.force:
        es = lex.entries[k]
        sys.exit(f"✗ `{form}` 已在册（{es[0]['src']}）：{es[0]['text'][:80]}\n  不得重铸；若义不同，换一个形。")
    if k in lex.coined and lex.coined[k].get("src") == "词账✧" and not args.force:
        sys.exit(f"✗ `{form}` 已在《临时词账》✧：同形请直接沿用，不要在此重登记（加 --force 可强登）。")
    vs = [v for v in lex.variants(form) if key(v) != k]
    if vs:
        print(f"△ 同骨架（仅调不同）在册：{'、'.join(vs[:8])}——请确认这一调形不撞既有义。")
    stamp = _dt.date.today().isoformat()
    first = f"{args.source}·{stamp}" if args.source else stamp
    row = f"| ✧ `{form}` | {args.slots} | {args.gloss} | {args.kind} | {args.level} | {first} |"
    if not path.exists():
        path.write_text(COIN_HEAD, encoding="utf-8", newline="\n")
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^\|\s*✧\s*`([^`]+)`\s*\|(.*)$", line)
        if m and key(m.group(1)) == k:
            cells = [c.strip() for c in m.group(2).split("|") if c.strip() != ""]
            old_gloss = cells[1] if len(cells) > 1 else ""
            if old_gloss != args.gloss:
                sys.exit(f"✗ 撞形而两义：`{form}` 已登记为「{old_gloss}」，现拟「{args.gloss}」。换形，或确认同义。")
            if args.source and args.source not in line:
                lines[i] = line.rstrip(" |") + f"；{first} |"
                path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
                print(f"= `{form}` 已登记，同义；已追加首见：{first}")
            else:
                print(f"= `{form}` 已登记，同义，无需改动。")
            return
    raw = path.read_text(encoding="utf-8")
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        if raw and not raw.endswith("\n"):
            fh.write("\n")
        fh.write(row + "\n")
    print(f"+ 已登记 ✧ `{form}` → {path}")


# ---------------------------------------------------------------- where
def cmd_where(args):
    root = resolve_root(args.root)
    lang = root / "language"
    print(f"档案根：{root}")
    for base_dir, names in ((lang, GRADED), (lang, DICT), (lang, HAN), (lang, LEDGER), (lang, MAIN_BOOK),
                            (lang, COMPENDIUM), (lang, STYLISTICS), (lang, REGISTER_SAMPLES),
                            (lang, VERB_ENDINGS), (lang / "_grammar_book", HANDBOOK)):
        p = find_file(base_dir, names)
        print(f"  {'✓' if p.exists() else '✗'} {p}")
    cp = resolve_coin_path(args.temp)
    print(f"  新铸词列表：{cp}  {'（已存在）' if cp.exists() else '（尚未创建，首次 coin 时生成）'}")
    src = "随 skill 打包的快照" if root.resolve() == BUNDLED.resolve() else "外部（--root / NAKTHU_ROOT）"
    print(f"  档案来源：{src}")
    _, why = coin_path_info(args.temp)
    print(f"  新铸词列表位置依据：{why}")
    gp, _ = coin_path_info(args.temp, GAP_NAME)
    print(f"  缺词候选：{gp}  {'（已存在）' if gp.exists() else '（尚未创建）'}")
    print(f"  回补词义补遗：{SUPPLEMENT}  {'✓' if SUPPLEMENT.exists() else '✗ 缺失'}")


# ---------------------------------------------------------------- gap
GAP_HEAD = """# 缺词候选

**译写中遇到的、词典里查不到的汉义。** 这不是新铸词表（那是 `新铸词列表.md`），而是给词典编委的候选清单：
这个汉义在本次译写里没有现成词可用，当时怎么处理的，处理得是否站得住。

| 汉义 | 所指（语境） | 已查（lookup 关键词） | 当前处理 | 首见（篇目·日期） |
|---|---|---|---|---|
"""


def cmd_gap(args):
    path, _ = coin_path_info(args.temp, GAP_NAME)
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = _dt.date.today().isoformat()
    first = f"{args.source}·{stamp}" if args.source else stamp
    row = f"| {args.zh} | {args.refers} | {args.searched} | {args.handled} | {first} |"
    if not path.exists():
        path.write_text(GAP_HEAD, encoding="utf-8", newline="\n")
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == args.zh and line.startswith("|") and "汉义" not in line and not line.startswith("|--"):
            if args.source and args.source not in line:
                lines[i] = line.rstrip(" |") + f"；{first} |"
                path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
                print(f"= 「{args.zh}」已在缺词候选里；已追加首见：{first}")
            else:
                print(f"= 「{args.zh}」已在缺词候选里，无需改动。")
            return
    raw = path.read_text(encoding="utf-8")
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        if raw and not raw.endswith("\n"):
            fh.write("\n")
        fh.write(row + "\n")
    print(f"+ 已登记缺词候选「{args.zh}」→ {path}")


def main():
    ap = argparse.ArgumentParser(description="梦天语译写辅助")
    ap.add_argument("--root", help="档案根目录（含 language/）；默认用随 skill 打包的 archive/")
    ap.add_argument("--temp", help="新铸词列表所在目录或 .md 路径；默认规则见文件头")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("where").set_defaults(fn=cmd_where)
    p = sub.add_parser("lookup")
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--width", type=int, default=150)
    p.add_argument("--all", action="store_true", help="汉义查词时，连只在释义正文里提到的也列出")
    p.set_defaults(fn=cmd_lookup)
    p = sub.add_parser("check")
    p.add_argument("file", help="含梦天语转写的文件；- 表示 stdin")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("coin")
    p.add_argument("--form", required=True)
    p.add_argument("--slots", required=True, help="构成：复合写“素＋素”，新形逐槽写“起首＋韵核＋韵尾＋调”")
    p.add_argument("--gloss", required=True, help="义（简短）")
    p.add_argument("--kind", default="复合", choices=KINDS, help=" / ".join(KINDS))
    p.add_argument("--level", type=int, required=True, help="级(0-10)，由形算出")
    p.add_argument("--source", default="", help="首见篇目")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_coin)
    p = sub.add_parser("gap", help="登记缺词候选：词典里确实查不到的汉义")
    p.add_argument("--zh", required=True, help="汉义，如 霜")
    p.add_argument("--refers", required=True, help="所指与语境，如 地上凝结的白色冰晶（李白《静夜思》）")
    p.add_argument("--searched", default="", help="你查过哪些关键词")
    p.add_argument("--handled", required=True, help="当前怎么处理的，如 配复合 θə̄f-nə̄l（雪凝）/ 登记 ✧ / 译者替换（损失）")
    p.add_argument("--source", default="", help="首见篇目")
    p.set_defaults(fn=cmd_gap)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
