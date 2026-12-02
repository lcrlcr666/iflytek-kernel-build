# iFlytek Kernel Builds — KernelSU / BakaSU

为讯飞学习机内核构建 KernelSU 系 root 组件。

## 快速开始

1. Fork 本仓库
2. Actions → **Build kernelsu.ko for iFlytek kernels** → Run workflow
3. 选参数后运行，从 artifact 下载产物

## 支持矩阵

| 分支 | 内核 | 方案 | 说明 |
|---|---|---|---|
| `android_12_kernel_RK3588S` | 5.10.66 (GKI2) | ✅ **LKM** (`KSU=m`) | 唯一支持模块化的分支 |
| `android_9_kernel_UD710`(_T10/_T20) | 4.14.98 | ⚠️ 内联 (`KSU=y`) | 4.14 无 tracepoint hook |
| `tca-cycle-kernel` (UMS9620) | 5.4.210 | ⚠️ 内联 | 已有成品内核可直接用 |

## 为什么只有 RK3588S 能编成模块

BakaSU 的 Kconfig：

```
config KSU_MANUAL_HOOK
    depends on KSU != m          # manual hook 不能与模块共存
config KSU_TRACEPOINT_HOOK
    # 只支持 GKI2(5.10+)
```

- 5.10 有 tracepoint hook → `KSU=m` 成立
- 5.4 / 4.14 只剩 manual hook，但它禁止 `m` → 只能内联

详见 [docs/KERNEL_INTEGRATION.md](docs/KERNEL_INTEGRATION.md)。

## 相关项目

- [BakaSU](https://github.com/Baka-SU/BakaSU)（原 ReSukiSU）
- [iflytek/Kernel_OpenSource](https://github.com/iflytek/Kernel_OpenSource)
- [iflytek-leaking/tca-cycle-kernel](https://github.com/iflytek-leaking/tca-cycle-kernel)

## 许可

构建脚本 MIT；BakaSU 内核部分 GPL-2.0；讯飞内核源码遵循其各自许可。
