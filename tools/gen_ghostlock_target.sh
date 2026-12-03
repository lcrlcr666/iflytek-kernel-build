#!/bin/bash
# 从已构建的 vmlinux 提取 GhostLock 需要的符号偏移，生成 target.h
#
# 用法（在 kernel 源码根目录执行）:
#   bash tools/gen_ghostlock_target.sh <name> <link-base> [out]
#
#   name       target 名，如 rk3588s
#   link-base  内核链接基址，arm64 Linux 5.10 通常是 0xffffffc010000000
#   out        输出路径，默认 ghostlock/targets/<name>/target.h
#
# 依赖: llvm-nm 或 nm、python3
set -e

NAME="${1:?需要 target 名}"
LINK_BASE="${2:?需要链接基址，如 0xffffffc010000000}"
OUT="${3:-ghostlock/targets/$NAME/target.h}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# 找 vmlinux
VMLINUX=""
for p in vmlinux arch/arm64/boot/vmlinux vmlinux.o; do
    [ -f "$p" ] && VMLINUX="$p" && break
done
if [ -z "$VMLINUX" ]; then
    echo "错误: 找不到 vmlinux。先编译内核（make Image 会顺带生成 vmlinux）" >&2
    exit 1
fi
echo "vmlinux: $VMLINUX ($(du -h "$VMLINUX" | cut -f1))"

# 找 nm
NM=""
for c in llvm-nm nm llvm-nm-19 llvm-nm-18; do
    if command -v "$c" >/dev/null 2>&1; then NM="$c"; break; fi
done
if [ -z "$NM" ]; then
    # NDK 里找
    for d in "$ANDROID_NDK_HOME" "$ANDROID_NDK_ROOT" \
             "$HOME/android-ndk-cache/android-ndk-r29"; do
        if [ -n "$d" ] && [ -x "$d/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-nm" ]; then
            NM="$d/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-nm"
            break
        fi
    done
fi
if [ -z "$NM" ]; then
    echo "错误: 找不到 nm/llvm-nm" >&2
    exit 1
fi
echo "nm: $NM"

mkdir -p "$(dirname "$OUT")"

# 导出符号表供 python 解析
SYMTAB=$(mktemp)
trap 'rm -f "$SYMTAB"' EXIT
"$NM" --defined-only "$VMLINUX" > "$SYMTAB" 2>/dev/null || \
    "$NM" "$VMLINUX" > "$SYMTAB"
echo "符号数: $(wc -l < "$SYMTAB")"

python3 "$REPO_ROOT/tools/gen_target.py" \
    --sysmap "$SYMTAB" \
    --name "$NAME" \
    --link-base "$LINK_BASE" \
    -o "$OUT" || RC=$?

# gen_target.py 返回 2 表示有缺失字段，仍会生成文件
RC=${RC:-0}
if [ "$RC" = "2" ]; then
    echo "警告: 部分字段缺失（见上），已生成带 MISSING 标记的 $OUT" >&2
fi

echo "=== 生成结果 ==="
head -20 "$OUT"
echo "..."
grep -c '^#define' "$OUT" | xargs echo "define 数量:"
grep 'MISSING' "$OUT" || echo "无缺失字段"

exit 0
