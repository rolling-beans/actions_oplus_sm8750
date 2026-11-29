savedcmd_lib/zstd/zstd_compress_module.o := clang -Wp,-MMD,lib/zstd/.zstd_compress_module.o.d -nostdinc -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include -I./arch/arm64/include/generated -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include -I./include -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi -I./arch/arm64/include/generated/uapi -I/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi -I./include/generated/uapi -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler-version.h -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kconfig.h -include /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler_types.h -D__KERNEL__ --target=aarch64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -mlittle-endian -DKASAN_SHADOW_SCALE_SHIFT= -fmacro-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/= -Werror -std=gnu11 -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -mgeneral-regs-only -DCONFIG_CC_HAS_K_CONSTRAINT=1 -Wno-psabi -fasynchronous-unwind-tables -mbranch-protection=pac-ret -Wa,-march=armv8.5-a -DARM64_ASM_ARCH='"armv8.5-a"' -ffixed-x18 -DKASAN_SHADOW_SCALE_SHIFT= -fno-delete-null-pointer-checks -O2 -fvectorize -funroll-loops -mllvm -polly -mllvm -polly-run-inliner -mllvm -polly-ast-use-context -mllvm -polly-detect-keep-going -mllvm -polly-invariant-load-hoisting -mllvm -polly-vectorizer=stripmine -mllvm -polly-loopfusion-greedy=1 -mllvm -polly-reschedule=1 -mllvm -polly-postopts=1 -mllvm -polly-num-threads=0 -mllvm -polly-omp-backend=LLVM -mllvm -polly-scheduling=dynamic -mllvm -polly-scheduling-chunksize=1 -fstack-protector-strong -fno-omit-frame-pointer -fno-optimize-sibling-calls -ftrivial-auto-var-init=zero -fno-stack-clash-protection -fno-lto -flto=thin -fsplit-lto-unit -fvisibility=default -fsanitize=kcfi -falign-functions=4 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=return-type -Werror=strict-prototypes -Wno-format-security -Wno-trigraphs -Wno-frame-address -Wno-address-of-packed-member -Wframe-larger-than=2048 -Wno-gnu -Wno-unused-but-set-variable -Wno-unused-const-variable -Wvla -Wno-pointer-sign -Wcast-function-type -Wimplicit-fallthrough -Werror=date-time -Werror=incompatible-pointer-types -Wenum-conversion -Wno-unused-but-set-variable -Wno-unused-const-variable -Wno-format-overflow -Wno-format-truncation -Wno-pointer-to-enum-cast -Wno-tautological-constant-out-of-range-compare -Wno-unaligned-access -Wno-cast-function-type-strict -Wno-enum-compare-conditional -Wno-missing-field-initializers -Wno-type-limits -Wno-shift-negative-value -Wno-enum-enum-conversion -Wno-initializer-overrides -Wno-sign-compare -g -gdwarf-5 -gz=zstd -O2 -pipe -Wno-error -Wno-implicit-function-declaration -Wno-implicit-int -Wno-default-const-init-var-unsafe -Wno-format -Wno-unknown-warning-option -mcpu=oryon-1 -fdebug-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -fmacro-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -ffile-prefix-map=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750=. -mstack-protector-guard=sysreg -mstack-protector-guard-reg=sp_el0 -mstack-protector-guard-offset=1568  -fsanitize=array-bounds -fsanitize=local-bounds -fsanitize-undefined-trap-on-error  -fdebug-info-for-profiling -mllvm -enable-fs-discriminator=true -mllvm -improved-fs-discriminator=true -fprofile-sample-use=/home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel.afdo -I /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd -I ./lib/zstd    -DKBUILD_MODFILE='"lib/zstd/zstd_compress"' -DKBUILD_BASENAME='"zstd_compress_module"' -DKBUILD_MODNAME='"zstd_compress"' -D__KBUILD_MODNAME=kmod_zstd_compress -c -o lib/zstd/zstd_compress_module.o /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/zstd_compress_module.c  

source_lib/zstd/zstd_compress_module.o := /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/zstd_compress_module.c

deps_lib/zstd/zstd_compress_module.o := \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kernel.h \
    $(wildcard include/config/PREEMPT_VOLUNTARY_BUILD) \
    $(wildcard include/config/PREEMPT_DYNAMIC) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_CALL) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_KEY) \
    $(wildcard include/config/PREEMPT_) \
    $(wildcard include/config/DEBUG_ATOMIC_SLEEP) \
    $(wildcard include/config/SMP) \
    $(wildcard include/config/MMU) \
    $(wildcard include/config/PROVE_LOCKING) \
    $(wildcard include/config/TRACING) \
    $(wildcard include/config/FTRACE_MCOUNT_RECORD) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stdarg.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/align.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/const.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/array_size.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/compiler.h \
    $(wildcard include/config/TRACE_BRANCH_PROFILING) \
    $(wildcard include/config/PROFILE_ALL_BRANCHES) \
    $(wildcard include/config/OBJTOOL) \
    $(wildcard include/config/64BIT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/rwonce.h \
    $(wildcard include/config/LTO) \
    $(wildcard include/config/AS_HAS_LDAPR) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/alternative-macros.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/bits.h \
  arch/arm64/include/generated/asm/cpucaps.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/insn-def.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/brk-imm.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stringify.h \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/rwonce.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-checks.h \
    $(wildcard include/config/KASAN_GENERIC) \
    $(wildcard include/config/KASAN_SW_TAGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kcsan-checks.h \
    $(wildcard include/config/KCSAN) \
    $(wildcard include/config/KCSAN_WEAK_MEMORY) \
    $(wildcard include/config/KCSAN_IGNORE_ATOMICS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/limits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/linkage.h \
    $(wildcard include/config/ARCH_USE_SYM_ANNOTATIONS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/export.h \
    $(wildcard include/config/MODVERSIONS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/linkage.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/container_of.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/build_bug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bitops.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/overflow.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/typecheck.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/kernel.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sysinfo.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/generic-non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/barrier.h \
    $(wildcard include/config/ARM64_PSEUDO_NMI) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/barrier.h \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cmpxchg.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/lse.h \
    $(wildcard include/config/ARM64_LSE_ATOMICS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/atomic_ll_sc.h \
    $(wildcard include/config/CC_HAS_K_CONSTRAINT) \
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
    $(wildcard include/config/KMSAN) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/instrumented-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/instrumented-lock.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/non-instrumented-non-atomic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/le.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/byteorder.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/byteorder/little_endian.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/byteorder/little_endian.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/swab.h \
  arch/arm64/include/generated/uapi/asm/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/swab.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/byteorder/generic.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bitops/ext2-atomic-setbit.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/hex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kstrtox.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/log2.h \
    $(wildcard include/config/ARCH_HAS_ILOG2_U32) \
    $(wildcard include/config/ARCH_HAS_ILOG2_U64) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/math.h \
  arch/arm64/include/generated/asm/div64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/div64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/minmax.h \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kern_levels.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ratelimit_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/param.h \
    $(wildcard include/config/HZ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/param.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/spinlock_types_raw.h \
    $(wildcard include/config/DEBUG_SPINLOCK) \
    $(wildcard include/config/DEBUG_LOCK_ALLOC) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/spinlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qspinlock_types.h \
    $(wildcard include/config/NR_CPUS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/qrwlock_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/lockdep_types.h \
    $(wildcard include/config/PROVE_RAW_LOCK_NESTING) \
    $(wildcard include/config/LOCKDEP) \
    $(wildcard include/config/LOCK_STAT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/once_lite.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sprintf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/static_call_types.h \
    $(wildcard include/config/HAVE_STATIC_CALL) \
    $(wildcard include/config/HAVE_STATIC_CALL_INLINE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/instruction_pointer.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/module.h \
    $(wildcard include/config/SYSFS) \
    $(wildcard include/config/MODULES_TREE_LOOKUP) \
    $(wildcard include/config/LIVEPATCH) \
    $(wildcard include/config/STACKTRACE_BUILD_ID) \
    $(wildcard include/config/ARCH_USES_CFI_TRAPS) \
    $(wildcard include/config/GENERIC_BUG) \
    $(wildcard include/config/KALLSYMS) \
    $(wildcard include/config/TRACEPOINTS) \
    $(wildcard include/config/TREE_SRCU) \
    $(wildcard include/config/BPF_EVENTS) \
    $(wildcard include/config/DEBUG_INFO_BTF_MODULES) \
    $(wildcard include/config/JUMP_LABEL) \
    $(wildcard include/config/EVENT_TRACING) \
    $(wildcard include/config/KPROBES) \
    $(wildcard include/config/KUNIT) \
    $(wildcard include/config/MODULE_UNLOAD) \
    $(wildcard include/config/MITIGATION_ITS) \
    $(wildcard include/config/CONSTRUCTORS) \
    $(wildcard include/config/FUNCTION_ERROR_INJECTION) \
    $(wildcard include/config/RETPOLINE) \
    $(wildcard include/config/MODULE_SIG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/list.h \
    $(wildcard include/config/LIST_HARDENED) \
    $(wildcard include/config/DEBUG_LIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/poison.h \
    $(wildcard include/config/ILLEGAL_POINTER_VALUE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/stat.h \
    $(wildcard include/config/COMPAT) \
  arch/arm64/include/generated/uapi/asm/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/stat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time.h \
    $(wildcard include/config/POSIX_TIMERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cache.h \
    $(wildcard include/config/ARCH_HAS_CACHE_LINE_SIZE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cache.h \
    $(wildcard include/config/KASAN_HW_TAGS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-enabled.h \
    $(wildcard include/config/KASAN) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/static_key.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/jump_label.h \
    $(wildcard include/config/HAVE_ARCH_JUMP_LABEL_RELATIVE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/jump_label.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/insn.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cputype.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/sysreg.h \
    $(wildcard include/config/BROKEN_GAS_INST) \
    $(wildcard include/config/ARM64_PA_BITS_52) \
    $(wildcard include/config/ARM64_4K_PAGES) \
    $(wildcard include/config/ARM64_16K_PAGES) \
    $(wildcard include/config/ARM64_64K_PAGES) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/kasan-tags.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/gpr-num.h \
  arch/arm64/include/generated/asm/sysreg-defs.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bitfield.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/mte-def.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/math64.h \
    $(wildcard include/config/ARCH_SUPPORTS_INT128) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/math64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time64.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/time.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/time_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/time32.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/arch_timer.h \
    $(wildcard include/config/ARM_ARCH_TIMER_OOL_WORKAROUND) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/hwcap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/hwcap.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/cpufeature.h \
    $(wildcard include/config/ARM64_PAN) \
    $(wildcard include/config/ARM64_SW_TTBR0_PAN) \
    $(wildcard include/config/ARM64_SVE) \
    $(wildcard include/config/ARM64_SME) \
    $(wildcard include/config/ARM64_CNP) \
    $(wildcard include/config/ARM64_MTE) \
    $(wildcard include/config/ARM64_DEBUG_PRIORITY_MASKING) \
    $(wildcard include/config/ARM64_BTI) \
    $(wildcard include/config/ARM64_TLB_RANGE) \
    $(wildcard include/config/ARM64_PA_BITS) \
    $(wildcard include/config/ARM64_HW_AFDBM) \
    $(wildcard include/config/ARM64_AMU_EXTN) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bug.h \
    $(wildcard include/config/BUG_ON_DATA_CORRUPTION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/bug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/asm-bug.h \
    $(wildcard include/config/DEBUG_BUGVERBOSE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/bug.h \
    $(wildcard include/config/BUG) \
    $(wildcard include/config/GENERIC_BUG_RELATIVE_POINTERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/instrumentation.h \
    $(wildcard include/config/NOINSTR_VALIDATION) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/smp.h \
    $(wildcard include/config/UP_LATE_INIT) \
    $(wildcard include/config/DEBUG_PREEMPT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/errno.h \
  arch/arm64/include/generated/uapi/asm/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/errno.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/asm-generic/errno-base.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cpumask.h \
    $(wildcard include/config/FORCE_NR_CPUS) \
    $(wildcard include/config/HOTPLUG_CPU) \
    $(wildcard include/config/DEBUG_PER_CPU_MAPS) \
    $(wildcard include/config/CPUMASK_OFFSTACK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/threads.h \
    $(wildcard include/config/BASE_SMALL) \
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
    $(wildcard include/config/GENERIC_ENTRY) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/gfp_types.h \
    $(wildcard include/config/CMA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/numa.h \
    $(wildcard include/config/NODES_SHIFT) \
    $(wildcard include/config/NUMA_KEEP_MEMINFO) \
    $(wildcard include/config/NUMA) \
    $(wildcard include/config/HAVE_ARCH_NODE_DEV_GROUP) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/smp_types.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/llist.h \
    $(wildcard include/config/ARCH_HAVE_NMI_SAFE_CMPXCHG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/preempt.h \
    $(wildcard include/config/PREEMPT_RT) \
    $(wildcard include/config/PREEMPT_COUNT) \
    $(wildcard include/config/TRACE_PREEMPT_TOGGLE) \
    $(wildcard include/config/PREEMPTION) \
    $(wildcard include/config/PREEMPT_NOTIFIERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/cleanup.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/preempt.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/thread_info.h \
    $(wildcard include/config/THREAD_INFO_IN_TASK) \
    $(wildcard include/config/HAVE_ARCH_WITHIN_STACK_FRAMES) \
    $(wildcard include/config/HARDENED_USERCOPY) \
    $(wildcard include/config/SH) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/restart_block.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/current.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/thread_info.h \
    $(wildcard include/config/SHADOW_CALL_STACK) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/memory.h \
    $(wildcard include/config/ARM64_VA_BITS) \
    $(wildcard include/config/KASAN_SHADOW_OFFSET) \
    $(wildcard include/config/VMAP_STACK) \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/smp.h \
    $(wildcard include/config/ARM64_ACPI_PARKING_PROTOCOL) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/percpu.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/percpu.h \
    $(wildcard include/config/HAVE_SETUP_PER_CPU_AREA) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/percpu-defs.h \
    $(wildcard include/config/DEBUG_FORCE_WEAK_PER_CPU) \
    $(wildcard include/config/AMD_MEM_ENCRYPT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/clocksource/arm_arch_timer.h \
    $(wildcard include/config/ARM_ARCH_TIMER) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timecounter.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/timex.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time32.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/vdso/time.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/compat.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/compat.h \
    $(wildcard include/config/COMPAT_FOR_U64_ALIGNMENT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/sched.h \
    $(wildcard include/config/HMBIRD_SCHED) \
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
    $(wildcard include/config/CGROUP_SCHED) \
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
    $(wildcard include/config/PERF_EVENTS) \
    $(wildcard include/config/NUMA_BALANCING) \
    $(wildcard include/config/RSEQ) \
    $(wildcard include/config/SCHED_MM_CID) \
    $(wildcard include/config/FAULT_INJECTION) \
    $(wildcard include/config/LATENCYTOP) \
    $(wildcard include/config/FUNCTION_GRAPH_TRACER) \
    $(wildcard include/config/KCOV) \
    $(wildcard include/config/UPROBES) \
    $(wildcard include/config/BCACHE) \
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
    $(wildcard include/config/PREEMPT_NONE) \
    $(wildcard include/config/PREEMPT_VOLUNTARY) \
    $(wildcard include/config/PREEMPT) \
    $(wildcard include/config/MEMBARRIER) \
    $(wildcard include/config/DEBUG_RSEQ) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/uapi/linux/sched.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/pid.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rculist.h \
    $(wildcard include/config/PROVE_RCU_LIST) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/rcupdate.h \
    $(wildcard include/config/TINY_RCU) \
    $(wildcard include/config/RCU_STRICT_GRACE_PERIOD) \
    $(wildcard include/config/RCU_LAZY) \
    $(wildcard include/config/TASKS_RCU_GENERIC) \
    $(wildcard include/config/RCU_STALL_COMMON) \
    $(wildcard include/config/KVM_XFER_TO_GUEST_WORK) \
    $(wildcard include/config/RCU_NOCB_CPU) \
    $(wildcard include/config/TASKS_RUDE_RCU) \
    $(wildcard include/config/TREE_RCU) \
    $(wildcard include/config/DEBUG_OBJECTS_RCU_HEAD) \
    $(wildcard include/config/PROVE_RCU) \
    $(wildcard include/config/ARCH_WEAK_RELEASE_ACQUIRE) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/irqflags.h \
    $(wildcard include/config/IRQSOFF_TRACER) \
    $(wildcard include/config/PREEMPT_TRACER) \
    $(wildcard include/config/DEBUG_IRQFLAGS) \
    $(wildcard include/config/TRACE_IRQFLAGS_SUPPORT) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/irqflags.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/ptrace.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/uapi/asm/sve_context.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/bottom_half.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/lockdep.h \
    $(wildcard include/config/DEBUG_LOCKING_API_SELFTESTS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/arch/arm64/include/asm/processor.h \
    $(wildcard include/config/KUSER_HELPERS) \
    $(wildcard include/config/ARM64_FORCE_52BIT) \
    $(wildcard include/config/HAVE_HW_BREAKPOINT) \
    $(wildcard include/config/ARM64_TAGGED_ADDR_ABI) \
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
    $(wildcard include/config/VMGENID) \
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
    $(wildcard include/config/WQ_WATCHDOG) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/timer.h \
    $(wildcard include/config/DEBUG_OBJECTS_TIMERS) \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/ktime.h \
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
    $(wildcard include/config/SYSCTL) \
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
    $(wildcard include/config/BLOCK) \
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
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/zstd.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/zstd_errors.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/zstd_lib.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/zstd_deps.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/zstd_internal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/compiler.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/portability_macros.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/cpu.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/mem.h \
  arch/arm64/include/generated/asm/unaligned.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/asm-generic/unaligned.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/unaligned/packed_struct.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/debug.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/error_private.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/fse.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/bitstream.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/bits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/common/huf.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/include/linux/xxhash.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/zstd_compress_internal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/zstd_internal.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/zstd_cwksp.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/allocations.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/zstd_deps.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/compiler.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/portability_macros.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/../common/bits.h \
  /home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/kernel_workspace/common/lib/zstd/compress/zstd_preSplit.h \

lib/zstd/zstd_compress_module.o: $(deps_lib/zstd/zstd_compress_module.o)

$(deps_lib/zstd/zstd_compress_module.o):
#SYMVER zstd_min_clevel 0x4f20d80b
#SYMVER zstd_max_clevel 0x665e2513
#SYMVER zstd_default_clevel 0xbc630e8b
#SYMVER zstd_compress_bound 0xb80b4a18
#SYMVER zstd_get_params 0x6315c42c
#SYMVER zstd_get_cparams 0x5c931650
#SYMVER zstd_cctx_set_param 0x71e960bf
#SYMVER zstd_cctx_workspace_bound 0xbe6a8c96
#SYMVER zstd_cctx_workspace_bound_with_ext_seq_prod 0x24d68df4
#SYMVER zstd_cstream_workspace_bound_with_ext_seq_prod 0x4b664c30
#SYMVER zstd_init_cctx 0x477f25a4
#SYMVER zstd_create_cctx_advanced 0xef7ca9a8
#SYMVER zstd_free_cctx 0x892eee26
#SYMVER zstd_create_cdict_byreference 0x6eb92bfb
#SYMVER zstd_free_cdict 0xcb3d63da
#SYMVER zstd_compress_cctx 0xc752ed9d
#SYMVER zstd_compress_using_cdict 0xe3ae8a15
#SYMVER zstd_cstream_workspace_bound 0x9d26675e
#SYMVER zstd_init_cstream 0x57e0d54d
#SYMVER zstd_reset_cstream 0xb5c2062b
#SYMVER zstd_compress_stream 0x98a7897c
#SYMVER zstd_flush_stream 0xa873a01c
#SYMVER zstd_end_stream 0x42551a1a
#SYMVER zstd_register_sequence_producer 0x79e82811
#SYMVER zstd_compress_sequences_and_literals 0x82e1ef31
