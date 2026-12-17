from pathlib import Path

from pydynamatic.sim import blocks
from pydynamatic.utils.paths import Paths


def simulate_vhdl_with_vsim(
    paths: Paths,
    kernel_name: str,
    handshake_export_mlir: Path,
    timeout: int = 500000,
):
    """Simulates the circuit in 'paths.hdl_dir'
    with a VHDL testbench in ModelSim.

    Returns the location of report.txt in 'paths.sim_dir'.
    """

    blocks.setup_sim_dir(paths)
    blocks.copy_vhdl_testbench_templates(paths)
    blocks.copy_modelsim_ini(paths)

    blocks.generate_sim_inputs(paths, kernel_name)

    return blocks.exec_hls_verifier(
        paths,
        kernel_name,
        handshake_export_mlir,
        blocks.Simulator.VSIM,
        blocks.TestbenchHdl.VHDL,
        timeout,
    )
