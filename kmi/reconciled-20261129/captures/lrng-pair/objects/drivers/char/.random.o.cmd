savedcmd_drivers/char/random.o := clang -Wp,-MMD,drivers/char/.random.o.d -nostdinc -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include -I./arch/arm64/include/generated -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include -I./include -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi -I./arch/arm64/include/generated/uapi -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi -I./include/generated/uapi -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler-version.h -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kconfig.h -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler_types.h -D__KERNEL__ --target=aarch64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -mlittle-endian -DKASAN_SHADOW_SCALE_SHIFT= -fmacro-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/= -Werror -std=gnu11 -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -mgeneral-regs-only -DCONFIG_CC_HAS_K_CONSTRAINT=1 -Wno-psabi -fasynchronous-unwind-tables -mbranch-protection=pac-ret -Wa,-march=armv8.5-a -DARM64_ASM_ARCH='"armv8.5-a"' -ffixed-x18 -DKASAN_SHADOW_SCALE_SHIFT= -fno-delete-null-pointer-checks -O2 -fvectorize -funroll-loops -mllvm -polly -mllvm -polly-run-inliner -mllvm -polly-ast-use-context -mllvm -polly-detect-keep-going -mllvm -polly-invariant-load-hoisting -mllvm -polly-vectorizer=stripmine -mllvm -polly-loopfusion-greedy=1 -mllvm -polly-reschedule=1 -mllvm -polly-postopts=1 -mllvm -polly-num-threads=0 -mllvm -polly-omp-backend=LLVM -mllvm -polly-scheduling=dynamic -mllvm -polly-scheduling-chunksize=1 -fstack-protector-strong -fno-omit-frame-pointer -fno-optimize-sibling-calls -ftrivial-auto-var-init=zero -fno-stack-clash-protection -fno-lto -flto=thin -fsplit-lto-unit -fvisibility=default -fsanitize=kcfi -falign-functions=4 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=return-type -Werror=strict-prototypes -Wno-format-security -Wno-trigraphs -Wno-frame-address -Wno-address-of-packed-member -Wframe-larger-than=2048 -Wno-gnu -Wno-unused-but-set-variable -Wno-unused-const-variable -Wvla -Wno-pointer-sign -Wcast-function-type -Wimplicit-fallthrough -Werror=date-time -Werror=incompatible-pointer-types -Wenum-conversion -Wno-unused-but-set-variable -Wno-unused-const-variable -Wno-format-overflow -Wno-format-truncation -Wno-pointer-to-enum-cast -Wno-tautological-constant-out-of-range-compare -Wno-unaligned-access -Wno-cast-function-type-strict -Wno-enum-compare-conditional -Wno-missing-field-initializers -Wno-type-limits -Wno-shift-negative-value -Wno-enum-enum-conversion -Wno-initializer-overrides -Wno-sign-compare -g -gdwarf-5 -gz=zstd -O2 -pipe -Wno-error -Wno-implicit-function-declaration -Wno-implicit-int -Wno-default-const-init-var-unsafe -Wno-format -Wno-unknown-warning-option -mcpu=oryon-1 -fdebug-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -fmacro-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -ffile-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -mstack-protector-guard=sysreg -mstack-protector-guard-reg=sp_el0 -mstack-protector-guard-offset=1568  -fsanitize=array-bounds -fsanitize=local-bounds -fsanitize-undefined-trap-on-error  -fdebug-info-for-profiling -mllvm -enable-fs-discriminator=true -mllvm -improved-fs-discriminator=true -fprofile-sample-use=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel.afdo -I /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/drivers/char -I ./drivers/char    -DKBUILD_MODFILE='"drivers/char/random"' -DKBUILD_BASENAME='"random"' -DKBUILD_MODNAME='"random"' -D__KBUILD_MODNAME=kmod_random -c -o drivers/char/random.o /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/drivers/char/random.c  

source_drivers/char/random.o := /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/drivers/char/random.c

deps_drivers/char/random.o := \
    $(wildcard include/config/SMP) \
    $(wildcard include/config/PM_AUTOSLEEP) \
    $(wildcard include/config/PM_USERSPACE_AUTOSLEEP) \
    $(wildcard include/config/VMGENID) \
    $(wildcard include/config/64BIT) \
    $(wildcard include/config/BLOCK) \
    $(wildcard include/config/SYSCTL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler-version.h \
    $(wildcard include/config/CC_VERSION_TEXT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kconfig.h \
    $(wildcard include/config/CPU_BIG_ENDIAN) \
    $(wildcard include/config/BOOGER) \
    $(wildcard include/config/FOO) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler_types.h \
    $(wildcard include/config/DEBUG_INFO_BTF) \
    $(wildcard include/config/PAHOLE_HAS_BTF_TAG) \
    $(wildcard include/config/FUNCTION_ALIGNMENT) \
    $(wildcard include/config/CC_IS_GCC) \
    $(wildcard include/config/X86_64) \
    $(wildcard include/config/ARM64) \
    $(wildcard include/config/HAVE_ARCH_COMPILER_H) \
    $(wildcard include/config/CC_HAS_COUNTED_BY) \
    $(wildcard include/config/CC_HAS_ASM_INLINE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler_attributes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler-clang.h \
    $(wildcard include/config/ARCH_USE_BUILTIN_BSWAP) \
    $(wildcard include/config/CLANG_VERSION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/compiler.h \
    $(wildcard include/config/ARM64_PTR_AUTH_KERNEL) \
    $(wildcard include/config/ARM64_PTR_AUTH) \
    $(wildcard include/config/BUILTIN_RETURN_ADDRESS_STRIPS_PAC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/utsname.h \
    $(wildcard include/config/UTS_NS) \
    $(wildcard include/config/PROC_SYSCTL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched.h \
    $(wildcard include/config/HMBIRD_SCHED) \
    $(wildcard include/config/LOCKDEP) \
    $(wildcard include/config/DEBUG_ATOMIC_SLEEP) \
    $(wildcard include/config/PREEMPT_RT) \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING_NATIVE) \
    $(wildcard include/config/SCHED_INFO) \
    $(wildcard include/config/SCHEDSTATS) \
    $(wildcard include/config/SCHED_CORE) \
    $(wildcard include/config/SCHED_BORE) \
    $(wildcard include/config/FAIR_GROUP_SCHED) \
    $(wildcard include/config/RT_GROUP_SCHED) \
    $(wildcard include/config/RT_MUTEXES) \
    $(wildcard include/config/UCLAMP_TASK) \
    $(wildcard include/config/UCLAMP_BUCKETS_COUNT) \
    $(wildcard include/config/KMAP_LOCAL) \
    $(wildcard include/config/THREAD_INFO_IN_TASK) \
    $(wildcard include/config/CGROUP_SCHED) \
    $(wildcard include/config/PREEMPT_NOTIFIERS) \
    $(wildcard include/config/BLK_DEV_IO_TRACE) \
    $(wildcard include/config/PREEMPT_RCU) \
    $(wildcard include/config/TASKS_RCU) \
    $(wildcard include/config/TASKS_TRACE_RCU) \
    $(wildcard include/config/MEMCG) \
    $(wildcard include/config/LRU_GEN) \
    $(wildcard include/config/COMPAT_BRK) \
    $(wildcard include/config/CGROUPS) \
    $(wildcard include/config/BLK_CGROUP) \
    $(wildcard include/config/PSI) \
    $(wildcard include/config/PAGE_OWNER) \
    $(wildcard include/config/EVENTFD) \
    $(wildcard include/config/IOMMU_SVA) \
    $(wildcard include/config/CPU_SUP_INTEL) \
    $(wildcard include/config/TASK_DELAY_ACCT) \
    $(wildcard include/config/STACKPROTECTOR) \
    $(wildcard include/config/ARCH_HAS_SCALED_CPUTIME) \
    $(wildcard include/config/CPU_FREQ_TIMES) \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING_GEN) \
    $(wildcard include/config/NO_HZ_FULL) \
    $(wildcard include/config/POSIX_CPUTIMERS) \
    $(wildcard include/config/POSIX_CPU_TIMERS_TASK_WORK) \
    $(wildcard include/config/KEYS) \
    $(wildcard include/config/SYSVIPC) \
    $(wildcard include/config/DETECT_HUNG_TASK) \
    $(wildcard include/config/IO_URING) \
    $(wildcard include/config/AUDIT) \
    $(wildcard include/config/AUDITSYSCALL) \
    $(wildcard include/config/DEBUG_MUTEXES) \
    $(wildcard include/config/TRACE_IRQFLAGS) \
    $(wildcard include/config/UBSAN) \
    $(wildcard include/config/UBSAN_TRAP) \
    $(wildcard include/config/COMPACTION) \
    $(wildcard include/config/TASK_XACCT) \
    $(wildcard include/config/CPUSETS) \
    $(wildcard include/config/X86_CPU_RESCTRL) \
    $(wildcard include/config/FUTEX) \
    $(wildcard include/config/COMPAT) \
    $(wildcard include/config/PERF_EVENTS) \
    $(wildcard include/config/DEBUG_PREEMPT) \
    $(wildcard include/config/NUMA) \
    $(wildcard include/config/NUMA_BALANCING) \
    $(wildcard include/config/RSEQ) \
    $(wildcard include/config/SCHED_MM_CID) \
    $(wildcard include/config/FAULT_INJECTION) \
    $(wildcard include/config/LATENCYTOP) \
    $(wildcard include/config/KASAN_GENERIC) \
    $(wildcard include/config/KASAN_SW_TAGS) \
    $(wildcard include/config/KCSAN) \
    $(wildcard include/config/KCSAN_WEAK_MEMORY) \
    $(wildcard include/config/KMSAN) \
    $(wildcard include/config/KUNIT) \
    $(wildcard include/config/FUNCTION_GRAPH_TRACER) \
    $(wildcard include/config/TRACING) \
    $(wildcard include/config/KCOV) \
    $(wildcard include/config/UPROBES) \
    $(wildcard include/config/BCACHE) \
    $(wildcard include/config/MMU) \
    $(wildcard include/config/VMAP_STACK) \
    $(wildcard include/config/LIVEPATCH) \
    $(wildcard include/config/SECURITY) \
    $(wildcard include/config/BPF_SYSCALL) \
    $(wildcard include/config/GCC_PLUGIN_STACKLEAK) \
    $(wildcard include/config/X86_MCE) \
    $(wildcard include/config/KRETPROBES) \
    $(wildcard include/config/RETHOOK) \
    $(wildcard include/config/ARCH_HAS_PARANOID_L1D_FLUSH) \
    $(wildcard include/config/RV) \
    $(wildcard include/config/USER_EVENTS) \
    $(wildcard include/config/ARCH_TASK_STRUCT_ON_STACK) \
    $(wildcard include/config/PREEMPTION) \
    $(wildcard include/config/PREEMPT_DYNAMIC) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_CALL) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_KEY) \
    $(wildcard include/config/PREEMPT_NONE) \
    $(wildcard include/config/PREEMPT_VOLUNTARY) \
    $(wildcard include/config/PREEMPT) \
    $(wildcard include/config/MEMBARRIER) \
    $(wildcard include/config/DEBUG_RSEQ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sched.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/types.h \
    $(wildcard include/config/HAVE_UID16) \
    $(wildcard include/config/UID16) \
    $(wildcard include/config/ARCH_DMA_ADDR_T_64BIT) \
    $(wildcard include/config/PHYS_ADDR_T_64BIT) \
    $(wildcard include/config/ARCH_32BIT_USTAT_F_TINODE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/types.h \
  arch/arm64/include/generated/uapi/asm/types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/int-ll64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/int-ll64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/bitsperlong.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitsperlong.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/bitsperlong.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/posix_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stddef.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/stddef.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/posix_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/posix_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/current.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler.h \
    $(wildcard include/config/TRACE_BRANCH_PROFILING) \
    $(wildcard include/config/PROFILE_ALL_BRANCHES) \
    $(wildcard include/config/OBJTOOL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/rwonce.h \
    $(wildcard include/config/LTO) \
    $(wildcard include/config/AS_HAS_LDAPR) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/alternative-macros.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/bits.h \
  arch/arm64/include/generated/asm/cpucaps.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/insn-def.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/brk-imm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stringify.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/rwonce.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-checks.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kcsan-checks.h \
    $(wildcard include/config/KCSAN_IGNORE_ATOMICS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rculist.h \
    $(wildcard include/config/PROVE_RCU_LIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/list.h \
    $(wildcard include/config/LIST_HARDENED) \
    $(wildcard include/config/DEBUG_LIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/container_of.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/build_bug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/poison.h \
    $(wildcard include/config/ILLEGAL_POINTER_VALUE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/barrier.h \
    $(wildcard include/config/ARM64_PSEUDO_NMI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/barrier.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcupdate.h \
    $(wildcard include/config/TINY_RCU) \
    $(wildcard include/config/RCU_STRICT_GRACE_PERIOD) \
    $(wildcard include/config/RCU_LAZY) \
    $(wildcard include/config/TASKS_RCU_GENERIC) \
    $(wildcard include/config/RCU_STALL_COMMON) \
    $(wildcard include/config/GENERIC_ENTRY) \
    $(wildcard include/config/KVM_XFER_TO_GUEST_WORK) \
    $(wildcard include/config/RCU_NOCB_CPU) \
    $(wildcard include/config/TASKS_RUDE_RCU) \
    $(wildcard include/config/TREE_RCU) \
    $(wildcard include/config/DEBUG_OBJECTS_RCU_HEAD) \
    $(wildcard include/config/HOTPLUG_CPU) \
    $(wildcard include/config/PROVE_RCU) \
    $(wildcard include/config/DEBUG_LOCK_ALLOC) \
    $(wildcard include/config/ARCH_WEAK_RELEASE_ACQUIRE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cmpxchg.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/lse.h \
    $(wildcard include/config/ARM64_LSE_ATOMICS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/atomic_ll_sc.h \
    $(wildcard include/config/CC_HAS_K_CONSTRAINT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/export.h \
    $(wildcard include/config/MODVERSIONS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/linkage.h \
    $(wildcard include/config/ARCH_USE_SYM_ANNOTATIONS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/linkage.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/alternative.h \
    $(wildcard include/config/MODULES) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/init.h \
    $(wildcard include/config/MEMORY_HOTPLUG) \
    $(wildcard include/config/HAVE_ARCH_PREL32_RELOCATIONS) \
    $(wildcard include/config/STRICT_KERNEL_RWX) \
    $(wildcard include/config/STRICT_MODULE_RWX) \
    $(wildcard include/config/LTO_CLANG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/atomic_lse.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/atomic/atomic-arch-fallback.h \
    $(wildcard include/config/GENERIC_ATOMIC64) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/atomic/atomic-long.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/atomic/atomic-instrumented.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/instrumented.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kmsan-checks.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqflags.h \
    $(wildcard include/config/PROVE_LOCKING) \
    $(wildcard include/config/IRQSOFF_TRACER) \
    $(wildcard include/config/PREEMPT_TRACER) \
    $(wildcard include/config/DEBUG_IRQFLAGS) \
    $(wildcard include/config/TRACE_IRQFLAGS_SUPPORT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/typecheck.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cleanup.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/irqflags.h \
    $(wildcard include/config/ARM64_DEBUG_PRIORITY_MASKING) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cpufeature.h \
    $(wildcard include/config/ARM64_PAN) \
    $(wildcard include/config/ARM64_SW_TTBR0_PAN) \
    $(wildcard include/config/ARM64_SVE) \
    $(wildcard include/config/ARM64_SME) \
    $(wildcard include/config/ARM64_CNP) \
    $(wildcard include/config/ARM64_MTE) \
    $(wildcard include/config/ARM64_BTI) \
    $(wildcard include/config/ARM64_TLB_RANGE) \
    $(wildcard include/config/ARM64_PA_BITS) \
    $(wildcard include/config/ARM64_HW_AFDBM) \
    $(wildcard include/config/ARM64_AMU_EXTN) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cputype.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/sysreg.h \
    $(wildcard include/config/BROKEN_GAS_INST) \
    $(wildcard include/config/ARM64_PA_BITS_52) \
    $(wildcard include/config/ARM64_4K_PAGES) \
    $(wildcard include/config/ARM64_16K_PAGES) \
    $(wildcard include/config/ARM64_64K_PAGES) \
    $(wildcard include/config/KASAN_HW_TAGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/overflow.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-tags.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/gpr-num.h \
  arch/arm64/include/generated/asm/sysreg-defs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bitfield.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/byteorder.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/byteorder/little_endian.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/byteorder/little_endian.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/swab.h \
  arch/arm64/include/generated/uapi/asm/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/byteorder/generic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/hwcap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/hwcap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/log2.h \
    $(wildcard include/config/ARCH_HAS_ILOG2_U32) \
    $(wildcard include/config/ARCH_HAS_ILOG2_U64) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bitops.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/kernel.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sysinfo.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/generic-non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/bitops.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/builtin-__ffs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/builtin-ffs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/builtin-__fls.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/builtin-fls.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/ffz.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/fls64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/sched.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/hweight.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/arch_hweight.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/const_hweight.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/instrumented-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/instrumented-lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/non-instrumented-non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/le.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/ext2-atomic-setbit.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bug.h \
    $(wildcard include/config/GENERIC_BUG) \
    $(wildcard include/config/BUG_ON_DATA_CORRUPTION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/bug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/asm-bug.h \
    $(wildcard include/config/DEBUG_BUGVERBOSE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bug.h \
    $(wildcard include/config/BUG) \
    $(wildcard include/config/GENERIC_BUG_RELATIVE_POINTERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/instrumentation.h \
    $(wildcard include/config/NOINSTR_VALIDATION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/once_lite.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/panic.h \
    $(wildcard include/config/PANIC_TIMEOUT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/printk.h \
    $(wildcard include/config/MESSAGE_LOGLEVEL_DEFAULT) \
    $(wildcard include/config/CONSOLE_LOGLEVEL_DEFAULT) \
    $(wildcard include/config/CONSOLE_LOGLEVEL_QUIET) \
    $(wildcard include/config/EARLY_PRINTK) \
    $(wildcard include/config/PRINTK) \
    $(wildcard include/config/PRINTK_INDEX) \
    $(wildcard include/config/DYNAMIC_DEBUG) \
    $(wildcard include/config/DYNAMIC_DEBUG_CORE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stdarg.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kern_levels.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ratelimit_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/param.h \
    $(wildcard include/config/HZ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/spinlock_types_raw.h \
    $(wildcard include/config/DEBUG_SPINLOCK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/spinlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qspinlock_types.h \
    $(wildcard include/config/NR_CPUS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qrwlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/lockdep_types.h \
    $(wildcard include/config/PROVE_RAW_LOCK_NESTING) \
    $(wildcard include/config/LOCK_STAT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/jump_label.h \
    $(wildcard include/config/JUMP_LABEL) \
    $(wildcard include/config/HAVE_ARCH_JUMP_LABEL_RELATIVE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/jump_label.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/insn.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kernel.h \
    $(wildcard include/config/PREEMPT_VOLUNTARY_BUILD) \
    $(wildcard include/config/PREEMPT_) \
    $(wildcard include/config/FTRACE_MCOUNT_RECORD) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/align.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/array_size.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kstrtox.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/math.h \
  arch/arm64/include/generated/asm/div64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/div64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/minmax.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sprintf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/static_call_types.h \
    $(wildcard include/config/HAVE_STATIC_CALL) \
    $(wildcard include/config/HAVE_STATIC_CALL_INLINE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/instruction_pointer.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/sve_context.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/percpu.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/preempt.h \
    $(wildcard include/config/PREEMPT_COUNT) \
    $(wildcard include/config/TRACE_PREEMPT_TOGGLE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/preempt.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/thread_info.h \
    $(wildcard include/config/HAVE_ARCH_WITHIN_STACK_FRAMES) \
    $(wildcard include/config/HARDENED_USERCOPY) \
    $(wildcard include/config/SH) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/restart_block.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/math64.h \
    $(wildcard include/config/ARCH_SUPPORTS_INT128) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/math64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/time.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/time_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/errno.h \
  arch/arm64/include/generated/uapi/asm/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/errno-base.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/thread_info.h \
    $(wildcard include/config/SHADOW_CALL_STACK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/memory.h \
    $(wildcard include/config/ARM64_VA_BITS) \
    $(wildcard include/config/KASAN_SHADOW_OFFSET) \
    $(wildcard include/config/KASAN) \
    $(wildcard include/config/RANDOMIZE_BASE) \
    $(wildcard include/config/DEBUG_VIRTUAL) \
    $(wildcard include/config/EFI) \
    $(wildcard include/config/ARM_GIC_V3_ITS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sizes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/page-def.h \
    $(wildcard include/config/ARM64_PAGE_SHIFT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mmdebug.h \
    $(wildcard include/config/DEBUG_VM) \
    $(wildcard include/config/DEBUG_VM_IRQSOFF) \
    $(wildcard include/config/DEBUG_VM_PGFLAGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/boot.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/memory_model.h \
    $(wildcard include/config/FLATMEM) \
    $(wildcard include/config/SPARSEMEM_VMEMMAP) \
    $(wildcard include/config/SPARSEMEM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pfn.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/stack_pointer.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/percpu.h \
    $(wildcard include/config/HAVE_SETUP_PER_CPU_AREA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/threads.h \
    $(wildcard include/config/BASE_SMALL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu-defs.h \
    $(wildcard include/config/DEBUG_FORCE_WEAK_PER_CPU) \
    $(wildcard include/config/AMD_MEM_ENCRYPT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bottom_half.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/lockdep.h \
    $(wildcard include/config/DEBUG_LOCKING_API_SELFTESTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/smp.h \
    $(wildcard include/config/UP_LATE_INIT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cpumask.h \
    $(wildcard include/config/FORCE_NR_CPUS) \
    $(wildcard include/config/DEBUG_PER_CPU_MAPS) \
    $(wildcard include/config/CPUMASK_OFFSTACK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bitmap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/find.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/string.h \
    $(wildcard include/config/BINARY_PRINTF) \
    $(wildcard include/config/FORTIFY_SOURCE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/err.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/string.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/string.h \
    $(wildcard include/config/ARCH_HAS_UACCESS_FLUSHCACHE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fortify-string.h \
    $(wildcard include/config/CC_HAS_KASAN_MEMINTRINSIC_PREFIX) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/gfp_types.h \
    $(wildcard include/config/CMA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/numa.h \
    $(wildcard include/config/NODES_SHIFT) \
    $(wildcard include/config/NUMA_KEEP_MEMINFO) \
    $(wildcard include/config/HAVE_ARCH_NODE_DEV_GROUP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/smp_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/llist.h \
    $(wildcard include/config/ARCH_HAVE_NMI_SAFE_CMPXCHG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/smp.h \
    $(wildcard include/config/ARM64_ACPI_PARKING_PROTOCOL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/processor.h \
    $(wildcard include/config/KUSER_HELPERS) \
    $(wildcard include/config/ARM64_FORCE_52BIT) \
    $(wildcard include/config/HAVE_HW_BREAKPOINT) \
    $(wildcard include/config/ARM64_TAGGED_ADDR_ABI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cache.h \
    $(wildcard include/config/ARCH_HAS_CACHE_LINE_SIZE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cache.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-enabled.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/static_key.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/mte-def.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/android_vendor.h \
    $(wildcard include/config/ANDROID_VENDOR_OEM_DATA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/processor.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/vdso/processor.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/hw_breakpoint.h \
    $(wildcard include/config/CPU_PM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/virt.h \
    $(wildcard include/config/KVM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/sections.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/sections.h \
    $(wildcard include/config/HAVE_FUNCTION_DESCRIPTORS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/kasan.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/mte-kasan.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/pgtable-types.h \
    $(wildcard include/config/PGTABLE_LEVELS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/pgtable-nopud.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/pgtable-nop4d.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/pgtable-hwdef.h \
    $(wildcard include/config/ARM64_CONT_PTE_SHIFT) \
    $(wildcard include/config/ARM64_CONT_PMD_SHIFT) \
    $(wildcard include/config/ARM64_VA_BITS_52) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/pointer_auth.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/prctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/random.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/random.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/ioctl.h \
  arch/arm64/include/generated/uapi/asm/ioctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/ioctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/ioctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqnr.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/irqnr.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/prandom.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/once.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu.h \
    $(wildcard include/config/RANDOM_KMALLOC_CACHES) \
    $(wildcard include/config/NEED_PER_CPU_PAGE_FIRST_CHUNK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/spectre.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/fpsimd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/sigcontext.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/context_tracking_irq.h \
    $(wildcard include/config/CONTEXT_TRACKING_IDLE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcutree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/wait.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/spinlock.h \
  arch/arm64/include/generated/asm/mmiowb.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/mmiowb.h \
    $(wildcard include/config/MMIOWB) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/spinlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rwlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/spinlock.h \
  arch/arm64/include/generated/asm/qspinlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qspinlock.h \
  arch/arm64/include/generated/asm/qrwlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qrwlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rwlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/spinlock_api_smp.h \
    $(wildcard include/config/INLINE_SPIN_LOCK) \
    $(wildcard include/config/INLINE_SPIN_LOCK_BH) \
    $(wildcard include/config/INLINE_SPIN_LOCK_IRQ) \
    $(wildcard include/config/INLINE_SPIN_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_SPIN_TRYLOCK) \
    $(wildcard include/config/INLINE_SPIN_TRYLOCK_BH) \
    $(wildcard include/config/UNINLINE_SPIN_UNLOCK) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_BH) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_IRQRESTORE) \
    $(wildcard include/config/GENERIC_LOCKBREAK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rwlock_api_smp.h \
    $(wildcard include/config/INLINE_READ_LOCK) \
    $(wildcard include/config/INLINE_WRITE_LOCK) \
    $(wildcard include/config/INLINE_READ_LOCK_BH) \
    $(wildcard include/config/INLINE_WRITE_LOCK_BH) \
    $(wildcard include/config/INLINE_READ_LOCK_IRQ) \
    $(wildcard include/config/INLINE_WRITE_LOCK_IRQ) \
    $(wildcard include/config/INLINE_READ_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_WRITE_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_READ_TRYLOCK) \
    $(wildcard include/config/INLINE_WRITE_TRYLOCK) \
    $(wildcard include/config/INLINE_READ_UNLOCK) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK) \
    $(wildcard include/config/INLINE_READ_UNLOCK_BH) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_BH) \
    $(wildcard include/config/INLINE_READ_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_READ_UNLOCK_IRQRESTORE) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_IRQRESTORE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/wait.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/refcount.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sem.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sem.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ipc.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/uidgid.h \
    $(wildcard include/config/MULTIUSER) \
    $(wildcard include/config/USER_NS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/highuid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rhashtable-types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mutex.h \
    $(wildcard include/config/MUTEX_SPIN_ON_OWNER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/osq_lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/debug_locks.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/workqueue.h \
    $(wildcard include/config/DEBUG_OBJECTS_WORK) \
    $(wildcard include/config/FREEZER) \
    $(wildcard include/config/SYSFS) \
    $(wildcard include/config/WQ_WATCHDOG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timer.h \
    $(wildcard include/config/DEBUG_OBJECTS_TIMERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ktime.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time.h \
    $(wildcard include/config/POSIX_TIMERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time32.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/arch_timer.h \
    $(wildcard include/config/ARM_ARCH_TIMER_OOL_WORKAROUND) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/clocksource/arm_arch_timer.h \
    $(wildcard include/config/ARM_ARCH_TIMER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timecounter.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time32.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/jiffies.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/jiffies.h \
  include/generated/timeconst.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/ktime.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timekeeping.h \
    $(wildcard include/config/GENERIC_CMOS_UPDATE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/clocksource_ids.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/debugobjects.h \
    $(wildcard include/config/DEBUG_OBJECTS) \
    $(wildcard include/config/DEBUG_OBJECTS_FREE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/android_kabi.h \
    $(wildcard include/config/ANDROID_KABI_RESERVE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/ipc.h \
  arch/arm64/include/generated/uapi/asm/ipcbuf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/ipcbuf.h \
  arch/arm64/include/generated/uapi/asm/sembuf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/sembuf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/shm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/page.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/personality.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/personality.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/getorder.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/shm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/hugetlb_encode.h \
  arch/arm64/include/generated/uapi/asm/shmbuf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/shmbuf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/shmparam.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/shmparam.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kmsan_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/plist.h \
    $(wildcard include/config/DEBUG_PLIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hrtimer.h \
    $(wildcard include/config/HIGH_RES_TIMERS) \
    $(wildcard include/config/TIME_LOW_RES) \
    $(wildcard include/config/TIMERFD) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hrtimer_defs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rbtree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rbtree_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/seqlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timerqueue.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/seccomp.h \
    $(wildcard include/config/SECCOMP) \
    $(wildcard include/config/HAVE_ARCH_SECCOMP_FILTER) \
    $(wildcard include/config/SECCOMP_FILTER) \
    $(wildcard include/config/CHECKPOINT_RESTORE) \
    $(wildcard include/config/SECCOMP_CACHE_DEBUG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/seccomp.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/seccomp.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/unistd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/unistd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/unistd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/seccomp.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/unistd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/nodemask.h \
    $(wildcard include/config/HIGHMEM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/resource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/resource.h \
  arch/arm64/include/generated/uapi/asm/resource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/resource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/resource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/latencytop.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/prio.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/signal_types.h \
    $(wildcard include/config/OLD_SIGACTION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/signal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/signal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/signal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/signal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/signal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/signal-defs.h \
  arch/arm64/include/generated/uapi/asm/siginfo.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/siginfo.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/syscall_user_dispatch.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mm_types_task.h \
    $(wildcard include/config/ARCH_WANT_BATCHED_UNMAP_TLB_FLUSH) \
    $(wildcard include/config/SPLIT_PTLOCK_CPUS) \
    $(wildcard include/config/ARCH_ENABLE_SPLIT_PMD_PTLOCK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/tlbbatch.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/task_io_accounting.h \
    $(wildcard include/config/TASK_IO_ACCOUNTING) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/posix-timers.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/alarmtimer.h \
    $(wildcard include/config/RTC_CLASS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/rseq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kcsan.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rv.h \
    $(wildcard include/config/RV_REACTORS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/livepatch_sched.h \
  arch/arm64/include/generated/asm/kmap_size.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/kmap_size.h \
    $(wildcard include/config/DEBUG_KMAP_LOCAL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/hmbird.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/nsproxy.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ns_common.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/utsname.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/module.h \
    $(wildcard include/config/MODULES_TREE_LOOKUP) \
    $(wildcard include/config/STACKTRACE_BUILD_ID) \
    $(wildcard include/config/ARCH_USES_CFI_TRAPS) \
    $(wildcard include/config/KALLSYMS) \
    $(wildcard include/config/TRACEPOINTS) \
    $(wildcard include/config/TREE_SRCU) \
    $(wildcard include/config/BPF_EVENTS) \
    $(wildcard include/config/DEBUG_INFO_BTF_MODULES) \
    $(wildcard include/config/EVENT_TRACING) \
    $(wildcard include/config/KPROBES) \
    $(wildcard include/config/MODULE_UNLOAD) \
    $(wildcard include/config/MITIGATION_ITS) \
    $(wildcard include/config/CONSTRUCTORS) \
    $(wildcard include/config/FUNCTION_ERROR_INJECTION) \
    $(wildcard include/config/RETPOLINE) \
    $(wildcard include/config/MODULE_SIG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/stat.h \
  arch/arm64/include/generated/uapi/asm/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/compat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/compat.h \
    $(wildcard include/config/COMPAT_FOR_U64_ALIGNMENT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/task_stack.h \
    $(wildcard include/config/STACK_GROWSUP) \
    $(wildcard include/config/DEBUG_STACK_USAGE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/magic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan.h \
    $(wildcard include/config/KASAN_STACK) \
    $(wildcard include/config/KASAN_VMALLOC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/buildid.h \
    $(wildcard include/config/CRASH_CORE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mm_types.h \
    $(wildcard include/config/HAVE_ALIGNED_STRUCT_PAGE) \
    $(wildcard include/config/HUGETLB_PMD_PAGE_TABLE_SHARING) \
    $(wildcard include/config/USERFAULTFD) \
    $(wildcard include/config/PER_VMA_LOCK) \
    $(wildcard include/config/ANON_VMA_NAME) \
    $(wildcard include/config/SWAP) \
    $(wildcard include/config/HAVE_ARCH_COMPAT_MMAP_BASES) \
    $(wildcard include/config/AIO) \
    $(wildcard include/config/MMU_NOTIFIER) \
    $(wildcard include/config/TRANSPARENT_HUGEPAGE) \
    $(wildcard include/config/HUGETLB_PAGE) \
    $(wildcard include/config/KSM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/auxvec.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/auxvec.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/auxvec.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kref.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/maple_tree.h \
    $(wildcard include/config/MAPLE_RCU_DISABLED) \
    $(wildcard include/config/DEBUG_MAPLE_TREE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rwsem.h \
    $(wildcard include/config/RWSEM_SPIN_ON_OWNER) \
    $(wildcard include/config/DEBUG_RWSEMS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/completion.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/swait.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/uprobes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/uprobes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/debug-monitors.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/esr.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/probes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page-flags-layout.h \
  include/generated/bounds.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/sparsemem.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu_counter.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/mmu.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kmod.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/umh.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/gfp.h \
    $(wildcard include/config/ZONE_DMA) \
    $(wildcard include/config/ZONE_DMA32) \
    $(wildcard include/config/ZONE_DEVICE) \
    $(wildcard include/config/CONTIG_ALLOC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mmzone.h \
    $(wildcard include/config/ARCH_FORCE_MAX_ORDER) \
    $(wildcard include/config/PAGE_BLOCK_ORDER) \
    $(wildcard include/config/MEMORY_ISOLATION) \
    $(wildcard include/config/UNACCEPTED_MEMORY) \
    $(wildcard include/config/LRU_GEN_STATS) \
    $(wildcard include/config/MEMORY_FAILURE) \
    $(wildcard include/config/PAGE_EXTENSION) \
    $(wildcard include/config/DEFERRED_STRUCT_PAGE_INIT) \
    $(wildcard include/config/HAVE_MEMORYLESS_NODES) \
    $(wildcard include/config/SPARSEMEM_EXTREME) \
    $(wildcard include/config/HAVE_ARCH_PFN_VALID) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/list_nulls.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pageblock-flags.h \
    $(wildcard include/config/HUGETLB_PAGE_SIZE_VARIABLE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page-flags.h \
    $(wildcard include/config/ARCH_USES_PG_UNCACHED) \
    $(wildcard include/config/PAGE_IDLE_FLAG) \
    $(wildcard include/config/ARCH_USES_PG_ARCH_X) \
    $(wildcard include/config/HUGETLB_PAGE_OPTIMIZE_VMEMMAP) \
    $(wildcard include/config/DEBUG_KMAP_LOCAL_FORCE_MAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/local_lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/local_lock_internal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/memory_hotplug.h \
    $(wildcard include/config/HAVE_ARCH_NODEDATA_EXTENSION) \
    $(wildcard include/config/ARCH_HAS_ADD_PAGES) \
    $(wildcard include/config/MEMORY_HOTREMOVE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/notifier.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/srcu.h \
    $(wildcard include/config/TINY_SRCU) \
    $(wildcard include/config/NEED_SRCU_NMI_SAFE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcu_segcblist.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/srcutree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcu_node_tree.h \
    $(wildcard include/config/RCU_FANOUT) \
    $(wildcard include/config/RCU_FANOUT_LEAF) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/topology.h \
    $(wildcard include/config/USE_PERCPU_NUMA_NODE_ID) \
    $(wildcard include/config/SCHED_SMT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/arch_topology.h \
    $(wildcard include/config/ACPI_CPPC_LIB) \
    $(wildcard include/config/GENERIC_ARCH_TOPOLOGY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/topology.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/topology.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sysctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sysctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/elf.h \
    $(wildcard include/config/ARCH_USE_GNU_PROPERTY) \
    $(wildcard include/config/ARCH_HAVE_ELF_PROT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/elf.h \
    $(wildcard include/config/COMPAT_VDSO) \
  arch/arm64/include/generated/asm/user.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/user.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/elf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/elf-em.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fs.h \
    $(wildcard include/config/READ_ONLY_THP_FOR_FS) \
    $(wildcard include/config/FS_POSIX_ACL) \
    $(wildcard include/config/CGROUP_WRITEBACK) \
    $(wildcard include/config/IMA) \
    $(wildcard include/config/FILE_LOCKING) \
    $(wildcard include/config/FSNOTIFY) \
    $(wildcard include/config/FS_ENCRYPTION) \
    $(wildcard include/config/FS_VERITY) \
    $(wildcard include/config/EPOLL) \
    $(wildcard include/config/UNICODE) \
    $(wildcard include/config/QUOTA) \
    $(wildcard include/config/FS_DAX) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/wait_bit.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kdev_t.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/kdev_t.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dcache.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rculist_bl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/list_bl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bit_spinlock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/lockref.h \
    $(wildcard include/config/ARCH_USE_CMPXCHG_LOCKREF) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stringhash.h \
    $(wildcard include/config/DCACHE_WORD_ACCESS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hash.h \
    $(wildcard include/config/HAVE_ARCH_HASH) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/path.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/list_lru.h \
    $(wildcard include/config/MEMCG_KMEM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/shrinker.h \
    $(wildcard include/config/SHRINKER_DEBUG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/xarray.h \
    $(wildcard include/config/XARRAY_MULTI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/mm.h \
    $(wildcard include/config/MMU_LAZY_TLB_REFCOUNT) \
    $(wildcard include/config/ARCH_HAS_MEMBARRIER_CALLBACKS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sync_core.h \
    $(wildcard include/config/ARCH_HAS_SYNC_CORE_BEFORE_USERMODE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/radix-tree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/capability.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/capability.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/semaphore.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fcntl.h \
    $(wildcard include/config/ARCH_32BIT_OFF_T) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/fcntl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/fcntl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/fcntl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/openat2.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/migrate_mode.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu-rwsem.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcuwait.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/signal.h \
    $(wildcard include/config/SCHED_AUTOGROUP) \
    $(wildcard include/config/BSD_PROCESS_ACCT) \
    $(wildcard include/config/TASKSTATS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/signal.h \
    $(wildcard include/config/DYNAMIC_SIGFRAME) \
    $(wildcard include/config/PROC_FS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/jobctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/task.h \
    $(wildcard include/config/GKI_DYNAMIC_TASK_STRUCT_SIZE) \
    $(wildcard include/config/GKI_TASK_STRUCT_VENDOR_SIZE_MAX) \
    $(wildcard include/config/HAVE_EXIT_THREAD) \
    $(wildcard include/config/ARCH_WANTS_DYNAMIC_TASK_STRUCT) \
    $(wildcard include/config/HAVE_ARCH_THREAD_STRUCT_WHITELIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/uaccess.h \
    $(wildcard include/config/ARCH_HAS_SUBPAGE_FAULTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fault-inject-usercopy.h \
    $(wildcard include/config/FAULT_INJECTION_USERCOPY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/uaccess.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/kernel-pgtable.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/asm-extable.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/mte.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/extable.h \
    $(wildcard include/config/BPF_JIT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/access_ok.h \
    $(wildcard include/config/ALTERNATE_USER_ADDRESS_SPACE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cred.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/key.h \
    $(wildcard include/config/KEY_NOTIFICATIONS) \
    $(wildcard include/config/NET) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/assoc_array.h \
    $(wildcard include/config/ASSOCIATIVE_ARRAY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/user.h \
    $(wildcard include/config/VFIO_PCI_ZDEV_KVM) \
    $(wildcard include/config/IOMMUFD) \
    $(wildcard include/config/WATCH_QUEUE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ratelimit.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcu_sync.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/delayed_call.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/uuid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/errseq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ioprio.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/rt.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/iocontext.h \
    $(wildcard include/config/BLK_ICQ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/ioprio.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fs_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mount.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mnt_idmapping.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/slab.h \
    $(wildcard include/config/DEBUG_SLAB) \
    $(wildcard include/config/SLUB_TINY) \
    $(wildcard include/config/FAILSLAB) \
    $(wildcard include/config/KFENCE) \
    $(wildcard include/config/SLAB) \
    $(wildcard include/config/SLUB) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu-refcount.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rw_hint.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/fs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/quota.h \
    $(wildcard include/config/QUOTA_NETLINK_INTERFACE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/dqblk_xfs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dqblk_v1.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dqblk_v2.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dqblk_qtree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/projid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/quota.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kobject.h \
    $(wildcard include/config/UEVENT_HELPER) \
    $(wildcard include/config/DEBUG_KOBJECT_RELEASE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sysfs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kernfs.h \
    $(wildcard include/config/KERNFS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/idr.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kobject_ns.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/moduleparam.h \
    $(wildcard include/config/ALPHA) \
    $(wildcard include/config/IA64) \
    $(wildcard include/config/PPC64) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rbtree_latch.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/error-injection.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/error-injection.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/tracepoint-defs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dynamic_debug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/module.h \
    $(wildcard include/config/DYNAMIC_FTRACE) \
    $(wildcard include/config/ARM64_ERRATUM_843419) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/module.h \
    $(wildcard include/config/HAVE_MOD_ARCH_SPECIFIC) \
    $(wildcard include/config/MODULES_USE_ELF_REL) \
    $(wildcard include/config/MODULES_USE_ELF_RELA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/major.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/poll.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/poll.h \
  arch/arm64/include/generated/uapi/asm/poll.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/poll.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/eventpoll.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/blkdev.h \
    $(wildcard include/config/BLOCK_HOLDER_DEPRECATED) \
    $(wildcard include/config/BLK_DEV_ZONED) \
    $(wildcard include/config/CDROM) \
    $(wildcard include/config/BLK_DEV_INTEGRITY) \
    $(wildcard include/config/PM) \
    $(wildcard include/config/BLK_INLINE_ENCRYPTION) \
    $(wildcard include/config/BLK_DEV_THROTTLING) \
    $(wildcard include/config/BLK_RQ_ALLOC_TIME) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/blk_types.h \
    $(wildcard include/config/FAIL_MAKE_REQUEST) \
    $(wildcard include/config/BLK_CGROUP_IOCOST) \
    $(wildcard include/config/DM_DEFAULT_KEY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bvec.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/highmem.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cacheflush.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cacheflush.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kgdb.h \
    $(wildcard include/config/HAVE_ARCH_KGDB) \
    $(wildcard include/config/KGDB) \
    $(wildcard include/config/SERIAL_KGDB_NMI) \
    $(wildcard include/config/KGDB_HONOUR_BLOCKLIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kprobes.h \
    $(wildcard include/config/KRETPROBE_ON_RETHOOK) \
    $(wildcard include/config/KPROBES_SANITY_TEST) \
    $(wildcard include/config/OPTPROBES) \
    $(wildcard include/config/KPROBES_ON_FTRACE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ftrace.h \
    $(wildcard include/config/HAVE_FUNCTION_GRAPH_RETVAL) \
    $(wildcard include/config/FUNCTION_TRACER) \
    $(wildcard include/config/HAVE_DYNAMIC_FTRACE_WITH_ARGS) \
    $(wildcard include/config/DYNAMIC_FTRACE_WITH_REGS) \
    $(wildcard include/config/DYNAMIC_FTRACE_WITH_ARGS) \
    $(wildcard include/config/DYNAMIC_FTRACE_WITH_DIRECT_CALLS) \
    $(wildcard include/config/STACK_TRACER) \
    $(wildcard include/config/DYNAMIC_FTRACE_WITH_CALL_OPS) \
    $(wildcard include/config/FRAME_POINTER) \
    $(wildcard include/config/FUNCTION_GRAPH_RETVAL) \
    $(wildcard include/config/FUNCTION_PROFILER) \
    $(wildcard include/config/FTRACE_SYSCALLS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/trace_recursion.h \
    $(wildcard include/config/FTRACE_RECORD_RECURSION) \
    $(wildcard include/config/ARCH_WANTS_NO_INSTR) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/interrupt.h \
    $(wildcard include/config/IRQ_FORCED_THREADING) \
    $(wildcard include/config/RT_SOFTIRQ_AWARE_SCHED) \
    $(wildcard include/config/GENERIC_IRQ_PROBE) \
    $(wildcard include/config/IRQ_TIMINGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqreturn.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hardirq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/context_tracking_state.h \
    $(wildcard include/config/CONTEXT_TRACKING_USER) \
    $(wildcard include/config/CONTEXT_TRACKING) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ftrace_irq.h \
    $(wildcard include/config/HWLAT_TRACER) \
    $(wildcard include/config/OSNOISE_TRACER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/vtime.h \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING) \
    $(wildcard include/config/IRQ_TIME_ACCOUNTING) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/hardirq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/irq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/irq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/kvm_arm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/hardirq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irq.h \
    $(wildcard include/config/GENERIC_IRQ_EFFECTIVE_AFF_MASK) \
    $(wildcard include/config/GENERIC_IRQ_IPI) \
    $(wildcard include/config/IRQ_DOMAIN_HIERARCHY) \
    $(wildcard include/config/DEPRECATED_IRQ_CPU_ONOFFLINE) \
    $(wildcard include/config/GENERIC_IRQ_MIGRATION) \
    $(wildcard include/config/GENERIC_PENDING_IRQ) \
    $(wildcard include/config/HARDIRQS_SW_RESEND) \
    $(wildcard include/config/GENERIC_IRQ_LEGACY) \
    $(wildcard include/config/GENERIC_IRQ_MULTI_HANDLER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqhandler.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/io.h \
    $(wildcard include/config/HAS_IOPORT_MAP) \
    $(wildcard include/config/PCI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/io.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pgtable.h \
    $(wildcard include/config/HIGHPTE) \
    $(wildcard include/config/ARCH_HAS_NONLEAF_PMD_YOUNG) \
    $(wildcard include/config/GUP_GET_PXX_LOW_HIGH) \
    $(wildcard include/config/ARCH_WANT_PMD_MKWRITE) \
    $(wildcard include/config/HAVE_ARCH_TRANSPARENT_HUGEPAGE_PUD) \
    $(wildcard include/config/HAVE_ARCH_SOFT_DIRTY) \
    $(wildcard include/config/ARCH_ENABLE_THP_MIGRATION) \
    $(wildcard include/config/ARCH_HAS_PTE_DEVMAP) \
    $(wildcard include/config/HAVE_ARCH_HUGE_VMAP) \
    $(wildcard include/config/X86_ESPFIX64) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/pgtable.h \
    $(wildcard include/config/PAGE_TABLE_CHECK) \
    $(wildcard include/config/ARM64_CONTPTE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/proc-fns.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/pgtable-prot.h \
    $(wildcard include/config/ARM64_BTI_KERNEL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/tlbflush.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mmu_notifier.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mmap_lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/interval_tree.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/fixmap.h \
    $(wildcard include/config/ACPI_APEI_GHES) \
    $(wildcard include/config/ARM_SDE_INTERFACE) \
    $(wildcard include/config/UNMAP_KERNEL_AT_EL0) \
    $(wildcard include/config/RELOCATABLE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/fixmap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page_table_check.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/pgtable_uffd.h \
    $(wildcard include/config/HAVE_ARCH_USERFAULTFD_WP) \
  arch/arm64/include/generated/asm/early_ioremap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/early_ioremap.h \
    $(wildcard include/config/GENERIC_EARLY_IOREMAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/io.h \
    $(wildcard include/config/GENERIC_IOMAP) \
    $(wildcard include/config/TRACE_MMIO_ACCESS) \
    $(wildcard include/config/GENERIC_IOREMAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/pci_iomap.h \
    $(wildcard include/config/NO_GENERIC_PCI_IOPORT_MAP) \
    $(wildcard include/config/GENERIC_PCI_IOMAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/logic_pio.h \
    $(wildcard include/config/INDIRECT_PIO) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/fwnode.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/vmalloc.h \
    $(wildcard include/config/HAVE_ARCH_HUGE_VMALLOC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/vmalloc.h \
    $(wildcard include/config/PTDUMP_DEBUGFS) \
  arch/arm64/include/generated/asm/irq_regs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/irq_regs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqdesc.h \
    $(wildcard include/config/PM_SLEEP) \
    $(wildcard include/config/GENERIC_IRQ_DEBUGFS) \
    $(wildcard include/config/SPARSE_IRQ) \
    $(wildcard include/config/IRQ_DOMAIN) \
  arch/arm64/include/generated/asm/hw_irq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/hw_irq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/trace_clock.h \
  arch/arm64/include/generated/asm/trace_clock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/trace_clock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kallsyms.h \
    $(wildcard include/config/KALLSYMS_ALL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mm.h \
    $(wildcard include/config/HAVE_ARCH_MMAP_RND_BITS) \
    $(wildcard include/config/HAVE_ARCH_MMAP_RND_COMPAT_BITS) \
    $(wildcard include/config/MEM_SOFT_DIRTY) \
    $(wildcard include/config/ARCH_USES_HIGH_VMA_FLAGS) \
    $(wildcard include/config/ARCH_HAS_PKEYS) \
    $(wildcard include/config/PPC) \
    $(wildcard include/config/X86_USER_SHADOW_STACK) \
    $(wildcard include/config/X86) \
    $(wildcard include/config/PARISC) \
    $(wildcard include/config/SPARC64) \
    $(wildcard include/config/HAVE_ARCH_USERFAULTFD_MINOR) \
    $(wildcard include/config/SHMEM) \
    $(wildcard include/config/MIGRATION) \
    $(wildcard include/config/ARCH_HAS_PTE_SPECIAL) \
    $(wildcard include/config/DEBUG_VM_RB) \
    $(wildcard include/config/PAGE_POISONING) \
    $(wildcard include/config/INIT_ON_ALLOC_DEFAULT_ON) \
    $(wildcard include/config/INIT_ON_FREE_DEFAULT_ON) \
    $(wildcard include/config/DEBUG_PAGEALLOC) \
    $(wildcard include/config/ARCH_WANT_OPTIMIZE_DAX_VMEMMAP) \
    $(wildcard include/config/HUGETLBFS) \
    $(wildcard include/config/MAPPING_DIRTY_HELPERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/range.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page_ext.h \
    $(wildcard include/config/PAGE_PINNER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stacktrace.h \
    $(wildcard include/config/ARCH_STACKWALK) \
    $(wildcard include/config/STACKTRACE) \
    $(wildcard include/config/HAVE_RELIABLE_STACKTRACE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stackdepot.h \
    $(wildcard include/config/STACKDEPOT_ALWAYS_INIT) \
    $(wildcard include/config/STACKDEPOT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page_ref.h \
    $(wildcard include/config/DEBUG_PAGE_REF) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pgsize_migration_inline.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page_pinner.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/memremap.h \
    $(wildcard include/config/DEVICE_PRIVATE) \
    $(wildcard include/config/PCI_P2PDMA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ioport.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/huge_mm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/coredump.h \
    $(wildcard include/config/CORE_DUMP_DEFAULT_ELF_HEADERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/vmstat.h \
    $(wildcard include/config/VM_EVENT_COUNTERS) \
    $(wildcard include/config/DEBUG_TLBFLUSH) \
    $(wildcard include/config/PER_VMA_LOCK_STATS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/vm_event_item.h \
    $(wildcard include/config/MEMORY_BALLOON) \
    $(wildcard include/config/BALLOON_COMPACTION) \
    $(wildcard include/config/ZSWAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pid_namespace.h \
    $(wildcard include/config/MEMFD_CREATE) \
    $(wildcard include/config/PID_NS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/ftrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compat.h \
    $(wildcard include/config/ARCH_HAS_SYSCALL_WRAPPER) \
    $(wildcard include/config/X86_X32_ABI) \
    $(wildcard include/config/COMPAT_OLD_SIGACTION) \
    $(wildcard include/config/ODD_RT_SIGACTION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/socket.h \
  arch/arm64/include/generated/uapi/asm/socket.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/socket.h \
  arch/arm64/include/generated/uapi/asm/sockios.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/sockios.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sockios.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/uio.h \
    $(wildcard include/config/ARCH_HAS_COPY_MC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/uio.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/socket.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/if.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/libc-compat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/hdlc/ioctl.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/aio_abi.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/syscall_wrapper.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/freelist.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rethook.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/kprobes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/kprobes.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/kgdb.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/cacheflush.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kmsan.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dma-direction.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/highmem-internal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/device.h \
    $(wildcard include/config/HAS_IOMEM) \
    $(wildcard include/config/GENERIC_MSI_IRQ) \
    $(wildcard include/config/ENERGY_MODEL) \
    $(wildcard include/config/PINCTRL) \
    $(wildcard include/config/DMA_OPS) \
    $(wildcard include/config/DMA_DECLARE_COHERENT) \
    $(wildcard include/config/DMA_CMA) \
    $(wildcard include/config/SWIOTLB) \
    $(wildcard include/config/SWIOTLB_DYNAMIC) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_DEVICE) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_CPU) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_CPU_ALL) \
    $(wildcard include/config/DMA_OPS_BYPASS) \
    $(wildcard include/config/OF) \
    $(wildcard include/config/DEVTMPFS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/dev_printk.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/energy_model.h \
    $(wildcard include/config/SCHED_DEBUG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/cpufreq.h \
    $(wildcard include/config/CPU_FREQ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/topology.h \
    $(wildcard include/config/SCHED_CLUSTER) \
    $(wildcard include/config/SCHED_MC) \
    $(wildcard include/config/CPU_FREQ_GOV_SCHEDUTIL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/idle.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/sd_flags.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/klist.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pm.h \
    $(wildcard include/config/VT_CONSOLE_SLEEP) \
    $(wildcard include/config/CXL_SUSPEND) \
    $(wildcard include/config/PM_CLK) \
    $(wildcard include/config/PM_GENERIC_DOMAINS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/device/bus.h \
    $(wildcard include/config/ACPI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/device/class.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/device/driver.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/device.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pm_wakeup.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bio.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mempool.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/blkzoned.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sbitmap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kthread.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/syscalls.h \
    $(wildcard include/config/CLONE_BACKWARDS) \
    $(wildcard include/config/CLONE_BACKWARDS3) \
    $(wildcard include/config/ARCH_SPLIT_ARG64) \
    $(wildcard include/config/OLD_SIGSUSPEND) \
    $(wildcard include/config/OLD_SIGSUSPEND3) \
    $(wildcard include/config/ADVISE_SYSCALLS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/trace/syscall.h \
    $(wildcard include/config/HAVE_SYSCALL_TRACEPOINTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/tracepoint.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/static_call.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cpu.h \
    $(wildcard include/config/PM_SLEEP_SMP) \
    $(wildcard include/config/PM_SLEEP_SMP_NONZERO_CPU) \
    $(wildcard include/config/ARCH_HAS_CPU_FINALIZE_INIT) \
    $(wildcard include/config/CPU_MITIGATIONS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/node.h \
    $(wildcard include/config/HMEM_REPORTING) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cpuhotplug.h \
    $(wildcard include/config/HOTPLUG_CORE_SYNC_DEAD) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cpu_smt.h \
    $(wildcard include/config/HOTPLUG_SMT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/trace_events.h \
    $(wildcard include/config/DYNAMIC_EVENTS) \
    $(wildcard include/config/KPROBE_EVENTS) \
    $(wildcard include/config/UPROBE_EVENTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ring_buffer.h \
    $(wildcard include/config/HAVE_64BIT_ALIGNED_ACCESS) \
    $(wildcard include/config/RING_BUFFER_ALLOW_SWAP) \
    $(wildcard include/config/RING_BUFFER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/seq_file.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/string_helpers.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ctype.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/string_choices.h \
  arch/arm64/include/generated/asm/local.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/local.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/trace_mmap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/trace_seq.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/seq_buf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/perf_event.h \
    $(wildcard include/config/CGROUP_PERF) \
    $(wildcard include/config/GUEST_PERF_EVENTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/perf_event.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/bpf_perf_event.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/bpf_perf_event.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/perf_event.h \
  arch/arm64/include/generated/asm/local64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/local64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irq_work.h \
    $(wildcard include/config/IRQ_WORK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/irq_work.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/jump_label_ratelimit.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/perf_regs.h \
    $(wildcard include/config/HAVE_PERF_REGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/perf_regs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cgroup.h \
    $(wildcard include/config/DEBUG_CGROUP_REF) \
    $(wildcard include/config/CGROUP_CPUACCT) \
    $(wildcard include/config/SOCK_CGROUP_DATA) \
    $(wildcard include/config/CGROUP_DATA) \
    $(wildcard include/config/CGROUP_BPF) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/cgroupstats.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/taskstats.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/user_namespace.h \
    $(wildcard include/config/INOTIFY_USER) \
    $(wildcard include/config/FANOTIFY) \
    $(wildcard include/config/PERSISTENT_KEYRINGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kernel_stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cgroup-defs.h \
    $(wildcard include/config/CGROUP_NET_CLASSID) \
    $(wildcard include/config/CGROUP_NET_PRIO) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/u64_stats_sync.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bpf-cgroup-defs.h \
    $(wildcard include/config/BPF_LSM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/psi_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cgroup_subsys.h \
    $(wildcard include/config/CGROUP_DEVICE) \
    $(wildcard include/config/CGROUP_FREEZER) \
    $(wildcard include/config/CGROUP_HUGETLB) \
    $(wildcard include/config/CGROUP_PIDS) \
    $(wildcard include/config/CGROUP_RDMA) \
    $(wildcard include/config/CGROUP_MISC) \
    $(wildcard include/config/CGROUP_DEBUG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cgroup_refcnt.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/security.h \
    $(wildcard include/config/SECURITY_NETWORK) \
    $(wildcard include/config/SECURITY_INFINIBAND) \
    $(wildcard include/config/SECURITY_NETWORK_XFRM) \
    $(wildcard include/config/SECURITY_PATH) \
    $(wildcard include/config/SECURITYFS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kernel_read_file.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/file.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sockptr.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/suspend.h \
    $(wildcard include/config/VT) \
    $(wildcard include/config/SUSPEND) \
    $(wildcard include/config/HIBERNATION) \
    $(wildcard include/config/HIBERNATION_SNAPSHOT_DEV) \
    $(wildcard include/config/PM_SLEEP_DEBUG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/swap.h \
    $(wildcard include/config/THP_SWAP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/memcontrol.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/page_counter.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/vmpressure.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/eventfd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/eventfd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/writeback.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/flex_proportions.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/backing-dev-defs.h \
    $(wildcard include/config/DEBUG_FS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pagemap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hugetlb_inline.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/mempolicy.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/freezer.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/siphash.h \
    $(wildcard include/config/HAVE_EFFICIENT_UNALIGNED_ACCESS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched/isolation.h \
    $(wildcard include/config/CPU_ISOLATION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/tick.h \
    $(wildcard include/config/GENERIC_CLOCKEVENTS) \
    $(wildcard include/config/TICK_ONESHOT) \
    $(wildcard include/config/GENERIC_CLOCKEVENTS_BROADCAST) \
    $(wildcard include/config/NO_HZ_COMMON) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/clockchips.h \
    $(wildcard include/config/ARCH_HAS_TICK_BROADCAST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/clocksource.h \
    $(wildcard include/config/ARCH_CLOCKSOURCE_DATA) \
    $(wildcard include/config/GENERIC_GETTIMEOFDAY) \
    $(wildcard include/config/CLOCKSOURCE_WATCHDOG) \
    $(wildcard include/config/ARCH_CLOCKSOURCE_INIT) \
    $(wildcard include/config/TIMER_PROBE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/of.h \
    $(wildcard include/config/OF_DYNAMIC) \
    $(wildcard include/config/SPARC) \
    $(wildcard include/config/OF_PROMTREE) \
    $(wildcard include/config/OF_KOBJ) \
    $(wildcard include/config/OF_NUMA) \
    $(wildcard include/config/OF_OVERLAY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/mod_devicetable.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/mei.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/mei_uuid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/property.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/clocksource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/vdso/clocksource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/clocksource.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/crypto/chacha.h \
    $(wildcard include/config/CRYPTO_ARCH_HAVE_LIB_CHACHA) \
  arch/arm64/include/generated/asm/unaligned.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/unaligned.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/unaligned/packed_struct.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/crypto/blake2s.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/archrandom.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/arm-smccc.h \
    $(wildcard include/config/HAVE_ARM_SMCCC) \
    $(wildcard include/config/ARM) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/args.h \

drivers/char/random.o: $(deps_drivers/char/random.o)

$(deps_drivers/char/random.o):
#SYMVER rng_is_initialized 0x3a4f9d28
#SYMVER wait_for_random_bytes 0x742578a5
#SYMVER get_random_bytes 0x41ed3709
#SYMVER get_random_u8 0x9858f364
#SYMVER get_random_u16 0x044f0ad9
#SYMVER get_random_u32 0xd36dc10c
#SYMVER get_random_u64 0xe3ff2c41
#SYMVER __get_random_u32_below 0xfba7a5f5
#SYMVER add_device_randomness 0xd66c8184
#SYMVER add_hwgenerator_randomness 0xc64fd66a
#SYMVER add_interrupt_randomness 0x16dfbf36
#SYMVER add_input_randomness 0x3cd06035
#SYMVER add_disk_randomness 0x09626c97
