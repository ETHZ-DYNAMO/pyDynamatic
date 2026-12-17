from pydynamatic.synth import blocks
from pydynamatic.utils.paths import Paths


def synthesize_with_vivado(paths: Paths, kernel_name: str, clock_period: float):
    """Synthesizes the circuit in 'paths.hdl_dir' with Vivado,
    and then places and routes the circuit.

    - 'clock_period' is the target clock period in ns.

    Returns the location of report.txt in 'paths.synth_dir'.
    """

    blocks.setup_synth_dir(paths)

    period_xdc = blocks.write_clock_constraints(paths, clock_period)
    synthesize_tcl = blocks.write_synthesis_script(
        paths,
        kernel_name,
        period_xdc,
    )

    return blocks.exec_vivado(paths, synthesize_tcl)
