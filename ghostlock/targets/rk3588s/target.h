/* 自动生成 —— 不要手工编辑
 * 来源: System.map=/tmp/tmp.eRQ8ySXnZp
 * 链接基址: 0xffffffc010000000
 * 生成工具: tools/gen_target.py
 */
#ifndef TARGET_H
#define TARGET_H

#define KIMAGE_TEXT_BASE_DEFAULT 0xffffffc010000000ULL

/* arm64 4-level 页表的标准地址空间布局（与内核版本无关） */
#define P0_PAGE_OFFSET 0xffffff8000000000ULL
#define P0_PHYS_OFFSET 0x40000000ULL
#define P0_KERNEL_PHYS_LOAD 0x40080000ULL
#define KERNELSNITCH_IDENTITY_START 0xffffff8000000000ULL
#define KERNELSNITCH_IDENTITY_END 0xffffff9000000000ULL
#define DIRECT_MAP_BASE 0xffffff8000000000ULL
#define DIRECT_MAP_END 0xFFFFFFC000000000ULL
#define VMEMMAP_START 0xFFFFFFFEFFE00000ULL

/* 从符号表提取的偏移 */
#define RANDOM_MISC_FOPS_OFF 0x136f420ULL  /* misc_fops */
#define ASHMEM_MISC_FOPS_OFF 0x21db8d0ULL  /* ashmem_misc */
#define ASHMEM_FOPS_OFF 0x148e200ULL  /* ashmem_fops */
#define ASHMEM_IOCTL_OFF 0xdb1a30ULL  /* ashmem_ioctl */
#define ASHMEM_COMPAT_IOCTL_OFF 0xdb1a30ULL  /* ashmem_ioctl */
#define ASHMEM_MMAP_OFF 0xdb1320ULL  /* ashmem_mmap */
#define ASHMEM_OPEN_OFF 0xdb1030ULL  /* ashmem_open */
#define ASHMEM_RELEASE_OFF 0xdb1280ULL  /* ashmem_release */
#define ASHMEM_SHOW_FDINFO_OFF 0xdb0d74ULL  /* ashmem_show_fdinfo */
#define ASHMEM_READ_ITER_OFF 0xdb0ec4ULL  /* ashmem_read_iter */
#define CONFIGFS_READ_FILE_OFF 0x337b40ULL  /* configfs_read_file */
#define CONFIGFS_WRITE_BIN_FILE_OFF 0x337810ULL  /* configfs_write_bin_file */
#define COPY_SPLICE_READ_OFF 0x2a9930ULL  /* generic_file_splice_read */
#define NOOP_LLSEEK_OFF 0x262554ULL  /* noop_llseek */
#define INIT_CRED_OFF 0x1e86658ULL  /* init_cred */
#define INIT_TASK_OFF 0x1e78000ULL  /* init_task */
#define INIT_UTS_NS_OFF 0x1e77de8ULL  /* init_uts_ns */
#define EMPTY_ZERO_PAGE_OFF 0x2284000ULL  /* empty_zero_page */
#define ROOT_TASK_GROUP_OFF 0x2289040ULL  /* root_task_group */
#define SELINUX_BLOB_SIZES_OFF 0x1972bd8ULL  /* selinux_blob_sizes */
#define SELINUX_ENFORCING_OFF 0x2331f58ULL  /* selinux_state+0x0 */
#define SECURITY_HOOK_HEADS_OFF 0x1972548ULL  /* security_hook_heads */
#define KMALLOC_CACHES_OFF 0x1972048ULL  /* kmalloc_caches */
#define ANON_PIPE_BUF_OPS_OFF 0x12d8fc0ULL  /* anon_pipe_buf_ops */
#define SLIDE_RANDOM_BOOT_ID_DATA_OFF 0x2109108ULL  /* random_table */
#define SLIDE_SYSCTL_BOOTID_OFF 0x2443298ULL  /* sysctl_bootid */
#define SLIDE_LOGGERS_0_1_OFF 0x1e6e2d8ULL  /* loggers */
#define SLIDE_NFULNL_LOGGER_OFF 0x1e6e3b0ULL  /* nfulnl_logger */
#define PANIC_SCRATCH_OFF 0x2286300ULL  /* ghostlock_scratch */

#define SLIDE_INIT_TASK_OFF 0x1e78000ULL  /* = INIT_TASK_OFF */
#define SLIDE_ROOT_TASK_GROUP_OFF 0x2289040ULL  /* = ROOT_TASK_GROUP_OFF */

/* 以下是结构体偏移，取决于内核 .config 与编译器，
 * 需从同一份 vmlinux 用 pahole 提取（见 tools/gen_struct.py）。
 * 若未提供，使用 5.10 arm64 GKI 的常见值。 */
#include "defaults_5_10_arm64.h"

#endif
