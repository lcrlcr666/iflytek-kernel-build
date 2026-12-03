#!/usr/bin/env python3
"""
从 vmlinux / System.map / kallsyms 提取 GhostLock 所需的符号偏移，
生成 src/targets/<name>/target.h。

用法:
    # 从 vmlinux(ELF, 带符号) 提取  —— 最可靠
    python3 tools/gen_target.py --vmlinux vmlinux --name rk3588s \
        --link-base 0xffffffc010000000 -o src/targets/rk3588s/target.h

    # 从 System.map 提取
    python3 tools/gen_target.py --sysmap System.map --name rk3588s \
        --link-base 0xffffffc010000000 -o src/targets/rk3588s/target.h

    # 从设备上的 /proc/kallsyms 提取（需要 root，且地址未清零）
    adb shell 'cat /proc/kallsyms' > kallsyms.txt
    python3 tools/gen_target.py --kallsyms kallsyms.txt --name rk3588s \
        --link-base 0xffffffc010000000 -o src/targets/rk3588s/target.h

说明:
    offsets 是相对内核链接基址(KIMAGE_TEXT_BASE)的偏移。
    GhostLock 运行时用 getkerneltextstart() 得到实际 KASLR 基址,
    再算 slide = 实际基址 - KIMAGE_TEXT_BASE, 所以这里只存相对偏移。
"""

import argparse
import re
import sys

# 需要的符号清单：target.h 里的字段名 -> 内核符号名（可能有多个候选）
SYMBOLS = {
    "RANDOM_MISC_FOPS_OFF":        ["random_misc_fops"],
    "ASHMEM_MISC_FOPS_OFF":        ["ashmem_misc_fops"],
    "ASHMEM_FOPS_OFF":             ["ashmem_fops"],
    "ASHMEM_IOCTL_OFF":            ["ashmem_ioctl"],
    "ASHMEM_COMPAT_IOCTL_OFF":     ["ashmem_compat_ioctl"],
    "ASHMEM_MMAP_OFF":             ["ashmem_mmap"],
    "ASHMEM_OPEN_OFF":             ["ashmem_open"],
    "ASHMEM_RELEASE_OFF":          ["ashmem_release"],
    "ASHMEM_SHOW_FDINFO_OFF":      ["ashmem_show_fdinfo"],
    "ASHMEM_READ_ITER_OFF":        ["ashmem_read_iter"],
    "CONFIGFS_READ_FILE_OFF":      ["configfs_read_file"],
    "CONFIGFS_WRITE_BIN_FILE_OFF": ["configfs_write_bin_file"],
    "COPY_SPLICE_READ_OFF":        ["copy_splice_read"],
    "NOOP_LLSEEK_OFF":             ["noop_llseek"],

    "INIT_CRED_OFF":               ["init_cred"],
    "INIT_TASK_OFF":               ["init_task"],
    "INIT_UTS_NS_OFF":             ["init_uts_ns"],
    "EMPTY_ZERO_PAGE_OFF":         ["empty_zero_page"],
    "ROOT_TASK_GROUP_OFF":         ["root_task_group"],
    "SELINUX_BLOB_SIZES_OFF":      ["selinux_blob_sizes"],
    "SELINUX_ENFORCING_OFF":       ["selinux_enforcing"],
    "SECURITY_HOOK_HEADS_OFF":     ["security_hook_heads"],
    "KMALLOC_CACHES_OFF":          ["kmalloc_caches"],
    "ANON_PIPE_BUF_OPS_OFF":       ["anon_pipe_buf_ops"],

    "SLIDE_RANDOM_BOOT_ID_DATA_OFF": ["random_boot_id_data", "boot_id_data"],
    "SLIDE_SYSCTL_BOOTID_OFF":       ["sysctl_bootid"],
    "SLIDE_LOGGERS_0_1_OFF":         ["loggers"],
    "SLIDE_NFULNL_LOGGER_OFF":       ["nfulnl_logger"],

    "PANIC_SCRATCH_OFF":           ["panic_scratch"],
}


def parse_sysmap(text):
    """System.map / kallsyms 格式:  addr type name"""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([0-9a-fA-F]+)\s+([A-Za-z])\s+(\S+)$", line)
        if not m:
            continue
        addr = int(m.group(1), 16)
        name = m.group(3)
        # kallsyms 在非特权下地址为 0，检测并警告
        if addr == 0:
            continue
        out.setdefault(name, addr)
    return out


def parse_vmlinux(path):
    """从 ELF 符号表提取 (需要 objdump/nm)"""
    import subprocess
    out = {}
    for tool, args in (("nm", ["-C", "--defined-only"]),):
        try:
            p = subprocess.run([tool] + args + [path],
                               capture_output=True, text=True, check=False)
        except FileNotFoundError:
            continue
        if p.returncode != 0:
            continue
        for line in p.stdout.splitlines():
            parts = line.split()
            if len(parts) < 3:
                continue
            try:
                addr = int(parts[0], 16)
            except ValueError:
                continue
            if addr == 0:
                continue
            out.setdefault(parts[2], addr)
    return out


def resolve(symtab, candidates):
    for c in candidates:
        if c in symtab:
            return symtab[c], c
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmlinux")
    ap.add_argument("--sysmap")
    ap.add_argument("--kallsyms")
    ap.add_argument("--name", required=True)
    ap.add_argument("--link-base", required=True,
                    help="内核链接基址，如 0xffffffc010000000")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    symtab = {}
    src_kind = ""

    if args.vmlinux:
        symtab = parse_vmlinux(args.vmlinux)
        src_kind = f"vmlinux={args.vmlinux}"
    elif args.sysmap:
        symtab = parse_sysmap(open(args.sysmap, encoding="utf-8", errors="replace").read())
        src_kind = f"System.map={args.sysmap}"
    elif args.kallsyms:
        symtab = parse_sysmap(open(args.kallsyms, encoding="utf-8", errors="replace").read())
        src_kind = f"kallsyms={args.kallsyms}"
    else:
        ap.error("需要 --vmlinux 或 --sysmap 或 --kallsyms")

    if not symtab:
        print("错误: 没有解析到任何符号（地址可能被 kptr_restrict 清零）", file=sys.stderr)
        return 1

    link_base = int(args.link_base, 16)

    # init_task 作为 sanity check：它必须在链接基址之后
    it, _ = resolve(symtab, SYMBOLS["INIT_TASK_OFF"])
    if it is not None and it < link_base:
        print(f"警告: init_task={it:#x} < link_base={link_base:#x}，"
              f"link-base 可能选错了", file=sys.stderr)

    lines = []
    missing = []
    values = {}

    for field, cands in SYMBOLS.items():
        addr, name = resolve(symtab, cands)
        if addr is None:
            missing.append((field, cands))
            continue
        off = addr - link_base
        if off < 0:
            print(f"警告: {name} 偏移为负 ({off:#x})，跳过", file=sys.stderr)
            missing.append((field, cands))
            continue
        values[field] = (off, name)

    # 派生量
    if "INIT_TASK_OFF" in values:
        values["SLIDE_INIT_TASK_OFF"] = (values["INIT_TASK_OFF"][0], "= INIT_TASK_OFF")
    if "ROOT_TASK_GROUP_OFF" in values:
        values["SLIDE_ROOT_TASK_GROUP_OFF"] = (values["ROOT_TASK_GROUP_OFF"][0],
                                               "= ROOT_TASK_GROUP_OFF")

    out = []
    out.append("/* 自动生成 —— 不要手工编辑")
    out.append(f" * 来源: {src_kind}")
    out.append(f" * 链接基址: {link_base:#x}")
    out.append(f" * 生成工具: tools/gen_target.py")
    out.append(" */")
    out.append("#ifndef TARGET_H")
    out.append("#define TARGET_H")
    out.append("")
    out.append(f"#define KIMAGE_TEXT_BASE_DEFAULT {link_base:#x}ULL")
    out.append("")
    out.append("/* arm64 4-level 页表的标准地址空间布局（与内核版本无关） */")
    out.append("#define P0_PAGE_OFFSET 0xffffff8000000000ULL")
    out.append("#define P0_PHYS_OFFSET 0x40000000ULL")
    out.append("#define P0_KERNEL_PHYS_LOAD 0x40080000ULL")
    out.append("#define KERNELSNITCH_IDENTITY_START 0xffffff8000000000ULL")
    out.append("#define KERNELSNITCH_IDENTITY_END 0xffffff9000000000ULL")
    out.append("#define DIRECT_MAP_BASE 0xffffff8000000000ULL")
    out.append("#define DIRECT_MAP_END 0xFFFFFFC000000000ULL")
    out.append("#define VMEMMAP_START 0xFFFFFFFEFFE00000ULL")
    out.append("")
    out.append("/* 从符号表提取的偏移 */")
    for field in SYMBOLS:
        if field in values:
            off, name = values[field]
            out.append(f"#define {field} {off:#x}ULL  /* {name} */")
        else:
            out.append(f"/* MISSING: {field} */")
    out.append("")
    for field in ("SLIDE_INIT_TASK_OFF", "SLIDE_ROOT_TASK_GROUP_OFF"):
        if field in values:
            off, note = values[field]
            out.append(f"#define {field} {off:#x}ULL  /* {note} */")
    out.append("")
    out.append("/* 以下是结构体偏移，取决于内核 .config 与编译器，")
    out.append(" * 需从同一份 vmlinux 用 pahole 提取（见 tools/gen_struct.py）。")
    out.append(" * 若未提供，使用 5.10 arm64 GKI 的常见值。 */")
    out.append('#include "defaults_5_10_arm64.h"')
    out.append("")
    out.append("#endif")
    out.append("")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(out))

    print(f"已写入 {args.output}")
    print(f"  解析到 {len(symtab)} 个符号，匹配 {len(values)} 个字段")
    if missing:
        print(f"  缺失 {len(missing)} 个字段:")
        for field, cands in missing:
            print(f"    {field}  (候选: {', '.join(cands)})")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
