from enum import Enum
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


def transform_cf(paths: Paths, kernel_name: str, cf_mlir: Path):
    """Runs the cf-level transformations on 'cf_mlir'.

    Each step writes its own .mlir file in 'paths.comp_dir'.
    Returns the location of the last .mlir file.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    transformed_mlir = paths.comp_dir / "cf_transformed.mlir"
    consumed_markers_mlir = paths.comp_dir / "cf_consumed_pragmarkers.mlir"
    marked_mlir = paths.comp_dir / "cf_transformed_mem_interface_marked.mlir"

    # - With --drop-unlisted-functions, dynamatic-opt removes
    #   each function that is not listed in 'function-names'.
    # - With --arith-reduce-strength,
    #   dynamatic-opt replaces a multiplication with a chain of adders,
    #   if the chain has at most 'max-adder-depth-mul' adders.
    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{cf_mlir}"
        --allow-unregistered-dialect
        --drop-unlisted-functions="function-names={kernel_name}"
        --func-set-arg-names="source={c_source}"
        --flatten-memref-row-major
        --canonicalize
        --arith-reduce-strength="max-adder-depth-mul=3"
        --push-constants
        --sort-blocks-rpo
        -o "{transformed_mlir}"
    """)

    # - Move the attributes of each marker operation
    #   onto the operation that produces the input of the marker operation.
    # - Then remove each marker operation.
    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{transformed_mlir}"
        --allow-unregistered-dialect
        --consume-producer-output-attr-marker
        -o "{consumed_markers_mlir}"
    """)

    # - Mark each memory access with the memory interface
    #   that the memory access connects to.
    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{consumed_markers_mlir}"
        --mark-memory-interfaces
        --sort-blocks-rpo
        -o "{marked_mlir}"
    """)

    return marked_mlir


def lower_cf_to_handshake(paths: Paths, cf_mlir: Path):
    """Lowers the cf-level MLIR in 'cf_mlir' to handshake level,
    written to handshake.mlir in 'paths.comp_dir'.

    Returns the location of handshake.mlir.
    """

    handshake_mlir = paths.comp_dir / "handshake.mlir"

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{cf_mlir}"
        --func-maximize-ssa
        --lower-cf-to-handshake
        -o "{handshake_mlir}"
    """)

    return handshake_mlir


def transform_handshake(paths: Paths, handshake_mlir: Path):
    """Runs the handshake-level transformations on 'handshake_mlir',
    written to handshake_transformed.mlir in 'paths.comp_dir'.

    Returns the location of handshake_transformed.mlir.
    """

    transformed_mlir = paths.comp_dir / "handshake_transformed.mlir"

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{handshake_mlir}"
        --handshake-deactivate-mem-dependencies
        --handshake-replace-memory-interfaces
        --handshake-remove-unused-memrefs
        --handshake-optimize-bitwidths
        --handshake-materialize
        --handshake-infer-basic-blocks
        -o "{transformed_mlir}"
    """)

    return transformed_mlir


# - We write a value of 'FpUnitsGenerator' after "impl="
#   in --handshake-set-unit-impl-attr.
#   e.g. the value of FpUnitsGenerator.FLOPOCO is "flopoco",
#   and we write: impl=flopoco
class FpUnitsGenerator(Enum):
    FLOPOCO = "flopoco"
    VIVADO = "vivado"


def place_buffers_on_merges(
    paths: Paths,
    handshake_mlir: Path,
    clock_period: float,
    fp_units_generator: FpUnitsGenerator,
):
    """Places buffers after each merge in 'handshake_mlir',
    written to handshake_buffered.mlir in 'paths.comp_dir'.

    - on-merges is a naive buffering strategy.
    - A circuit that is buffered with on-merges has poor performance.
    - The other buffering algorithms produce circuits of superior quality.
    - The other buffering algorithms use MILP solvers,
      and so require a Gurobi license to use the Gurobi solver.
    - The other buffering algorithms can take much longer
      to produce a result.

    Returns the location of handshake_buffered.mlir.
    """

    buffered_mlir = paths.comp_dir / "handshake_buffered.mlir"

    unit_impl_attr = f"target-period={clock_period:.3f}"
    unit_impl_attr += f" timing-models={paths.components_json}"
    unit_impl_attr += f" impl={fp_units_generator.value}"

    place_buffers = "algorithm=on-merges"
    place_buffers += f" timing-models={paths.components_json}"

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{handshake_mlir}"
        --handshake-set-unit-impl-attr="{unit_impl_attr}"
        --handshake-set-buffering-properties="version=fpga20"
        --handshake-place-buffers="{place_buffers}"
        -o "{buffered_mlir}"
    """)

    return buffered_mlir


def make_handshake_export(paths: Paths, handshake_mlir: Path):
    """Runs the passes that follow buffer placement on 'handshake_mlir',
    written to handshake_export.mlir in 'paths.comp_dir'.

    Returns the location of handshake_export.mlir.
    """

    export_mlir = paths.comp_dir / "handshake_export.mlir"

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{handshake_mlir}"
        --handshake-spec-post-buffer
        --handshake-materialize
        --handshake-canonicalize
        --handshake-hoist-ext-instances
        -o "{export_mlir}"
    """)

    return export_mlir


def export_handshake_dot(paths: Paths, kernel_name: str, handshake_mlir: Path):
    """Exports the circuit in 'handshake_mlir' as a DOT graph,
    written to <kernel_name>.dot in 'paths.comp_dir'.
    Renders the DOT graph as <kernel_name>.png in 'paths.comp_dir'.
    """

    handshake_dot = paths.comp_dir / f"{kernel_name}.dot"
    handshake_png = paths.comp_dir / f"{kernel_name}.png"

    # - export-dot prints the DOT graph to the standard output.
    # - With 'stdout_file', we direct the DOT graph to 'handshake_dot'.
    exec_cmd(
        f"""
            "{paths.export_dot}" "{handshake_mlir}"
            --edge-style=spline
            --label-type=uname
        """,
        stdout_file=handshake_dot,
    )

    exec_cmd(f'dot -Tpng "{handshake_dot}" -o "{handshake_png}"')


def export_cfg_dot(paths: Paths, kernel_name: str, cf_mlir: Path):
    """Exports the control flow graph in 'cf_mlir' as a DOT graph,
    written to <kernel_name>_CFG.dot in 'paths.comp_dir'.
    Renders the DOT graph as <kernel_name>_CFG.png in 'paths.comp_dir'.
    """

    cfg_dot = paths.comp_dir / f"{kernel_name}_CFG.dot"
    cfg_png = paths.comp_dir / f"{kernel_name}_CFG.png"

    # - export-cfg prints the DOT graph to the standard output.
    # - With 'stdout_file', we direct the DOT graph to 'cfg_dot'.
    exec_cmd(f'"{paths.export_cfg}" "{cf_mlir}"', stdout_file=cfg_dot)

    exec_cmd(f'dot -Tpng "{cfg_dot}" -o "{cfg_png}"')


def lower_handshake_to_hw(paths: Paths, handshake_mlir: Path):
    """Lowers the handshake-level MLIR in 'handshake_mlir' to HW level,
    written to hw.mlir in 'paths.comp_dir'.

    Returns the location of hw.mlir.
    """

    hw_mlir = paths.comp_dir / "hw.mlir"

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{handshake_mlir}"
        --lower-handshake-to-hw="instrument-ii=0"
        -o "{hw_mlir}"
    """)

    return hw_mlir


def profile_cf(paths: Paths, kernel_name: str, cf_mlir: Path):
    """Profiles the kernel in 'cf_mlir'.

    - The kernel is run with the arguments that the main function
      of <kernel_name>.c passes to the kernel.
    - During the run, each transition from one basic block
      to another basic block is counted.
    - The counts are written to frequencies.csv in 'paths.comp_dir'.

    Returns the location of frequencies.csv.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    profiler_executable = paths.comp_dir / f"{kernel_name}-profile"
    profiler_inputs = paths.comp_dir / "profiler-inputs.txt"
    frequencies_csv = paths.comp_dir / "frequencies.csv"

    # - With -D PRINT_PROFILING_INFO, the main function of <kernel_name>.c
    #   prints each argument of the kernel before the call to the kernel.
    # - The code that prints the arguments is C++,
    #   so we compile <kernel_name>.c with clang++.
    exec_cmd(f"""
        "{paths.clangxx}" "{c_source}"
        -D PRINT_PROFILING_INFO
        -I "{paths.include_dir}"
        -Wno-deprecated
        -o "{profiler_executable}"
    """)

    # - With 'stdout_file', we direct the printed arguments
    #   to 'profiler_inputs'.
    exec_cmd(f'"{profiler_executable}"', stdout_file=profiler_inputs)

    # - exp-frequency-profiler prints the counts to the standard output.
    # - With 'stdout_file', we direct the counts to 'frequencies_csv'.
    exec_cmd(
        f"""
            "{paths.frequency_profiler}" "{cf_mlir}"
            --top-level-function="{kernel_name}"
            --input-args-file="{profiler_inputs}"
        """,
        stdout_file=frequencies_csv,
    )

    return frequencies_csv


# - We write a value of 'MilpAlgorithm' after "algorithm="
#   in --handshake-place-buffers.
#   e.g. the value of MilpAlgorithm.FPGA20 is "fpga20",
#   and we write: algorithm=fpga20
class MilpAlgorithm(Enum):
    FPGA20 = "fpga20"
    FPL22 = "fpl22"
    MAPBUF = "mapbuf"


# - We write a value of 'MilpSolver' after "solver="
#   in --handshake-place-buffers.
#   e.g. the value of MilpSolver.GUROBI is "gurobi",
#   and we write: solver=gurobi
class MilpSolver(Enum):
    GUROBI = "gurobi"
    CBC = "cbc"


def place_buffers_with_milp(
    paths: Paths,
    handshake_mlir: Path,
    frequencies_csv: Path,
    algorithm: MilpAlgorithm,
    solver: MilpSolver,
    timeout: int,
    clock_period: float,
    fp_units_generator: FpUnitsGenerator,
):
    """Places buffers in 'handshake_mlir' by solving MILPs,
    written to handshake_buffered.mlir in 'paths.comp_dir'.

    - 'algorithm' is the buffer placement algorithm.
    - 'solver' is the MILP solver.
    - With MilpSolver.GUROBI, a Gurobi license is required.
    - 'timeout' is the time limit for the solver on each MILP, in seconds.
    - 'frequencies_csv' is the location of the file
      that 'profile_cf' returns.

    Returns the location of handshake_buffered.mlir.
    """

    buffered_mlir = paths.comp_dir / "handshake_buffered.mlir"

    unit_impl_attr = f"target-period={clock_period:.3f}"
    unit_impl_attr += f" timing-models={paths.components_json}"
    unit_impl_attr += f" impl={fp_units_generator.value}"

    # - With dump-milp-models, dynamatic-opt writes each MILP model
    #   to a file in the working directory.
    # - Only "mapbuf" reads blif-files, lut-delay, lut-size
    #   and acyclic-type.
    # - 'algorithm.value' is the value of 'algorithm', e.g. "fpga20".
    # - 'solver.value' is the value of 'solver', e.g. "gurobi".
    place_buffers = f"algorithm={algorithm.value}"
    place_buffers += f" solver={solver.value}"
    place_buffers += f" frequencies={frequencies_csv}"
    place_buffers += f" timing-models={paths.components_json}"
    place_buffers += f" spec-timing-models={paths.spec_timing_json}"
    place_buffers += f" target-period={clock_period:.3f}"
    place_buffers += f" timeout={timeout}"
    place_buffers += " dump-milp-models"
    place_buffers += f" blif-files={paths.aig_dir}"
    place_buffers += " lut-delay=0.55"
    place_buffers += " lut-size=6"
    place_buffers += " acyclic-type"

    # - With 'working_dir', dynamatic-opt writes the MILP model files
    #   to 'paths.comp_dir'.
    exec_cmd(
        f"""
            "{paths.dynamatic_opt}" "{handshake_mlir}"
            --handshake-set-unit-impl-attr="{unit_impl_attr}"
            --handshake-set-buffering-properties="version=fpga20"
            --handshake-place-buffers="{place_buffers}"
            --handshake-size-select-depth
            -o "{buffered_mlir}"
        """,
        working_dir=paths.comp_dir,
    )

    return buffered_mlir


def get_banba_arch_pass(
    array_name: str,
    shared_qs: bool,
    ld_q_depth: int,
    st_q_depth: int,
    ga_fifo_depth: int,
    ld_port_addr_fifo_depths: list[int],
    ld_port_data_fifo_depths: list[int],
    st_port_addr_fifo_depths: list[int],
    st_port_data_fifo_depths: list[int],
):
    """Creates the dynamatic-opt pass
    that sets the Banba architectural configuration of one LSQ.

    - An LSQ that has a Banba architectural configuration
      is generated by Banba.
    - 'array_name' is the name of the array that the LSQ serves.
    - For an array that is declared inside the kernel,
      'array_name' must be the name of the RAM operation of the array.
    - With 'shared_qs' True, resource sharing is applied
      to the internal queues of the LSQ.
    - With 'shared_qs' False, each load operation
      and each store operation has its own queue.
    - 'ld_q_depth' is the depth of the load queue.
    - 'st_q_depth' is the depth of the store queue.
    - 'ga_fifo_depth' is the depth of the FIFO of the group allocator,
      which buffers the group_init handshake.
    - With 'ga_fifo_depth' 0, the group allocator has no FIFO.
    - 'ld_port_addr_fifo_depths' holds one depth for each load port:
      the depth of the FIFO that buffers the load address of the load port.
    - 'ld_port_data_fifo_depths' holds one depth for each load port:
      the depth of the FIFO that buffers the load data of the load port.
    - 'st_port_addr_fifo_depths' holds one depth for each store port:
      the depth of the FIFO that buffers the store address of the store port.
    - 'st_port_data_fifo_depths' holds one depth for each store port:
      the depth of the FIFO that buffers the store data of the store port.
    - With a depth of 0, the port has no FIFO.

    Returns the pass, which 'exec_dynamatic_opt' runs.
    """

    # - The pass reads sharedQs as "true" or "false",
    #   so we write 'shared_qs' in lower case.
    arch = f"sharedQs={str(shared_qs).lower()}"
    arch += f",ldQDepth={ld_q_depth}"
    arch += f",stQDepth={st_q_depth}"
    arch += f",gaFifoDepth={ga_fifo_depth}"

    # - The pass reads a list of depths as "[1,0]":
    #   the depths separated by commas, inside square brackets.
    # - The pass reads its options separated by spaces,
    #   so we write each list without spaces.
    # - 'depths_to_text' is a small function that converts
    #   a list of depths to that text, e.g. [1, 0] becomes "[1,0]"
    def depths_to_text(depths: list[int]):
        return "[" + ",".join(str(depth) for depth in depths) + "]"

    arch += ",ldPortAddrFifoDepths="
    arch += depths_to_text(ld_port_addr_fifo_depths)
    arch += ",ldPortDataFifoDepths="
    arch += depths_to_text(ld_port_data_fifo_depths)
    arch += ",stPortAddrFifoDepths="
    arch += depths_to_text(st_port_addr_fifo_depths)
    arch += ",stPortDataFifoDepths="
    arch += depths_to_text(st_port_data_fifo_depths)

    return f'--handshake-set-banba-arch="array={array_name} arch={arch}"'


def get_lsq_depths_pass(array_name: str, ld_q_depth: int, st_q_depth: int):
    """Creates the dynamatic-opt pass
    that sets the queue depths of one LSQ.

    - 'array_name' is the name of the array that the LSQ serves.
    - For an array that is declared inside the kernel,
      'array_name' must be the name of the RAM operation of the array.
    - 'ld_q_depth' is the depth of the load queue.
    - 'st_q_depth' is the depth of the store queue.

    Returns the pass, which 'exec_dynamatic_opt' runs.
    """

    lsq_depths = f"array={array_name}"
    lsq_depths += f" load-queue-depth={ld_q_depth}"
    lsq_depths += f" store-queue-depth={st_q_depth}"

    return f'--handshake-set-lsq-depths="{lsq_depths}"'


def exec_dynamatic_opt(
    paths: Paths,
    input_mlir: Path,
    passes: list[str],
    output_mlir: Path,
):
    """Runs 'passes' on 'input_mlir' with dynamatic-opt,
    written to 'output_mlir'.

    - 'passes' holds the passes as they are written in the command,
      e.g. "--handshake-materialize"
    - dynamatic-opt runs the passes in the order of 'passes'.
    """

    # - We write the passes one after another, separated by spaces.
    passes_text = " ".join(passes)

    exec_cmd(f"""
        "{paths.dynamatic_opt}" "{input_mlir}"
        {passes_text}
        -o "{output_mlir}"
    """)
