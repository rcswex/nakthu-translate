#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""梦天语转写 ⇄ ASCII 辅助写法（非官方，仅供打不出附加符的纯文本信道与工具内部用）。

官方转写仍是带调符的国际音标写法；本工具只是它的无损替身：
    ə→y  ʔ→q  θ→th  ʃ→sh  ŋ→ng  ɣ→gh  p' t' k'→pp tt kk
    长音 V:→VV    调 1–6→音节末数字 1–6    叫喊调→7    零调不写数字
    …→...    «»→<< >>    两边留空的 —→--
用法：
    python nakthu_ascii.py enc "nāk-nəm hāh ʔəʔ t'ás tə̄m."
    python nakthu_ascii.py dec "nak1-nym hah1 qyq ttas3 tym1."
    python nakthu_ascii.py selftest <词典.md>      # 对词典全部词头做往返校验
"""
import re
import sys
import unicodedata

TONE_OF = {"̄": 1, "̀": 2, "́": 3, "̉": 4, "̃": 5, "̣": 6, "̂": 7}
MARK_OF = {v: k for k, v in TONE_OF.items()}
VOWELS = "aeiouə"
ENC = [("p'", "pp"), ("t'", "tt"), ("k'", "kk"), ("θ", "th"), ("ʃ", "sh"), ("ŋ", "ng"), ("ɣ", "gh"), ("ʔ", "q"), ("ə", "y")]
DEC = [("pp", "p'"), ("tt", "t'"), ("kk", "k'"), ("th", "θ"), ("sh", "ʃ"), ("ng", "ŋ"), ("gh", "ɣ"), ("q", "ʔ"), ("y", "ə")]
SYL = re.compile(r"[A-Za-zəŋʃθɣʔ'ʼ:̀-ͯ]+")
ASYL = re.compile(r"[A-Za-z']+[1-7]?")
OPEN = {"a": 6, "o": 5, "e": 4, "ə": 3, "i": 2, "u": 1}  # 调符落在开口度最大的元音上


def _split(syl):
    tone, seg = 0, ""
    for ch in unicodedata.normalize("NFD", syl).replace("ʼ", "'"):
        if ch in TONE_OF:
            tone = TONE_OF[ch]
        else:
            seg += ch
    return seg, tone


def enc_syllable(syl):
    seg, tone = _split(syl)
    cap = seg[:1].isupper()
    seg = re.sub(r"([aeiouə]):", r"\1\1", seg.lower())
    for a, b in ENC:
        seg = seg.replace(a, b)
    if cap:
        seg = seg[0].upper() + seg[1:]
    return seg + (str(tone) if tone else "")


def dec_syllable(a):
    m = re.match(r"^(.*?)([1-7]?)$", a)
    body, tone = m.group(1), int(m.group(2) or 0)
    cap = body[:1].isupper()
    body, out, i = body.lower(), "", 0
    while i < len(body):
        for x, y in DEC:
            if body.startswith(x, i):
                out += y
                i += len(x)
                break
        else:
            out += body[i]
            i += 1
    out = re.sub(r"([aeiouə])\1", r"\1:", out)
    if tone:
        idx = [k for k, ch in enumerate(out) if ch in VOWELS]
        if idx:
            k = max(idx, key=lambda j: (OPEN[out[j]], -j))
            out = out[: k + 1] + MARK_OF[tone] + out[k + 1:]
    if cap:
        out = out[0].upper() + out[1:]
    return unicodedata.normalize("NFC", out)


def enc(text):
    text = unicodedata.normalize("NFD", text)
    text = text.replace("…", "...").replace("«", "<<").replace("»", ">>").replace(" — ", " -- ")
    return SYL.sub(lambda m: enc_syllable(m.group(0)), text)


def dec(text):
    text = ASYL.sub(lambda m: dec_syllable(m.group(0)), text)
    return text.replace("...", "…").replace("<<", "«").replace(">>", "»").replace(" -- ", " — ")


def selftest(path):
    ok = bad = 0
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^\*\*(.+?)\*\*", line)
        if not m or re.search(r"[一-鿿]", m.group(1)):
            continue
        for syl in re.split(r"[-\s!?….«»]+", m.group(1)):
            if not syl or not re.search("[aeiouə]", unicodedata.normalize("NFD", syl).lower()):
                continue
            if _split(dec_syllable(enc_syllable(syl))) == _split(syl):
                ok += 1
            else:
                bad += 1
                print("往返不符:", syl, enc_syllable(syl), dec_syllable(enc_syllable(syl)))
    print(f"音节 {ok + bad}，往返相符 {ok}，不符 {bad}")
    return bad == 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) >= 3 and sys.argv[1] == "enc":
        print(enc(" ".join(sys.argv[2:])))
    elif len(sys.argv) >= 3 and sys.argv[1] == "dec":
        print(dec(" ".join(sys.argv[2:])))
    elif len(sys.argv) == 3 and sys.argv[1] == "selftest":
        sys.exit(0 if selftest(sys.argv[2]) else 1)
    else:
        print(__doc__)
