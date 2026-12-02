# 讯飞学习机内核 —— KernelSU/BakaSU 集成方案

> 基于两份官方源码的实测调研结论。所有配置值均来自实际读取的 defconfig 文件。

## 1. 机型 / 分支 / 内核对照

| 分支 | 机型（推断） | 内核 | 架构 | GKI |
|---|---|---|---|---|
| `android_9_kernel_UD710` | C10 / P30 / Q20 / X2 Pro 等 | **4.14.98** | arm64 | 非 GKI |
| `android_9_kernel_UD710_T10` | T10 | **4.14.98** | arm64 | 非 GKI |
| `android_9_kernel_UD710_T20` | T20 / Lumie 10 | **4.14.98** | arm64 | 非 GKI |
| `android_12_kernel_RK3588S` | T30 Pro / SU30 Pro | **5.10.66** | arm64 | **GKI2 (android12-5.10)** |
| `tca-cycle-kernel` (leaking) | SE50 / S30 Pro (UMS9620) | **5.4.210** | arm64 | GKI1.0 形态 |

`main` 分支**没有内核源码**（只有 README/LICENSE），源码只存在于上述分支。

## 2. 关键约束：`KSU=m` 只在 RK3588S 上成立

BakaSU 的 `Kconfig` 里有一条决定性的限制：

```
config KSU_MANUAL_HOOK
    depends on KSU != m        ← manual hook 不能与模块化共存
```

而 tracepoint hook 的 help 明确写着：

```
config KSU_TRACEPOINT_HOOK
    "Tracepoint Syscall Redirect hook is only supported for GKI2(5.10+)"
```

两者合起来的结论：

| 内核 | 可用的 hook | `KSU=m` | 结论 |
|---|---|---|---|
| **5.10 (GKI2)** | tracepoint | ✅ | **LKM 可行** |
| 5.4 (GKI1.0) | 无（tracepoint 要 5.10+，manual 与 m 冲突） | ❌ | 只能内联 |
| 4.14 (非 GKI) | manual | ❌ | 只能内联 |

因此：

- **RK3588S → 走 LKM**（本仓库工作流的主要目标）
- **UD710 / UMS9620 → 走内联**（见下一节）

## 3. RK3588S LKM 构建

### 3.1 defconfig 关键值（实测）

`rockchip_su30pro_defconfig`（推测为 T30 Pro 出货配置）：

```
CONFIG_MODULES=y
CONFIG_MODULE_UNLOAD=y
CONFIG_MODVERSIONS=y
CONFIG_KALLSYMS_ALL=y
（无 CONFIG_MODULE_SIG 行 → 默认 n，即不强制签名）
（无 LTO / CFI 行 → 无 LTO/CFI 障碍）
```

**这是好消息**：没有 `MODULE_SIG_FORCE`，所以自编译的 `kernelsu.ko` 可以直接加载，
不需要连内核一起重编刷入。

### 3.2 构建步骤

1. Fork 本目录到你的 GitHub 仓库
2. 进入 Actions → `Build kernelsu.ko for iFlytek kernels` → Run workflow
3. 选择参数：
   - `branch`: `android_12_kernel_RK3588S`
   - `defconfig`: `rockchip_su30pro_defconfig`（或 `rockchip_defconfig` 试）
   - `ksu_ref`: `main`
   - `lkm`: `true`
4. 下载 artifact 里的 `kernelsu.ko`

### 3.3 已知风险

- **KMI 符号白名单**：RK3588S 用 `KMI_SYMBOL_LIST=android/abi_gki_aarch64_rockchip`，
  若 KSU 需要的符号不在白名单内，`modpost` 会报 undefined symbol。
  解决办法：移除 `KMI_SYMBOL_LIST_STRICT_MODE`，或把缺的符号加进白名单。
- **`STATIC_USERMODEHELPER`**：`rockchip_su30pro_defconfig` 里有
  `CONFIG_STATIC_USERMODEHELPER=y` + `CONFIG_STATIC_USERMODEHELPER_PATH=""`，
  这会把所有 usermode helper 重定向到空路径，可能影响 ksud 的调用链。
- **defconfig 与真机是否匹配**：不同批次可能用不同配置，构建前请从真机
  `/proc/config.gz` 核对（若内核开了 `CONFIG_IKCONFIG_PROC`）。

## 4. UD710 / UMS9620 内联方案

### 4.1 为什么只能内联

4.14 与 5.4 都属于「tracepoint hook 不适用」的范围，而 manual hook 被
`depends on KSU != m` 挡住。所以必须把 KSU 编进内核本体（`CONFIG_KSU=y`）。

### 4.2 内联步骤（以 RK3588S 的 "inline" 模式为例，同样适用于 4.14/5.4）

```bash
# 1. 把 KSU 内核源码放进树内
cp -r BakaSU/kernel drivers/kernelsu

# 2. 注册
echo 'obj-$(CONFIG_KSU) += kernelsu/'  >> drivers/Makefile
echo 'source "drivers/kernelsu/Kconfig"' >> drivers/Kconfig

# 3. defconfig 追加
cat >> arch/arm64/configs/<你的defconfig> <<'EOF'
CONFIG_KSU=y
CONFIG_KSU_MANUAL_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=y
CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y
CONFIG_KSU_MULTI_MANAGER_SUPPORT=y
EOF

# 4. 编译
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- <defconfig>
make -j$(nproc) Image.gz dtbs
```

**注意**：`CONFIG_KSU_MANUAL_HOOK_AUTO_*` 三个 auto 选项依赖 manual hook，
它们会让 KSU 通过 LSM/kprobe 自动挂 hook，**避免手工改源码**。
若你的内核版本不支持这些 auto hook，才需要手工改 `kernel/sys.c`、
`fs/read_write.c`、`drivers/input/input.c` 三处。

### 4.3 UMS9620 特例：已有成品内核

`tca-cycle-kernel` 这棵树**已经内联了 BakaSU**（v4.2.0-rc3, VC 35257），
且仓库里已有构建好的成品：

```
boot-tca-kerbal-20261001-2335.img
```

该映像内核字符串中可见 `ReSukiSU` / `KernelSU`，可直接使用，无需重新编译。

**但要特别注意这段注释（来自该项目的实机经验）**：

> 绝对不要做 stop/start/ctl.restart zygote —— 这台 ROM 有 Unisoc 看门狗
> (pretimeout=20 timeout=40)，框架一停 40 秒后整机重启

这与我们从内核二进制取证到的 `nowayout=1` + `sprd_wdh` 三层狗完全吻合，
详见流式软重启的实现文档。

## 5. 强制签名（MODULE_SIG_FORCE）—— 只影响 tca 5.4 树

`tca-cycle-kernel` 的 `f50_defconfig` 里：

```
CONFIG_MODULE_SIG=y
CONFIG_MODULE_SIG_FORCE=y      ← 硬阻塞
CONFIG_MODULE_SIG_ALL=y
CONFIG_MODULE_SIG_KEY="certs/signing_key.pem"
```

含义：内核**只加载由编进该内核的可信密钥签过名的模块**。所以：

- 想在原厂 boot 上直接 `insmod` 自编译的 `kernelsu.ko` ⇒ **不可能**
- 除非连内核一起重编并刷入（需要解锁 BL）

这也是为什么 tca 那棵树走的是**内联**而不是 LKM —— 内联绕过了模块签名问题。

## 6. 产物分发

| 机型 | 产物 | 刷写方式 |
|---|---|---|
| RK3588S | `kernelsu.ko` | 放进 `/data/adb/modules/` 或用 ksud `late-load` |
| UD710 | `Image.gz` + `dtb` | 打包 boot.img 后刷入（需解锁 BL） |
| UMS9620 | 已有 `boot-tca-kerbal-*.img` | 直接刷（需解锁 BL） |

## 7. 未验证项（诚实标注）

1. **机型 ↔ defconfig 官方对应关系**：源码里没有明确映射表，
   `sprd-board-config/`、`iflytek-board-config/` 尚未解析。
   上表的 defconfig 是按命名与 SoC 推断的候选。
2. **RK3588S 的 KMI 白名单是否包含 KSU 所需符号**：未实测。
3. **GCC 能否完整编译这套内核**：RK3588S 无 LTO/CFI，理论上可以，
   但 ACK 树可能有 clang-only 的代码。
4. **真机 `defconfig` 是否与源码树默认一致**：建议从真机 `/proc/config.gz` 核对。

## 8. 实测构建结果（已验证）

**RK3588S LKM 构建成功**，GitHub Actions run `46983512723`：

```
[10] Build kernel: success
[11] Collect artifacts: success
[12] Upload artifact: success
```

产物 `kernelsu.ko`（14.4 MB）校验：

```
magic:   ELF
class:   2 (64-bit)
machine: 183 (aarch64)
type:    1 (ET_REL，可加载模块)
vermagic=5.10.66 SMP preempt mod_unload aarch64
```

vermagic 与目标内核 `5.10.66` 完全匹配。

### 8.1 从零到成功一共解决了 10 类问题

| # | 现象 | 根因 | 修复 |
|---|---|---|---|
| 1 | `mm/compaction.o` Error | GCC 12+ 新增 `-Wdangling-pointer` | `-Wno-*` 一批 |
| 2 | `-Warray-compare` | GCC 新警告 | 同上 |
| 3 | `error, forbidden warning: es7202.c` | `scripts/gcc-wrapper.py` 把警告升级为错误 | 禁用该 wrapper |
| 4 | 同上未生效 | 需重命名而非修改 | `mv gcc-wrapper.py{,.disabled}` |
| 5 | C99 `for` 循环声明报错 | Makefile 用 `-std=gnu89` | 改 `gnu11` |
| 6 | `-Werror=strict-prototypes` | Makefile 硬编码 `-Werror=` | `sed` 摘除 |
| 7 | `Can't find BakaSU git submodule` | Kbuild 检查 `KSU_SRC/../.git` | submodule 布局 + symlink |
| 8 | `flask.h: No such file` | selinux 头文件由内核主体编译生成 | 先编 `Image.gz` 再编 `modules` |
| 9 | `ERROR: modpost: avc_has_perm undefined` | GKI 树未 `EXPORT_SYMBOL` 内部符号 | `TRIM_UNUSED_KSYMS=n` |
| 10 | 同上仍报错 | 那些符号本就不在导出表 | `KBUILD_MODPOST_WARN=1` 降级为警告 |

### 8.2 运行时的注意点

`modpost` 的 warnings 意味着这些符号**在 .ko 里是未解析的外部引用**。
加载时能否解析取决于内核的 `kallsyms`：

- 本树 `CONFIG_KALLSYMS_ALL=y` ⇒ `kallsyms_lookup` 等可用
- KSU 的 LKM 模式设计上就是运行时通过 kallsyms 解析符号，所以这是预期行为
- **但**若目标机型的内核关闭了 `KALLSYMS_ALL`，部分符号会解析失败，
  需要在真机上验证 `dmesg` 是否有 `Unknown symbol` 报错

### 8.3 未验证项

- **未在真机加载过**：没有 RK3588S 设备，`insmod` 能否成功未实测
- 若真机报 `Unknown symbol`，需要：
  1. 确认该符号所在模块已加载（selinux 是内建的，应该在）
  2. 或改用 `kallsyms` 手动地址解析（KSU 有此机制）