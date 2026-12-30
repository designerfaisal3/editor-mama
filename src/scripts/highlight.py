#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""highlight.py: find what matters in the talk. Which lines carry the reel, and which words in them deserve the colour.

  python3 scripts/highlight.py reels/x            # after cut.py apply: strongest lines and key words
  python3 scripts/highlight.py reels/x --raw      # before cutting: the strongest lines of the whole recording, so none is left out by mistake

It weighs meaning (numbers, money, strong words, names, questions, contrast, a call to act) together with the voice (louder, slower, a pause after it).
It can't understand the talk. You can: read its list, and overrule it wherever the meaning says something else.
"""
import re
from bre import *

S = lambda q: set(q.split())
STOP = S("""আমি আমরা আমার আমাকে আমাদের আপনি আপনারা আপনার আপনাকে আপনাদের তুমি তোমার তোমাকে তুই তোর সে তারা তার তাকে তাদের উনি ওনার এটা এটি এটার এটাকে এইটা ওটা সেটা সেটি সেটাই সেটার যেটা যেটি যা যারা যার যাদের যাকে এই ওই সেই যে যেই কে কী কি কোন কোনো কিছু কেউ
 এক একটা একটি একজন দুইটা এবং আর ও বা কিংবা অথবা তো তাই তাহলে যদি যখন তখন এখন এখানে সেখানে যেখানে আছে আছেন ছিল ছিলাম ছিলেন হয় হয়ে হলে হবে হচ্ছে হয়েছে হইছে হলো হতো নাই নেই করি করে করেন করছি করছে করছেন করতে করা করার করব করবো করবে করবেন করেছি করেছে করেছেন করলাম করলে করলেন করলো করেছিলাম
 দিয়ে দিয়া দেয় দেন দিন দেব দিব দিবে দেবে দিবেন দেবেন দিলে দিলাম দিছি দেওয়া নিয়ে নেয় নেন নিন নিব নিবে নেবে নিতে নেওয়া গিয়ে যায় যান যাব যাবে যেতে গেছে গেল যাওয়া আসে আসেন আসবে আসতে এসে থেকে থাকে থাকেন থাকবে থাকতে পারে পারি পারেন পারবে পারবেন পারব পারবো পারতে চাই চায় চান চাইলে
 বলে বলি বলেন বলছি বলব বলতে বললে জন্য জন্যে সাথে সঙ্গে মতো মত পর পরে আগে মধ্যে ভিতরে ভেতরে উপর উপরে কাছে দিকে পর্যন্ত হিসেবে হিসাবে মানে আসলে একটু অনেক খুব বেশ এমন এমনকি এরকম ওরকম সেরকম কেমন যেমন তেমন এভাবে সেভাবে যেভাবে আবার আরও আরো ই টা টি এর র কে তে না হ্যাঁ জি আচ্ছা ঠিক কিন্তু ভাই ভাইয়া সবাই সব দেখা দেখি দেখেন দেখুন দেখতে
 নিচে এরপর তারপর কখন কোথায় মাঝে দরকার লাগে লাগবে লাগছে ধরেন ধরুন হোক""")
POWER = S("""সবচেয়ে সেরা একদম পুরো পুরা মাত্র কখনো কখনোই কোনোদিন সহজ ফ্রি বিনামূল্যে নতুন প্রথম শেষ গোপন সিক্রেট ভুল সমস্যা সমাধান আসল সত্যি সত্য মিথ্যা অবাক দ্রুত তাড়াতাড়ি লাভ লস ক্ষতি টাকা আয় ইনকাম বিক্রি সেল অফার ছাড় ডিসকাউন্ট গ্যারান্টি সফল ব্যর্থ স্বপ্ন কষ্ট ভয় রাগ ভালোবাসা
 প্রফেশনাল প্রিমিয়াম পাওয়ারফুল রেজাল্ট এক্সপেরিয়েন্সড অভিজ্ঞ জরুরি সাবধান বন্ধ বদলে বদলা পরিবর্তন রেকর্ড ভাইরাল ভিউ অটোমেটিক অটো নিজে একাই অসম্ভব সম্ভব শক্তি শক্তিশালী ভয়ংকর মারাত্মক দারুণ অসাধারণ চমক বিশ্বাস প্রমাণ কারণ ফ্রিতে হারিয়ে হারাম হালাল মৃত্যু জীবন সময় মিস ধৈর্য""")
NUM = S("""দুই তিন চার পাঁচ ছয় সাত আট নয় দশ বিশ ত্রিশ তিরিশ চল্লিশ পঞ্চাশ ষাট সত্তর আশি নব্বই একশ একশো দুইশ পাঁচশ পাঁচশো হাজার লাখ লক্ষ কোটি শতভাগ অর্ধেক দ্বিগুণ তিনগুণ দশগুণ দুইটা তিনটা চারটা পাঁচটা দুটি তিনটি চারটি পাঁচটি প্রথমত দ্বিতীয়ত তৃতীয়ত""")
UNIT = S("""টাকা ডলার সেকেন্ড মিনিট ঘণ্টা ঘন্টা দিন সপ্তাহ মাস বছর পার্সেন্ট পারসেন্ট শতাংশ গুণ জন টা টি বার কেজি লিটার মিটার কিলোমিটার ভিউ ফলোয়ার ধাপ স্টেপ টিপস কারণ ভুল""")
ACT = S("কমেন্ট ফলো শেয়ার সেভ লাইক সাবস্ক্রাইব লিংক লিঙ্ক ইনবক্স মেসেজ অর্ডার কল হোয়াটসঅ্যাপ ডাউনলোড ভিজিট রেজিস্ট্রেশন")
ASK = S("কেন কীভাবে কিভাবে কবে কত কতটা কোনটা")
TURN = S("কিন্তু অথচ বরং তবে উল্টো বদলে নাকি")
VERB = re.compile(r"(ছি|ছে|ছেন|ছিল|ছিলাম|বেন|বে|বো|ব|লাম|লেন|লে|লো|তেছে|তেছি|িয়ে|তে|তাম|ানো|ায়|েন)$")
key = lambda q: re.sub(r"[^\u0980-\u09ffA-Za-z0-9%]", "", q)
def stem(k, words): return any(k == p or (len(p) > 2 and k.startswith(p) and len(k) - len(p) <= 4) for p in words)
def number(k): return bool(re.search(r"[0-9\u09e6-\u09ef]", k)) or k in NUM or any(k.startswith(n) and k[len(n):] in ("টা", "টি", "টার", "টির", "জন", "ই") for n in NUM)

def voice(wav, words):
    """how much each word is leaned on, against the words around it: loudness and length"""
    import wave
    w = wave.open(wav); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; db, ln = [], []
    for q in words:
        y = x[int(q["s"] * sr):int(q["e"] * sr)]; db.append(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-5) if len(y) > 200 else -60); ln.append((q["e"] - q["s"]) / max(2, len(key(q["w"]))))
    out = []
    for i in range(len(words)):
        a, b = max(0, i - 7), i + 8; d, l = np.array(db[a:b]), np.array(ln[a:b]); out.append(float(np.clip((db[i] - np.median(d)) / 4, -1.2, 1.5)) + float(np.clip((ln[i] / max(.02, np.median(l)) - 1), -.6, 1.2)))
    return out

def find(words, wav=None, share=.2):
    """lines with a score, the words that carry them, and which lines are the strong ones"""
    if not words: return [], []
    ks = [key(q["w"]) for q in words]; seen = {}; [seen.__setitem__(k, seen.get(k, 0) + 1) for k in ks]; v = voice(wav, words) if wav and os.path.exists(wav) else [0] * len(words); ws = []; used = {}
    for i, (q, k) in enumerate(zip(words, ks)):
        s, why = 0., ""; nx = ks[i + 1] if i + 1 < len(ks) else ""; pv = ks[i - 1] if i else ""
        if not k: ws.append((-9, "")); continue
        if number(k): s, why = 3, "number"
        elif stem(k, UNIT) and number(pv): s, why = 2.6, "number"
        elif stem(k, ACT): s, why = 2.2, "call to act"
        elif stem(k, POWER): s, why = 2.3, "strong word"
        elif re.search("[A-Za-z]", k): s, why = 2, "name"
        elif k in ASK: s, why = 1.2, "question"
        elif k in STOP: s = -4
        else: s = .9 if len(k) >= 4 else .4; s -= .9 if VERB.search(k) else 0; s += .7 if seen[k] > 1 else 0
        s += .55 * v[i] if s > 0 else 0; gap = words[i + 1]["s"] - q["e"] if i + 1 < len(words) else .5; s += .3 if gap > .18 and s > 0 else 0
        if s > 0: s -= .8 * min(2, used.get(k, 0)); used[k] = used.get(k, 0) + 1                        # the third "ভিডিও" is no longer news
        ws.append((s, why))
    lines, cur = [], []
    for i, q in enumerate(words):
        if cur and (re.search(r"[।?!]$", words[cur[-1]]["w"]) or q["s"] - words[cur[-1]]["e"] > .5 or q.get("piece") != words[cur[-1]].get("piece") and re.search(r"[।?!,]$", words[cur[-1]]["w"]) or len(cur) >= 14): lines.append(cur); cur = []
        cur.append(i)
    if cur: lines.append(cur)
    out = []
    for n, l in enumerate(lines):
        top = sorted((ws[i][0] for i in l), reverse=True)[:3]; tx = " ".join(words[i]["w"] for i in l); s = sum(x for x in top if x > 0) + (.8 if "?" in tx else 0) + (.7 if any(ks[i] in TURN for i in l) else 0) + (.6 if any(ks[i] == "না" for i in l) and len(l) > 2 else 0) + (.8 if n == 0 else 0) - (1.2 if len(l) < 3 else 0)
        out.append({"from": words[l[0]]["i"], "to": words[l[-1]]["i"], "s": words[l[0]]["s"], "e": words[l[-1]]["e"], "text": tx, "score": round(s, 1), "why": sorted({ws[i][1] for i in l if ws[i][1] and ws[i][0] > 1}), "idx": l})
    dur = words[-1]["e"] - words[0]["s"]; n = max(1, min(len(out), round(dur / 7) + 1)); strong = {id(q) for q in sorted(out, key=lambda q: -q["score"])[:n]}
    keys = set(); room = max(1, round(len(words) * share))
    for q in out: q["strong"] = id(q) in strong
    for q in sorted(out, key=lambda q: (not q["strong"], -q["score"])):                                # strong lines choose first: at least one word, at most three
        best = sorted((i for i in q["idx"] if ws[i][0] > (.2 if q["strong"] else 1.5)), key=lambda i: -ws[i][0])[:3 if q["strong"] else 1]
        for i in best:
            if len(keys) < room or q["strong"] and i == best[0]: keys.add(i)
    for i in sorted(keys):                                                                               # "২০ ডলার" and "৩ সেকেন্ড" belong together
        if number(ks[i]) and i + 1 < len(ks) and stem(ks[i + 1], UNIT): keys.add(i + 1)
        if stem(ks[i], UNIT) and i and number(ks[i - 1]): keys.add(i - 1)
    for q in out: q["key"] = [words[i]["i"] for i in q["idx"] if i in keys]; q["best"] = [words[i]["i"] for i in sorted(q["idx"], key=lambda i: -ws[i][0])[:3] if ws[i][0] > 0]; q.pop("idx")
    return out, sorted(words[i]["i"] for i in keys)

def show(lines):
    for q in lines: print(f"{'★' if q['strong'] else ' '} {q['score']:4.1f}  w{q['from']}-w{q['to']}  {q['text']}" + (f"   <- {', '.join(q['why'])}" if q["why"] else "") + (f"   key {q['key']}" if q["key"] else ""))

if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--raw", action="store_true"); a = a.parse_args()
    if a.raw: w, wav = jload(P(a.proj, "words.json"))["words"], P(a.proj, "voice.wav")
    else: w, wav = jload(P(a.proj, "cut.json"))["words"], P(a.proj, "voice_cut.wav")
    l, k = find(w, wav); show(l); print(f"\n{sum(q['strong'] for q in l)} strong lines of {len(l)}, {len(k)} key words of {len(w)} ({len(k) / max(1, len(w)):.0%})")
