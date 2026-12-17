from pydynamatic.compile import blocks
from pydynamatic.utils.paths import Paths


def compile_on_merges(
    paths: Paths,
    kernel_name: str,
    clock_period: float,
    fp_units_generator: blocks.FpUnitsGenerator = (
        blocks.FpUnitsGenerator.FLOPOCO
    ),
):
    """Compiles <kernel_name>.c from 'paths.src_dir' to HW-level MLIR,
    with buffers placed after each merge.

    - on-merges is a naive buffering strategy.
    - A circuit that is buffered with on-merges has poor performance.
    - The other buffering flows produce circuits of superior quality.
    - The other buffering flows use MILP solvers,
      and so require a Gurobi license to use the Gurobi solver.
    - The other buffering flows can take much longer to produce a result.

    Each step writes its own files in 'paths.comp_dir'.
    Returns the location of hw.mlir
    and the location of handshake_export.mlir.
    """

    c_file = blocks.copy_c_source(paths, kernel_name)
    blocks.exec_source_rewriter(paths, c_file)

    llvm_ir = blocks.compile_c_to_llvm_ir(paths, c_file)

    cf_mlir = blocks.exec_translate_llvm_to_std(paths, kernel_name, llvm_ir)
    cf_transformed_mlir = blocks.transform_cf(paths, kernel_name, cf_mlir)

    handshake_mlir = blocks.lower_cf_to_handshake(paths, cf_transformed_mlir)
    handshake_transformed_mlir = blocks.transform_handshake(
        paths,
        handshake_mlir,
    )

    handshake_buffered_mlir = blocks.place_buffers_on_merges(
        paths,
        handshake_transformed_mlir,
        clock_period,
        fp_units_generator,
    )

    handshake_export_mlir = blocks.make_handshake_export(
        paths,
        handshake_buffered_mlir,
    )

    blocks.export_handshake_dot(paths, kernel_name, handshake_export_mlir)
    blocks.export_cfg_dot(paths, kernel_name, cf_transformed_mlir)

    hw_mlir = blocks.lower_handshake_to_hw(paths, handshake_export_mlir)

    return hw_mlir, handshake_export_mlir


def compile_with_milp_buffers(
    paths: Paths,
    kernel_name: str,
    algorithm: blocks.MilpAlgorithm,
    solver: blocks.MilpSolver,
    clock_period: float,
    fp_units_generator: blocks.FpUnitsGenerator = (
        blocks.FpUnitsGenerator.FLOPOCO
    ),
    timeout: int = 300,
):
    """Compiles <kernel_name>.c from 'paths.src_dir' to HW-level MLIR,
    with buffers placed by solving MILPs.

    - 'algorithm' is the buffer placement algorithm.
    - 'solver' is the MILP solver.
    - With MilpSolver.GUROBI, a Gurobi license is required.
    - 'timeout' is the time limit for the solver on each MILP, in seconds.
    - 'timeout' is optional, and is 300 by default.

    Each step writes its own files in 'paths.comp_dir'.
    Returns the location of hw.mlir
    and the location of handshake_export.mlir.
    """

    c_file = blocks.copy_c_source(paths, kernel_name)
    blocks.exec_source_rewriter(paths, c_file)

    llvm_ir = blocks.compile_c_to_llvm_ir(paths, c_file)

    cf_mlir = blocks.exec_translate_llvm_to_std(paths, kernel_name, llvm_ir)
    cf_transformed_mlir = blocks.transform_cf(paths, kernel_name, cf_mlir)

    handshake_mlir = blocks.lower_cf_to_handshake(paths, cf_transformed_mlir)
    handshake_transformed_mlir = blocks.transform_handshake(
        paths,
        handshake_mlir,
    )

    frequencies_csv = blocks.profile_cf(paths, kernel_name, cf_transformed_mlir)

    handshake_buffered_mlir = blocks.place_buffers_with_milp(
        paths,
        handshake_transformed_mlir,
        frequencies_csv,
        algorithm,
        solver,
        timeout,
        clock_period,
        fp_units_generator,
    )

    handshake_export_mlir = blocks.make_handshake_export(
        paths,
        handshake_buffered_mlir,
    )

    blocks.export_handshake_dot(paths, kernel_name, handshake_export_mlir)
    blocks.export_cfg_dot(paths, kernel_name, cf_transformed_mlir)

    hw_mlir = blocks.lower_handshake_to_hw(paths, handshake_export_mlir)

    return hw_mlir, handshake_export_mlir
