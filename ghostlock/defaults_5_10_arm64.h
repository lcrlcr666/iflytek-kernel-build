/* 5.10 arm64 默认结构体偏移
 *
 * 这些值与符号偏移不同：它们由内核 .config 和编译器决定，
 * 无法从符号表得到，必须用 pahole 从 vmlinux 的 DWARF 里提取。
 *
 * 下面的数值取自 Linux 5.10 arm64（CONFIG_SLUB, CONFIG_THREAD_INFO_IN_TASK,
 * 64-bit, 无 KASAN）的标准布局。如果你的内核开了这些以外的选项
 * （如 CONFIG_SCHED_CORE / CONFIG_PSI / CONFIG_LOCKDEP），需要重新提取。
 *
 * 提取方法（需要带 DWARF 的 vmlinux）：
 *   pahole -C task_struct vmlinux
 *   pahole -C cred vmlinux
 *   pahole -C mm_struct vmlinux
 *   pahole -C pipe_buffer vmlinux
 *   pahole -C file_operations vmlinux
 *   pahole -C page vmlinux
 */
#ifndef DEFAULTS_5_10_ARM64_H
#define DEFAULTS_5_10_ARM64_H

/* ── mm_struct ── */
#ifndef MM_STRUCT_SZ
#define MM_STRUCT_SZ 0x3c0
#endif
#ifndef MM_ORDER
#define MM_ORDER 3
#endif
#ifndef PIPE_OBJS_PER_SLAB
#define PIPE_OBJS_PER_SLAB 32
#endif

/* ── 页内布局（由 GhostLock 自己分配的内存页，不是内核结构体）── */
#ifndef LOCK_OFF
#define LOCK_OFF 0x1000
#endif
#ifndef FOPS_OFF
#define FOPS_OFF 0x2000
#endif
#ifndef W0_OFF
#define W0_OFF 0x2400
#endif
#ifndef FAKE_TASK_OFF
#define FAKE_TASK_OFF 0x3000
#endif

/* ── futex waiter ── */
#ifndef WAITER_TREE_ENTRY_OFF
#define WAITER_TREE_ENTRY_OFF 0x00
#endif
#ifndef WAITER_PI_TREE_ENTRY_OFF
#define WAITER_PI_TREE_ENTRY_OFF 0x18
#endif
#ifndef WAITER_TASK_OFF
#define WAITER_TASK_OFF 0x30
#endif
#ifndef WAITER_LOCK_OFF
#define WAITER_LOCK_OFF 0x38
#endif
#ifndef WAITER_PRIO_OFF
#define WAITER_PRIO_OFF 0x40
#endif
#ifndef WAITER_DEADLINE_OFF
#define WAITER_DEADLINE_OFF 0x48
#endif

#ifndef FAKE_WAITER_PI_TREE_ENTRY_OFF
#define FAKE_WAITER_PI_TREE_ENTRY_OFF WAITER_PI_TREE_ENTRY_OFF
#endif
#ifndef FAKE_WAITER_TASK_OFF
#define FAKE_WAITER_TASK_OFF WAITER_TASK_OFF
#endif
#ifndef FAKE_WAITER_LOCK_OFF
#define FAKE_WAITER_LOCK_OFF WAITER_LOCK_OFF
#endif
#ifndef FAKE_WAITER_DEADLINE_OFF
#define FAKE_WAITER_DEADLINE_OFF WAITER_DEADLINE_OFF
#endif

/* ── task_struct（5.10 arm64, THREAD_INFO_IN_TASK）── */
#ifndef FAKE_TASK_USAGE_OFF
#define FAKE_TASK_USAGE_OFF 0x40
#endif
#ifndef FAKE_TASK_PRIO_OFF
#define FAKE_TASK_PRIO_OFF 0x84
#endif
#ifndef FAKE_TASK_NORMAL_PRIO_OFF
#define FAKE_TASK_NORMAL_PRIO_OFF 0x8c
#endif
#ifndef FAKE_TASK_TASK_GROUP_OFF
#define FAKE_TASK_TASK_GROUP_OFF 0x310
#endif
#ifndef FAKE_TASK_PI_LOCK_OFF
#define FAKE_TASK_PI_LOCK_OFF 0x864
#endif
#ifndef FAKE_TASK_PI_WAITERS_OFF
#define FAKE_TASK_PI_WAITERS_OFF 0x878
#endif
#ifndef FAKE_TASK_PI_TOP_TASK_OFF
#define FAKE_TASK_PI_TOP_TASK_OFF 0x888
#endif
#ifndef FAKE_TASK_PI_BLOCKED_ON_OFF
#define FAKE_TASK_PI_BLOCKED_ON_OFF 0x890
#endif

/* ── configfs buffer ── */
#ifndef CFG_PAGE_OFF
#define CFG_PAGE_OFF 16
#endif
#ifndef CFG_NEEDS_READ_FILL_OFF
#define CFG_NEEDS_READ_FILL_OFF 80
#endif
#ifndef CFG_BIN_BUFFER_OFF
#define CFG_BIN_BUFFER_OFF 88
#endif
#ifndef CFG_BIN_BUFFER_SIZE_OFF
#define CFG_BIN_BUFFER_SIZE_OFF 96
#endif
#ifndef CFG_CB_MAX_SIZE_OFF
#define CFG_CB_MAX_SIZE_OFF 100
#endif

/* ── task_struct 字段 ── */
#ifndef TASK_PID_OFF
#define TASK_PID_OFF 0x5C0
#endif
#ifndef TASK_TGID_OFF
#define TASK_TGID_OFF 0x5C4
#endif
#ifndef TASK_REAL_PARENT_OFF
#define TASK_REAL_PARENT_OFF 0x5D0
#endif
#ifndef TASK_ATOMIC_FLAGS_OFF
#define TASK_ATOMIC_FLAGS_OFF 0x588
#endif
#ifndef TASK_REAL_CRED_OFF
#define TASK_REAL_CRED_OFF 0x770
#endif
#ifndef TASK_CRED_OFF
#define TASK_CRED_OFF 0x778
#endif
#ifndef TASK_COMM_OFF
#define TASK_COMM_OFF 0x788
#endif
#ifndef TASK_TASKS_OFF
#define TASK_TASKS_OFF 0x4C0
#endif
#ifndef TASK_THREAD_INFO_FLAGS_OFF
#define TASK_THREAD_INFO_FLAGS_OFF 0x00
#endif
#ifndef TASK_SECCOMP_OFF
#define TASK_SECCOMP_OFF 0x840
#endif

/* ── cred ── */
#ifndef CRED_UID_OFF
#define CRED_UID_OFF 0x4
#endif
#ifndef CRED_SECUREBITS_OFF
#define CRED_SECUREBITS_OFF 0x24
#endif
#ifndef CRED_CAPS_OFF
#define CRED_CAPS_OFF 0x28
#endif
#ifndef CRED_SECURITY_OFF
#define CRED_SECURITY_OFF 0x78
#endif
#ifndef CRED_USER_OFF
#define CRED_USER_OFF 0x80
#endif

/* ── selinux cred blob ── */
#ifndef SELINUX_CRED_BLOB_OFF
#define SELINUX_CRED_BLOB_OFF 0
#endif
#ifndef SELINUX_CRED_OSID_OFF
#define SELINUX_CRED_OSID_OFF 0
#endif
#ifndef SELINUX_CRED_SID_OFF
#define SELINUX_CRED_SID_OFF 4
#endif

/* ── seccomp ── */
#ifndef SECCOMP_MODE_OFF
#define SECCOMP_MODE_OFF 0x00
#endif
#ifndef SECCOMP_FILTER_COUNT_OFF
#define SECCOMP_FILTER_COUNT_OFF 0x04
#endif
#ifndef SECCOMP_FILTER_OFF
#define SECCOMP_FILTER_OFF 0x08
#endif
#ifndef TIF_SECCOMP_BIT
#define TIF_SECCOMP_BIT 11
#endif
#ifndef PFA_NO_NEW_PRIVS_BIT
#define PFA_NO_NEW_PRIVS_BIT 0
#endif

/* ── struct page ── */
#ifndef STRUCT_PAGE_SIZE
#define STRUCT_PAGE_SIZE 0x40
#endif
#ifndef STRUCT_PAGE_COMPOUND_HEAD_OFF
#define STRUCT_PAGE_COMPOUND_HEAD_OFF 0x08
#endif
#ifndef STRUCT_SLAB_CACHE_OFF
#define STRUCT_SLAB_CACHE_OFF 0x18
#endif
#ifndef STRUCT_PAGE_TYPE_OFF
#define STRUCT_PAGE_TYPE_OFF 0x30
#endif

/* ── pipe_buffer ── */
#ifndef PIPE_BUFFER_SIZE
#define PIPE_BUFFER_SIZE 0x28
#endif
#ifndef PIPE_BUFFER_SLOTS
#define PIPE_BUFFER_SLOTS 32
#endif
#ifndef PIPE_BUF_FLAG_CAN_MERGE
#define PIPE_BUF_FLAG_CAN_MERGE 0x10
#endif

/* ── file_operations ── */
#ifndef FOPS_OWNER_OFF
#define FOPS_OWNER_OFF 0x00
#endif
#ifndef FOPS_LLSEEK_OFF
#define FOPS_LLSEEK_OFF 0x08
#endif
#ifndef FOPS_READ_OFF
#define FOPS_READ_OFF 0x10
#endif
#ifndef FOPS_WRITE_OFF
#define FOPS_WRITE_OFF 0x18
#endif
#ifndef FOPS_READ_ITER_OFF
#define FOPS_READ_ITER_OFF 0x20
#endif
#ifndef FOPS_WRITE_ITER_OFF
#define FOPS_WRITE_ITER_OFF 0x28
#endif
#ifndef FOPS_IOCTL_OFF
#define FOPS_IOCTL_OFF 0x50
#endif
#ifndef FOPS_COMPAT_IOCTL_OFF
#define FOPS_COMPAT_IOCTL_OFF 0x58
#endif
#ifndef FOPS_MMAP_OFF
#define FOPS_MMAP_OFF 0x60
#endif
#ifndef FOPS_OPEN_OFF
#define FOPS_OPEN_OFF 0x70
#endif
#ifndef FOPS_RELEASE_OFF
#define FOPS_RELEASE_OFF 0x80
#endif
#ifndef FOPS_SPLICE_READ_OFF
#define FOPS_SPLICE_READ_OFF 0xc8
#endif
#ifndef FOPS_SHOW_FDINFO_OFF
#define FOPS_SHOW_FDINFO_OFF 0xe0
#endif

/* ── 打戳方式 ── */
#ifndef STAMP_VIA_SELECT
#define STAMP_VIA_SELECT 1
#endif
#ifndef STAMP_NFDS
#define STAMP_NFDS 320
#endif
#ifndef STAMP_WAITER_OFF
#define STAMP_WAITER_OFF 0x30
#endif

#endif /* DEFAULTS_5_10_ARM64_H */
