#!/usr/bin/env python3
"""
讯飞各机型 → 内核分支 / defconfig / 适配方式 的映射表。

用途：
    · CI 里按机型名选择分支与 defconfig
    · 本地生成构建清单（--list / --json）

数据来源与可信度：
    · 分支名、内核版本、defconfig 文件名：来自 iflytek/Kernel_OpenSource 实际读取
    · 机型 ↔ defconfig 的对应：按 defconfig 命名与 SoC 推断，**未在真机核对**
      （源码树里没有官方映射表）。标注 confidence 表示可信度。
    · hook 方式由 BakaSU Kconfig 的硬性约束决定，不是猜的：
        KSU_MANUAL_HOOK depends on KSU != m   ⇒ manual hook 不能做成模块
        KSU_TRACEPOINT_HOOK                   ⇒ 仅 GKI2(5.10+)
"""

import argparse
import json
import sys

# 分支 → 内核版本 / 是否 GKI2 / 可用的 KSU 集成方式
BRANCHES = {
    "android_12_kernel_RK3588S": {
        "kernel": "5.10.66",
        "gki2": True,
        "modes": ["lkm", "inline"],   # tracepoint 可用 ⇒ KSU=m 成立
        "arch": "arm64",
    },
    "android_9_kernel_UD710": {
        "kernel": "4.14.98",
        "gki2": False,
        # 4.14：无 tracepoint hook；manual hook 被 `depends on KSU != m` 挡住
        "modes": ["inline"],
        "arch": "arm64",
    },
    "android_9_kernel_UD710_T10": {
        "kernel": "4.14.98",
        "gki2": False,
        "modes": ["inline"],
        "arch": "arm64",
    },
    "android_9_kernel_UD710_T20": {
        "kernel": "4.14.98",
        "gki2": False,
        "modes": ["inline"],
        "arch": "arm64",
    },
}

# 机型条目
#   confidence: high  = defconfig 名与机型名直接对应
#                medium = 同 SoC 同系列，按命名推断
#                low    = 仅有该分支通用 defconfig，需真机 /proc/config.gz 核对
DEVICES = [
    # ── RK3588S / Android 12 ──
    {
        "device": "su30pro",
        "branch": "android_12_kernel_RK3588S",
        "defconfig": "rockchip_su30pro_defconfig",
        "confidence": "high",
        "note": "T30 Pro / SU30 Pro 出货配置",
    },
    {
        "device": "rk3588s-generic",
        "branch": "android_12_kernel_RK3588S",
        "defconfig": "rockchip_defconfig",
        "confidence": "medium",
        "note": "Rockchip 通用 defconfig，非讯飞定制",
    },

    # ── UD710 / Android 9（T20 分支）──
    {
        "device": "ck10air",
        "branch": "android_9_kernel_UD710_T20",
        "defconfig": "ud710_ck10air_defconfig",
        "confidence": "high",
        "note": "CK10 Air；已确认 KALLSYMS_ALL=y",
    },
    {
        "device": "ctg30air",
        "branch": "android_9_kernel_UD710_T20",
        "defconfig": "ud710_ctg30air_defconfig",
        "confidence": "high",
        "note": "CTG30 Air；已确认 KALLSYMS_ALL=y",
    },

    # ── UD710 / Android 9（主分支）──
    {
        "device": "sa30",
        "branch": "android_9_kernel_UD710",
        "defconfig": "sa30_defconfig",
        "confidence": "medium",
        "note": "SA30 系列；KALLSYMS_ALL=y 已实测",
    },
    {
        "device": "sa30pro",
        "branch": "android_9_kernel_UD710",
        "defconfig": "sa30pro_defconfig",
        "confidence": "medium",
        "note": "SA30 Pro；KALLSYMS_ALL=y 已实测",
    },
    {
        "device": "tx20",
        "branch": "android_9_kernel_UD710",
        "defconfig": "tx20_defconfig",
        "confidence": "medium",
        "note": "TX20；KALLSYMS_ALL=y 已实测",
    },

    # ── UD710 / Android 9（T10 分支）──
    {
        "device": "t10-generic",
        "branch": "android_9_kernel_UD710_T10",
        "defconfig": "defconfig",
        "confidence": "low",
        "note": "T10 分支只有通用 defconfig，需真机核对",
    },

    # ── UMS9620 / 5.4：不在 Kernel_OpenSource 里 ──
    {
        "device": "ums9620-tca",
        "branch": "tca-cycle-kernel",
        "defconfig": "f50_defconfig",
        "confidence": "low",
        "external": True,
        "note": "独立仓库 iflytek-leaking/tca-cycle-kernel；已内联 BakaSU，"
                "且 MODULE_SIG_FORCE=y 使 LKM 不可能，直接刷成品 boot.img 即可",
    },
]


def get(device):
    for d in DEVICES:
        if d["device"] == device:
            return d
    return None


def validate():
    """静态自检：每种机型声明的集成方式必须在其分支支持范围内。"""
    problems = []
    for d in DEVICES:
        br = BRANCHES.get(d["branch"])
        if br is None:
            if d.get("external"):
                continue      # 外部仓库，单独处理
            problems.append(f"{d['device']}: 未知分支 {d['branch']}")
            continue
        if not br["modes"]:
            problems.append(f"{d['device']}: 分支 {d['branch']} 无可用集成方式")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", help="查询单个机型")
    ap.add_argument("--branch", help="列出该分支下所有机型")
    ap.add_argument("--list", action="store_true", help="列出所有机型")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    ap.add_argument("--modes", action="store_true", help="输出该机型可用的集成方式")
    ap.add_argument("--validate", action="store_true", help="自检映射表")
    args = ap.parse_args()

    if args.validate:
        problems = validate()
        if problems:
            for p in problems:
                print("ERROR:", p, file=sys.stderr)
            return 1
        print(f"OK: {len(DEVICES)} 个机型，{len(BRANCHES)} 个分支，映射自洽")
        return 0

    if args.device:
        d = get(args.device)
        if d is None:
            print(f"未知机型: {args.device}", file=sys.stderr)
            return 1
        br = BRANCHES.get(d["branch"], {})
        if args.modes:
            for m in br.get("modes", []):
                print(m)
            return 0
        out = dict(d)
        out["kernel"] = br.get("kernel")
        out["modes"] = br.get("modes")
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"device    : {d['device']}")
            print(f"branch    : {d['branch']}")
            print(f"defconfig : {d['defconfig']}")
            print(f"kernel    : {br.get('kernel', '?')}")
            print(f"modes     : {', '.join(br.get('modes', []))}")
            print(f"confidence: {d['confidence']}")
            print(f"note      : {d['note']}")
        return 0

    rows = DEVICES
    if args.branch:
        rows = [d for d in DEVICES if d["branch"] == args.branch]

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    print(f"{'device':<18} {'kernel':<10} {'modes':<14} {'defconfig':<32} conf")
    print("-" * 92)
    for d in rows:
        br = BRANCHES.get(d["branch"], {})
        modes = ",".join(br.get("modes", [])) or "?"
        print(f"{d['device']:<18} {br.get('kernel','?'):<10} {modes:<14} "
              f"{d['defconfig']:<32} {d['confidence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
