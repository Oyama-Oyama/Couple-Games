#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 一键构建全部内容

项目里的内容分三套独立数据源，各自的生成入口不同：

  1. couple_quiz 题库   question_test/build_quiz_pipeline.py  → question_test/dist/*.json
                         question_test/export_to_app.py --install → app/.../content/<lang>/couple_quiz.json
  2. deck_closer 牌组    scripts/gen_closer_decks.py             → app/.../content/<lang>/decks.json (deck_closer)
  3. v21 静态牌语义修复   scripts/fix_semantic_defects.py         → app/.../content/<lang>/decks.json (其余 deck)

单独跑 build_quiz_pipeline.py 只会更新 dist/ 里的题库，不会同步到 app，
也不会碰 decks.json 里的牌组。本脚本把三条链路串起来，任何一步失败即停。

用法:
    python scripts/build_all.py                 # 全量构建 + 校验
    python scripts/build_all.py --skip-decks    # 只更新 couple_quiz 题库
    python scripts/build_all.py --skip-semfix   # 不做 v21 语义修复
    python scripts/build_all.py --dry-run       # 只打印将执行的命令，不写盘
    python scripts/build_all.py --target 2050 --min 2000
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
QUESTION_TEST = ROOT / "question_test"
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

# Content assets use "pt" for the app's pt-BR locale.
LANGS: Tuple[str, ...] = ("en", "es", "ja", "ko", "pt", "zh", "zh_tw")
QUIZ_LANGS = LANGS

# --- 校验规则：与 scripts/fix_semantic_defects.py / gen_v4_data.py 保持一致 ---
A_BAD: Dict[str, List[str]] = {
    "en": [r"What about your .+ makes this feel private", r"need .+ to slow down\?"],
    "zh": [r"^你的.+，是什么让此刻只属于我们", r"需要我的.+慢下来吗"],
    "zh_tw": [r"^你的.+，是什麼讓此刻只屬於我們", r"需要我的.+慢下來嗎"],
    "ja": [r"のどこが、この時間を二人だけのものにする", r"をゆっくりしてほしいとき"],
    "ko": [r"의 어떤 점이 이 순간을 우리만의", r"(을|를) 천천히 해줬으면 하는 걸"],
    "es": [r"Qué de tu .+ hace que esto sea solo nuestro", r"necesites tu .+ más despacio\?"],
    "pt": [r"O que no (seu|sua) .+ faz este momento", r"precisar do (seu|sua) .+ mais devagar\?"],
}
FACE_WORDS: Dict[str, List[str]] = {
    "en": ["eye contact", "face to face"], "zh": ["对视", "面对面"], "zh_tw": ["對視", "面對面"],
    "ja": ["視線", "向かい合"], "ko": ["시선", "마주"], "es": ["contacto visual", "cara a cara"],
    "pt": ["contato visual", "de frente"],
}
BACK_WORDS: Dict[str, List[str]] = {
    "en": ["nape", "hairline", "spine", "upper back"], "zh": ["发际线", "后背", "上背", "脊柱", "肩胛"],
    "zh_tw": ["髮際線", "後背", "上背", "脊柱", "肩胛"], "ja": ["うなじ", "生え際", "背骨", "肩甲骨"],
    "ko": ["뒷목", "헤어라인", "등줄기", "어깨뼈"], "es": ["nuca", "columna", "espalda"],
    "pt": ["nuca", "coluna", "costas"],
}
B_IDS: Set[str] = {
    "pl_v2_07", "sp_v21_t2d_004", "sp_v21_t2d_028", "ad_v21_t3d_004", "ad_v21_t3d_016",
    "ad_v21_t3d_028", "ad_v21_t3d_046", "ad_v21_t3d_052", "ad_v21_t3d_076", "ad_v21_t4d_003",
    "ad_v21_t4d_027", "ad_v21_t4d_043", "ad_v21_t4d_051", "ad_v21_t4d_059", "ad_v21_t4d_075",
    "ad_v21_t4t_019", "dm_v21_t3_010", "dm_v21_t4_013", "dm_v21_t4_021", "dm_v21_t4_029",
}
# v21 机翻病句：覆盖 6 个内容文件（不只 decks），修复后不应再出现。
V21_FILES = (
    "decks.json", "extreme_modes.json", "intimate_modes.json",
    "party_duel.json", "roleplay_scenarios.json", "scratch_cards.json",
)
V21_DEFECTS: Dict[str, List[str]] = {
    "zh": [r"用先用", r"沿着(极慢地|缓慢)气息", r"于到", r"专注用呼吸沿着",
           r"后专注(?!用|地|顺)", r"用(单手|双手)且",
           r"手背轻轻贴上我的脸颊，拇指摩挲着我的下唇"],
    "zh_tw": [r"用先用", r"沿著(極慢地|緩慢地)氣息", r"於到", r"專注用呼吸沿著",
              r"後專注(?!用|地|順)", r"用(單手|雙手)且",
              r"手背輕輕貼上我的臉頰，拇指摩挲著我的下唇"],
    "en": [r"soft kiss every trace clean"],
    # ja/ko/pt 的机翻腔特征
    "ja": [r"」と[^、。]{1,40}を組み合わ"],
    "ko": [r"\(으\)로", r"(?<!파)트너", r"(?<!머리)리맡", r"포근한"],
    "pt": [r"para (provoque|lamba|deixe|faça|morda|chupe|cubra) ",
           r"passe as costas dos dedos primeiro e depois a boca(?!,)",
           r"passe uma mão só com um olhar doce(?!,)"],
}
# 定冠词性别错配：阴性名词前误用阳性定冠词。
# 源头 gen_v4_data.correct_determiner() 会按槽位性别自动修正，
# 但任何绕过它直接写文本的改写脚本都会引入这类错误，必须独立校验。
# 注意：西语的物主代词 su/se 不随性别变化，只有不定冠词 un/una 需要变形，
# 所以 es 规则只查 un/una，不能查 su。
DET_GENDER: Dict[str, str] = {
    "pt": r"\bseu (clavícula|orelha|mão|têmpora|bochecha)\b",
    "es": r"\bun (clavícula|oreja|mão|têmpora|bochecha)\b",
}
APP_TAGS: Set[str] = {
    "deep_talk", "playful", "physical_light", "bite_lick",
    "clothing_dare", "restraint_light", "blindfold", "roleplay",
}


def log(step: str, msg: str) -> None:
    print(f"[{step}] {msg}", flush=True)


def run(cmd: List[str], cwd: Path, dry: bool) -> int:
    printable = " ".join(str(c) for c in cmd)
    if dry:
        log("dry-run", printable)
        return 0
    log("run", printable)
    proc = subprocess.run(cmd, cwd=str(cwd))
    return proc.returncode


def backup(path: Path, stamp: str) -> Path:
    if not path.is_file():
        return path
    dst = path.with_name(f"{path.name}.bak_build_{stamp}")
    shutil.copy2(path, dst)
    return dst


def backup_content(stamp: str, include_decks: bool = True) -> List[Path]:
    """给将要被写入的 app 资源做备份。"""
    made: List[Path] = []
    for lang in LANGS:
        names = ("decks.json", "couple_quiz.json") if include_decks else ("couple_quiz.json",)
        for name in names:
            p = CONTENT / lang / name
            if p.is_file():
                made.append(backup(p, stamp))
    return made


def check_quiz() -> Tuple[bool, List[str]]:
    """校验 couple_quiz.json：结构、选项、app 互动标签、p1 覆盖。"""
    errs: List[str] = []
    for lang in QUIZ_LANGS:
        p = CONTENT / lang / "couple_quiz.json"
        if not p.is_file():
            errs.append(f"{lang}: 缺少 couple_quiz.json")
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if list(data.keys()) != ["questions"]:
            errs.append(f"{lang}: 顶层结构应为 {{questions:[...]}}，实际 {list(data.keys())}")
            continue
        qs = data["questions"]
        if len(qs) < 1000:
            errs.append(f"{lang}: 题量 {len(qs)} < 1000")
        bad_fields = [q.get("id") for q in qs if set(q.keys()) != {"id", "tier", "tags", "prompt", "options"}]
        if bad_fields:
            errs.append(f"{lang}: {len(bad_fields)} 题字段不是精确 5 项，例：{bad_fields[:3]}")
        bad_opts = [q.get("id") for q in qs
                    if not isinstance(q.get("options"), list) or len(q["options"]) != 4
                    or len(set(q["options"])) != 4]
        if bad_opts:
            errs.append(f"{lang}: {len(bad_opts)} 题选项非 4 个独立值，例：{bad_opts[:3]}")
        no_tag = [q.get("id") for q in qs if not any(t in APP_TAGS for t in q.get("tags", []))]
        if no_tag:
            errs.append(f"{lang}: {len(no_tag)} 题无 app 互动标签，例：{no_tag[:3]}")
        ids = [q["id"] for q in qs]
        if len(ids) != len(set(ids)):
            errs.append(f"{lang}: ID 有重复")
    return (not errs), errs


def iter_texts(node):
    """递归产出所有字符串叶子。"""
    if isinstance(node, dict):
        for value in node.values():
            yield from iter_texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_texts(value)
    elif isinstance(node, str):
        yield node


def check_v21_defects() -> Tuple[bool, List[str]]:
    """校验 6 个内容文件里的 v21 机翻病句是否清零。"""
    errs: List[str] = []
    for lang, pats in V21_DEFECTS.items():
        for fname in V21_FILES:
            fpath = CONTENT / lang / fname
            if not fpath.is_file():
                continue
            data = json.loads(fpath.read_text(encoding="utf-8"))
            hits = [t for t in iter_texts(data) if any(re.search(p, t) for p in pats)]
            if hits:
                errs.append(f"{lang}/{fname}: v21 机翻病句 {len(hits)} 条，例：{hits[0][:60]}")
    return (not errs), errs


def check_decks() -> Tuple[bool, List[str]]:
    """校验 decks.json：A 类病句、B 类空间矛盾、结构、跨语言 ID 对齐。"""
    errs: List[str] = []
    base_ids: Set[str] | None = None
    for lang in LANGS:
        p = CONTENT / lang / "decks.json"
        if not p.is_file():
            errs.append(f"{lang}: 缺少 decks.json")
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        cards = [c for dk in data["decks"] for c in dk["cards"]]
        a_hits = [c["id"] for c in cards if any(re.search(pat, c["text"]) for pat in A_BAD[lang])]
        if a_hits:
            errs.append(f"{lang}: A 类抽象框架病句 {len(a_hits)} 条，例：{a_hits[:3]}")
        b_hits = [c["id"] for c in cards
                  if c["id"] in B_IDS
                  and any(w in c["text"] for w in FACE_WORDS[lang])
                  and any(w in c["text"] for w in BACK_WORDS[lang])]
        if b_hits:
            errs.append(f"{lang}: B 类空间矛盾 {len(b_hits)} 条，例：{b_hits[:3]}")
        bs = [c["id"] for c in cards if "\\" in c["text"]]
        if bs:
            errs.append(f"{lang}: 含反斜杠残留 {len(bs)} 条，例：{bs[:3]}")
        det_pat = DET_GENDER.get(lang)
        if det_pat:
            det = [c["id"] for c in cards if re.search(det_pat, c["text"])]
            if det:
                errs.append(f"{lang}: 定冠词性别错配 {len(det)} 条，例：{det[:3]}")
        empty = [c["id"] for c in cards if not c.get("text", "").strip()]
        if empty:
            errs.append(f"{lang}: 空文本 {len(empty)} 条")
        ids = {c["id"] for c in cards}
        if base_ids is None:
            base_ids = ids
        elif ids != base_ids:
            errs.append(f"{lang}: 跨语言 ID 不对齐，差异 {len(ids ^ base_ids)} 个")
    return (not errs), errs


def main() -> int:
    ap = argparse.ArgumentParser(description="VelvetCouples 一键构建全部内容")
    ap.add_argument("--target", type=int, default=2050, help="每语言题库目标量")
    ap.add_argument("--min", type=int, default=2000, help="每语言题库最低量")
    ap.add_argument("--skip-decks", action="store_true", help="跳过牌组重建与语义修复")
    ap.add_argument("--skip-semfix", action="store_true", help="跳过 v21 静态牌语义修复")
    ap.add_argument("--dry-run", action="store_true", help="只打印命令，不写盘")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log("info", f"项目根目录 {ROOT}")
    log("info", f"备份时间戳 {stamp}")

    # 0) 备份
    if not args.dry_run:
        made = backup_content(stamp, include_decks=not args.skip_decks)
        log("backup", f"已备份 {len(made)} 个 app 资源文件")

    # 1) 生成题库（dist）
    rc = run(
        [sys.executable, "build_quiz_pipeline.py",
         "--target", str(args.target), "--min", str(args.min), "--out", "dist"],
        QUESTION_TEST, args.dry_run,
    )
    if rc != 0:
        log("fail", "build_quiz_pipeline.py 失败，中止")
        return rc

    # 2) 转 app 格式并写入
    rc = run(
        [sys.executable, "export_to_app.py", "--dist", "dist", "--out", "app_ready", "--install",
         "--assets-content", str(CONTENT)],
        QUESTION_TEST, args.dry_run,
    )
    if rc != 0:
        log("fail", "export_to_app.py 失败，中止")
        return rc

    # 3) 重建 deck_closer（模板源头已固化语义修复）
    if not args.skip_decks:
        rc = run([sys.executable, "gen_closer_decks.py"], SCRIPTS, args.dry_run)
        if rc != 0:
            log("fail", "gen_closer_decks.py 失败，中止")
            return rc

        # 4) 修正 v21 静态牌（无生成脚本，需定点改写；幂等）
        if not args.skip_semfix:
            rc = run([sys.executable, "fix_semantic_defects.py"], SCRIPTS, args.dry_run)
            if rc != 0:
                log("fail", "fix_semantic_defects.py 失败，中止")
                return rc
            # 4b) 修正 v21 机翻病句（中文/繁中/英文；幂等）
            rc = run([sys.executable, "fix_v21_defects.py"], SCRIPTS, args.dry_run)
            if rc != 0:
                log("fail", "fix_v21_defects.py 失败，中止")
                return rc
            # 4c) 修正 ja/ko/pt 的 v21 机翻腔（幂等）
            rc = run([sys.executable, "fix_v21_tone.py"], SCRIPTS, args.dry_run)
            if rc != 0:
                log("fail", "fix_v21_tone.py 失败，中止")
                return rc
            # 4d) 修正葡语蕾丝语义（幂等；当前生成集已无法语）
            rc = run([sys.executable, "fix_fr_pt_lace.py"], SCRIPTS, args.dry_run)
            if rc != 0:
                log("fail", "fix_fr_pt_lace.py 失败，中止")
                return rc

    if args.dry_run:
        log("info", "dry-run 结束，未写盘")
        return 0

    # 5) 全量校验
    quiz_ok, quiz_errs = check_quiz()
    decks_ok, decks_errs = (True, []) if args.skip_decks else check_decks()
    v21_ok, v21_errs = (True, []) if args.skip_decks else check_v21_defects()

    log("check", f"couple_quiz 校验：{'PASS' if quiz_ok else 'FAIL'}")
    for e in quiz_errs[:15]:
        log("  !", e)
    if not args.skip_decks:
        log("check", f"decks 校验：{'PASS' if decks_ok else 'FAIL'}")
        for e in decks_errs[:15]:
            log("  !", e)
        log("check", f"v21 病句校验：{'PASS' if v21_ok else 'FAIL'}")
        for e in v21_errs[:15]:
            log("  !", e)

    # 6) 汇总
    report = {
        "built_at": stamp,
        "quiz_target": args.target,
        "quiz_min": args.min,
        "quiz_ok": quiz_ok,
        "decks_ok": decks_ok,
        "v21_ok": v21_ok,
        "quiz_counts": {},
        "deck_counts": {},
        "errors": quiz_errs + decks_errs + v21_errs,
    }
    for lang in QUIZ_LANGS:
        p = CONTENT / lang / "couple_quiz.json"
        if p.is_file():
            report["quiz_counts"][lang] = len(json.loads(p.read_text(encoding="utf-8"))["questions"])
    for lang in LANGS:
        p = CONTENT / lang / "decks.json"
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            report["deck_counts"][lang] = sum(len(dk["cards"]) for dk in data["decks"])

    out = QUESTION_TEST / "dist" / "build_all_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    log("done", f"报告写入 {out}")
    log("done", f"题库 {report['quiz_counts']}")
    if not args.skip_decks:
        log("done", f"牌组 {report['deck_counts']}")

    return 0 if (quiz_ok and decks_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
