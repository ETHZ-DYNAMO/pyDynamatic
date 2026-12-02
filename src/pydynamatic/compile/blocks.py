from pathlib import Path

from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


def copy_c_source(paths: Paths, kernel_name: str):
    """Copies <kernel_name>.c from 'paths.src_dir' into 'paths.comp_dir'.

    Returns the location of the copy.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    c_copy = paths.comp_dir / f"{kernel_name}.c"

    # - With -p, mkdir also creates the output folder
    #   if the output folder does not exist.
    # - With -p, mkdir does not fail if the comp folder already exists.
    exec_cmd(f'mkdir -p "{paths.comp_dir}"')

    exec_cmd(f'cp "{c_source}" "{c_copy}"')

    return c_copy


def exec_source_rewriter(paths: Paths, c_file: Path):
    """Rewrites && and || in 'c_file' so that && and || do not short-circuit."""

    exec_cmd(f"""
        "{paths.source_rewriter}" "{c_file}"
        --
        -I "{paths.include_dir}"
        -I "{paths.src_dir}"
        -I "{paths.clang_headers_dir}"
    """)


def compile_c_to_llvm_ir(paths: Paths, c_file: Path):
    """Compiles 'c_file' to LLVM IR,
    and prepares the LLVM IR for translation to MLIR.

    Each step writes its own .ll file in 'paths.comp_dir'.
    Returns the location of the last .ll file.
    """

    clang_ll = paths.comp_dir / "clang.ll"
    optimized_ll = paths.comp_dir / "clang.opt.ll"
    partitioned_ll = paths.comp_dir / "clang.opt.part.ll"
    dependency_ll = paths.comp_dir / "clang.opt.part.dep.ll"
    canonicalized_ll = paths.comp_dir / "clang.opt.part.dep.canon.ll"

    # - With -ffp-contract=off, clang does not create
    #   fused multiply-add instructions.
    exec_cmd(f"""
        "{paths.clang}" -O0 -funroll-loops -S -emit-llvm "{c_file}"
        -I "{paths.include_dir}"
        -I "{paths.src_dir}"
        -I "{paths.clang_headers_dir}"
        -Werror=uninitialized
        -Werror=shadow
        -fplugin="{paths.dyn_pragmas_plugin}"
        -Xclang
        -ffp-contract=off
        -o "{clang_ll}"
    """)

    # - clang marks each function with optnone and noinline.
    # - With optnone and noinline on a function,
    #   the passes below do not change the function.
    # - We use sed to remove optnone and noinline.
    exec_cmd(f'sed -i "s/optnone//g" "{clang_ll}"')
    exec_cmd(f'sed -i "s/noinline//g" "{clang_ll}"')

    # - We use sed to remove the 'target datalayout' line
    #   and the 'target triple' line.
    # - The translation to MLIR does not accept these two lines.
    exec_cmd(f'sed -i "s/^target datalayout = .*$//g" "{clang_ll}"')
    exec_cmd(f'sed -i "s/^target triple = .*$//g" "{clang_ll}"')

    # - Standard LLVM optimizations.
    passes = ",".join([
        "inline",
        "mem2reg",
        "consthoist",
        "instcombine<max-iterations=1000>",
        "gvn",
        "function(loop-mssa(licm<no-allowspeculation>))",
        "function(loop(loop-idiom,indvars,loop-deletion))",
        "simplifycfg",
        "loop-rotate",
        "simplifycfg",
        "sink",
        "lower-switch",
        "simplifycfg",
        "instsimplify",
        "simplifycfg",
        "adce",
    ])

    exec_cmd(f"""
        "{paths.opt}" -S
        -passes="{passes}"
        "{clang_ll}"
        -o "{optimized_ll}"
    """)

    # - Split arrays into separate memories,
    #   where the array partition pragma requests the split.
    exec_cmd(f"""
        "{paths.opt}" -S
        -load-pass-plugin "{paths.array_partition_plugin}"
        -passes="array-partition"
        -polly-process-unprofitable
        "{optimized_ll}"
        -o "{partitioned_ll}"
    """)

    # - Mark which memory operations depend on each other.
    # - Without -polly-process-unprofitable,
    #   polly ignores certain small loops.
    exec_cmd(f"""
        "{paths.opt}" -S
        -load-pass-plugin "{paths.mem_dep_analysis_plugin}"
        -passes="mem-dep-analysis"
        -polly-process-unprofitable
        "{partitioned_ll}"
        -o "{dependency_ll}"
    """)

    # - Collapse each chain of GEPs that computes a memory address
    #   into a single GEP.
    exec_cmd(f"""
        "{paths.opt}" -S
        -load-pass-plugin "{paths.canonicalize_geps_plugin}"
        -passes="canonicalize-geps"
        "{dependency_ll}"
        -o "{canonicalized_ll}"
    """)

    return canonicalized_ll


def exec_translate_llvm_to_std(paths: Paths, kernel_name: str, llvm_ir: Path):
    """Translates the kernel's function in 'llvm_ir' to MLIR,
    written to cf.mlir in 'paths.comp_dir'.

    Returns the location of cf.mlir.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    cf_mlir = paths.comp_dir / "cf.mlir"

    exec_cmd(f"""
        "{paths.translate_llvm_to_std}" "{llvm_ir}"
        -function-name "{kernel_name}"
        -csource "{c_source}"
        -dynamatic-path "{paths.dynamatic_dir}"
        -o "{cf_mlir}"
    """)

    return cf_mlir
