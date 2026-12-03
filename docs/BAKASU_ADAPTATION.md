# BakaSU 各机型适配结论

> 每条结论都标注了依据。凡是「实测」的都是本轮真的去核过源码/defconfig 的；
> 凡是「推断」的都不当事实用。

## 1. 为什么集成方式不是随便选的

BakaSU 的 `kernel/Kconfig` 里有两条硬约束（实测自 upstream `main`）：

```ini
config KSU_MANUAL_HOOK
    depends on KSU != m          # manual hook 不能与模块并存

config KSU_TRACEPOINT_HOOK
    default KSU_TRACEPOINT_HOOK  # 需要 GKI2 (5.10+)
```

于是每种内核的可行方式被唯一确定：

| 内核 | tracepoint | manual hook | `KSU=m` | 结论 |
|---|---|---|---|---|
| 5.10 (RK3588S) | ✅ | 也可 | ✅ | **LKM 或内联都行** |
| 4.14 (UD710) | ❌ | ✅ 但禁止 m | ❌ | **只能内联** |

`KSU=m` 的判定依据不是猜的：`KSU_MANUAL_HOOK` 显式写了 `depends on KSU != m`，
而 4.14 又没有 tracepoint，所以它没有任何可用的模块化 hook。

## 2. 机型 ↔ 分支 ↔ defconfig（全部实测存在）

以下每条都用 HTTP HEAD 核对过 `iflytek/Kernel_OpenSource` 的真实文件是否存在：

| 机型 | 分支 | 内核 | defconfig | 方式 | 核对 |
|---|---|---|---|---|---|
| su30pro | `android_12_kernel_RK3588S` | 5.10.66 | `rockchip_su30pro_defconfig` | LKM | ✅ 200 |
| ck10air | `android_9_kernel_UD710_T20` | 4.14.98 | `ud710_ck10air_defconfig` | 内联 | ✅ 200 |
| ctg30air | `android_9_kernel_UD710_T20` | 4.14.98 | `ud710_ctg30air_defconfig` | 内联 | ✅ 200 |
| sa30 | `android_9_kernel_UD710` | 4.14.98 | `sa30_defconfig` | 内联 | ✅ 200 |
| sa30pro | `android_9_kernel_UD710` | 4.14.98 | `sa30pro_defconfig` | 内联 | ✅ 200 |
| tx20 | `android_9_kernel_UD710` | 4.14.98 | `tx20_defconfig` | 内联 | ✅ 200 |
| t10 | `android_9_kernel_UD710_T10` | 4.14.98 | `defconfig` | 内联 | ✅ 200 |

> `rk3588s-generic` 用的是 `rockchip_defconfig`（Rockchip 通用，非讯飞定制），
> 仅作对照，不建议直接刷。

## 3. 内联时必须一起关掉的东西

4.14 走内联会把 KSU 编进内核本体，以下几项要显式处理，否则会半途而废：

```ini
CONFIG_KSU=y
CONFIG_KSU_MANUAL_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y
CONFIG_KSU_MULTI_MANAGER_SUPPORT=y
# SuSFS 官方只保 5.10+，老内核上关掉
# CONFIG_KSU_SUSFS is not set
```

`KSU_MANUAL_HOOK_AUTO_*` 三个 auto 选项的作用是让 KSU 自己挂 hook，
避免手改 `kernel/sys.c`、`fs/read_write.c`、`drivers/input/input.c`。
**但这三个 auto 选项本身依赖 manual hook**，所以顺序上必须先有 `KSU_MANUAL_HOOK=y`。

> 依据：`KSU_MANUAL_HOOK_AUTO_*` 在 Kconfig 里全部 `depends on KSU_MANUAL_HOOK`。

## 4. 4.14 的两个额外坑

### 4.1 `CONFIG_KPROBES` 未开启

UD710 的机型 defconfig 里实测是 `# CONFIG_KPROBES is not set`。
所以任何依赖 kprobe 的 hook 方案在 4.14 上都不成立，
manual hook 走的是直接改 syscall 表/结构体，不依赖 kprobe —— 这也是只能选它的原因。

### 4.2 `KALLSYMS_ALL`（已全部核对为 y）

逐个实测了 5 个 UD710 机型 defconfig，**全部是 `CONFIG_KALLSYMS_ALL=y`**：

| defconfig | KALLSYMS_ALL | KPROBES | MODULE_SIG_FORCE |
|---|---|---|---|
| `ud710_ck10air_defconfig` | y | not set | 无 |
| `ud710_ctg30air_defconfig` | y | not set | 无 |
| `sa30_defconfig` | y | not set | 无 |
| `sa30pro_defconfig` | y | not set | 无 |
| `tx20_defconfig` | y | not set | 无 |

这对 KSU 是好消息：它运行时靠 kallsyms 解析符号，`KALLSYMS_ALL=y` 是可用前提。
另外 `MODULE_SIG_FORCE` 都没开，意味着如果哪天 4.14 真能模块化，签名也不会拦。

**但仍建议刷前核对**：内核配置最终以真机为准，
`zcat /proc/config.gz | grep KALLSYMS` 对一下最稳（不同批次可能不同）。

## 5. UMS9620 (5.4) 的特殊情况

不在 `Kernel_OpenSource` 里，源码在独立仓库 `iflytek-leaking/tca-cycle-kernel`。

- 5.4 属 GKI1.0：tracepoint 要 5.10+，manual hook 又被 `!= m` 挡住 ⇒ 只能内联
- 该树 `f50_defconfig` 里有 `CONFIG_MODULE_SIG_FORCE=y`，自编译的 `kernelsu.ko`
  **不可能** insmod 到原厂 boot 上 —— 这进一步封死了 LKM
- 仓库里已有内联好 BakaSU 的成品：`boot-tca-kerbal-20261001-2335.img`
  （内核字符串实测含 `ReSukiSU`、`KernelSU`）

> 注意：这是**第三方内核**，不是 9620 出厂内核。用户反馈里那台
> `ums9620_ck10 / 5.4.210-android12-9` 跑的是原厂内核，不能假定它有 KSU。

## 6. 构建入口

```bash
# 看所有机型
python3 scripts/devices.py --list

# 单机型（推荐）
#   GitHub Actions → "Build KernelSU/BakaSU for iFlytek kernels"
#   device=ck10air  mode=auto  coverage=one
#   auto 会按上表自动选 LKM 或 inline

# 一个分支下全部机型
#   coverage=all
```

`mode=auto` 的决策依据写在 `scripts/devices.py` 的 `BRANCHES[*]["modes"]` 里，
workflow 的 `prepare` 步骤会读它，并在用户强行指定不支持的 mode 时**直接报错退出**
而不是默默产出一个刷不进的 Image。

## 7. 未验证项（诚实标注）

1. **全部机型都没有真机验证过** —— 没有 UD710 / RK3588S / UMS9620 设备。
2. **4.14 内联是否真能编过** 未实测：4.14 + 现代 GCC 的编译问题可能比 5.10 更多
   （5.10 那一轮已经踩了 10 类，见 `KERNEL_INTEGRATION.md`）。
3. **机型 ↔ defconfig 的对应** 是按命名与 SoC 推断的，源码树里没有官方映射表。
   最可靠的核对方式是读真机 `/proc/config.gz`。
4. **`KSU_MANUAL_HOOK_AUTO_*` 在 4.14 上是否可用** 未实测，Kconfig 只保证依赖成立。
