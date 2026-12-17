from pydynamatic.compile.blocks import MilpAlgorithm, MilpSolver
from pydynamatic.compile.flows import compile_with_milp_buffers
from pydynamatic.export_rtl.flows import export_rtl_vhdl
from pydynamatic.sim.flows import simulate_vhdl_with_vsim
from pydynamatic.utils.paths import Paths


def fpl22_to_sim(paths: Paths, kernel_name: str, clock_period: float):
    """Compiles <kernel_name>.c from 'paths.src_dir'
    with buffers placed by the fpl22 algorithm,
    exports the circuit as VHDL,
    and simulates the circuit in ModelSim.

    - The MILP solver is Gurobi, so a Gurobi license is required.

    Returns the location of report.txt in 'paths.sim_dir'.
    """

    hw_mlir, handshake_export_mlir = compile_with_milp_buffers(
        paths,
        kernel_name,
        MilpAlgorithm.FPL22,
        MilpSolver.GUROBI,
        clock_period,
    )

    export_rtl_vhdl(paths, hw_mlir)

    return simulate_vhdl_with_vsim(paths, kernel_name, handshake_export_mlir)
