# GhostLock 的 RK3588S 适配

> CVE-2026-43499（IonStack）内核漏洞利用，用于在 **bootloader 锁定**的设备上拿临时 root。
> 本目录记录为讯飞 RK3588S（T30 Pro / SU30 Pro，Linux 5.10.66）适配的过程与产物。

## 1. 为什么 RK3588S 可行

| 前提 | RK3588S 情况 | 结论 |
|---|---|---|
| 内核 5.10 | `5.10.66` | ✅ 有 `R0rt1z2/GhostLock` 的 `5.10` 分支可参考 |
| `CONFIG_ASHMEM=y` | 已确认在 `rockchip_su30pro_defconfig` 里 | ✅ 漏洞必需 |
| `CONFIG_KALLSYMS_ALL=y` | 已确认 | ✅ 运行时可解析符号 |
| arm64 | `ARCH=arm64` | ⚠️ 官方 5.10 分支是 ARM32，需用 `4.14-arm64` 分支的代码结构 |

**重要**：`R0rt1z2/GhostLock` 的 `5.10` 分支是 **ARM32**（`common.h` 里 `#define __ARM 1`），
不能直接用于 RK3588S 的 arm64。适配基础应取 `4.14-arm64` 分支（arm64 代码路径），
把其中的 4.14 偏移换成 5.10 的。

## 2. 适配需要什么

GhostLock 需要为**每一个目标内核**提供两组数值：

### A. 符号偏移（可从符号表自动提取）

这些是内核符号相对**链接基址**的偏移：

```
ashmem_fops, ashmem_ioctl, ashmem_mmap, ashmem_open, ashmem_release,
random_misc_fops, ashmem_misc_fops,
configfs_read_file, configfs_write_bin_file, copy_splice_read, noop_llseek,
init_task, init_cred, init_uts_ns, empty_zero_page, root_task_group,
selinux_blob_sizes, selinux_enforcing, security_hook_heads,
kmalloc_caches, anon_pipe_buf_ops,
random_boot_id_data, sysctl_bootid, loggers, nfulnl_logger,
panic_scratch
```

**已提供自动提取工具**：`tools/gen_target.py` + `tools/gen_ghostlock_target.sh`

### B. 结构体偏移（必须从 DWARF 提取，无法自动算出）

由内核 `.config` 和编译器决定：

```
task_struct: pid/tgid/real_parent/atomic_flags/real_cred/cred/comm/tasks/seccomp
cred:        uid/securebits/caps/security/user
mm_struct:   总大小
pipe_buffer: 大小
file_operations: 各函数指针偏移
struct page: 大小与各字段
futex waiter: 各字段
```

**已提供默认值**：`ghostlock/defaults_5_10_arm64.h`
（取自标准 5.10 arm64 + SLUB + THREAD_INFO_IN_TASK，
**开了 KASAN/LOCKDEP/PSI 等选项时需要重新提取**）

提取方法：
```bash
pahole -C task_struct vmlinux
pahole -C cred vmlinux
pahole -C mm_struct vmlinux
pahole -C pipe_buffer vmlinux
pahole -C file_operations vmlinux
pahole -C page vmlinux
```

## 3. 已就绪的工具链

### 3.1 符号偏移自动生成

GitHub Actions 工作流 `build-kernelsu.yml` 已经内置这一步：
编译完内核后自动运行 `tools/gen_ghostlock_target.sh`，
把生成的 `target.h` 一起放进 artifact。

手动执行：
```bash
cd <kernel-source>
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
make -j$(nproc) Image.gz          # 生成 vmlinux
bash tools/gen_ghostlock_target.sh rk3588s 0xffffffc010000000
# → ghostlock/targets/rk3588s/target.h
```

链接基址 `0xffffffc010000000` 是 arm64 Linux 5.10 的标准值；
若内核改了 `CONFIG_PHYS_OFFSET` 或页表布局需要调整。

### 3.2 已生成的目标文件

`ghostlock/targets/rk3588s/target.h`（由上面的流程产出）

## 4. 装配到 GhostLock 源码

```bash
# 1. 取 arm64 代码基座
git clone --depth 1 -b 4.14-arm64 https://github.com/R0rt1z2/GhostLock.git gl
cd gl

# 2. 放入 RK3588S 的 target
mkdir -p src/targets/rk3588s
cp <本仓库>/ghostlock/defaults_5_10_arm64.h src/targets/rk3588s/
cp <本仓库>/ghostlock/targets/rk3588s/target.h src/targets/rk3588s/

# 3. 核对 registry.c 是否要用 target.h 的宏
#    （4.14-arm64 分支的 registry.c 是硬编码 profile 数组，
#      需要用 PROJECT=rk3588s 走 target.h 路径；见该分支 Makefile）

# 4. 构建
PROJECT=rk3588s ./makedist.sh
```

## 5. 已知风险与未验证项（诚实标注）

| 项 | 状态 | 说明 |
|---|---|---|
| 符号偏移提取 | 🔄 由 CI 生成 | 需等构建产物 |
| 结构体偏移 | ⚠️ 用默认值 | 未经 vmlinux DWARF 校验；若真机跑飞需要 `pahole` 重提 |
| 5.10 arm64 代码路径 | ❌ 未验证 | 官方没有 arm64+5.10 的组合分支，本适配是推导出来的 |
| 真机验证 | ❌ 无设备 | 没有 RK3588S 真机，无法实测触发成功率 |
| 触发稳定性 | ❓ 未知 | 该漏洞在不同内核配置下成功率差异很大，需实机调参（`IONSTACK_CORE` / `IONSTACK_DRAIN` 环境变量） |

## 6. 与「讯飞一键提权」的关系

两条独立路径：

| 路径 | 前提 | 得到什么 |
|---|---|---|
| **Magica**（现有一键提权） | SELinux Permissive | 残血 root（`CapEff=0x1c0`，无 CAP_SYS_ADMIN） |
| **GhostLock**（本目录） | 无，纯内核漏洞 | 完整 root（可 `setresuid(0)` 且带全部 caps） |

GhostLock 成功后，Magisk 的 `/debug_ramdisk` 挂载问题也会消失
（因为有了 `CAP_SYS_ADMIN`），magiskd 才能真正起来 —— 这是补上
「提权了却显示未安装」的**根本解法**。

## 7. 参考

- [R0rt1z2/GhostLock](https://github.com/R0rt1z2/GhostLock) —— arm64/ARM32 各内核版本实现
- [CyberMeowfia](https://github.com/NebuSec/CyberMeowfia) —— 原始 IonStack 漏洞利用
- [IonStackQuest3](https://github.com/F-19-F/IonStackQuest3) —— 5.10 首个公开移植
- CVE-2026-43499
