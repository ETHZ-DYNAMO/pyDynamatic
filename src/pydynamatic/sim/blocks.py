import re
from enum import Enum
from pathlib import Path

from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


# - We write a value of 'Simulator' after --simulator=
#   in the hls-verifier command.
#   e.g. the value of Simulator.VSIM is "vsim",
#   and we write: --simulator=vsim
class Simulator(Enum):
    VSIM = "vsim"


# - We write a value of 'TestbenchHdl' after --hdl=
#   in the hls-verifier command.
#   e.g. the value of TestbenchHdl.VHDL is "vhdl",
#   and we write: --hdl=vhdl
class TestbenchHdl(Enum):
    VHDL = "vhdl"


def setup_sim_dir(paths: Paths):
    """Sets up 'paths.sim_dir' for a simulation.

    - Creates the subfolders that hls-verifier reads.
    - Copies the files for the simulation into the subfolders.
    """

    # - We delete 'paths.sim_dir', so that no file
    #   from an earlier simulation remains.
    exec_cmd(f'rm -rf "{paths.sim_dir}"')

    exec_cmd(f"""
        mkdir -p
        "{paths.sim_c_src_dir}"
        "{paths.sim_c_out_dir}"
        "{paths.sim_hdl_src_dir}"
        "{paths.sim_hdl_out_dir}"
        "{paths.sim_input_vectors_dir}"
        "{paths.sim_hls_verify_dir}"
    """)

    # - We copy each file in 'paths.hdl_dir' into 'paths.sim_hdl_src_dir'.
    # - With "/." at the end of 'paths.hdl_dir',
    #   cp copies the files inside 'paths.hdl_dir'.
    # - Without "/.", cp copies the folder 'paths.hdl_dir' itself.
    exec_cmd(f'cp -r "{paths.hdl_dir}/." "{paths.sim_hdl_src_dir}"')


def copy_vhdl_testbench_templates(paths: Paths):
    """Copies the files that a VHDL testbench needs
    from 'paths.vhdl_testbench_templates_dir' into 'paths.sim_hdl_src_dir'.
    """

    exec_cmd(f"""
        cp -r "{paths.vhdl_testbench_templates_dir}/."
        "{paths.sim_hdl_src_dir}"
    """)


def copy_modelsim_ini(paths: Paths):
    """Copies 'paths.modelsim_ini' into 'paths.sim_hls_verify_dir'.

    - modelsim.ini is the configuration file of the ModelSim simulator.
    - hls-verifier runs in 'paths.sim_hls_verify_dir',
      so ModelSim finds modelsim.ini there.
    """

    exec_cmd(f'cp "{paths.modelsim_ini}" "{paths.sim_hls_verify_dir}"')


def generate_sim_inputs(paths: Paths, kernel_name: str):
    """Runs the kernel as C code, to produce the inputs
    and the expected outputs of the simulation.

    - We build an executable from <kernel_name>.c in 'paths.src_dir',
      and we run the executable.
    - The executable runs the main function of <kernel_name>.c.
    - For each call to the kernel, the executable writes
      the arguments of the call to 'paths.sim_input_vectors_dir'.
    - For each call to the kernel, the executable writes
      the results of the call to 'paths.sim_c_out_dir'.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    io_gen_executable = paths.sim_c_src_dir / f"{kernel_name}-io-gen"

    # - With -D HLS_VERIFICATION, the main function of <kernel_name>.c
    #   writes the arguments and the results of each call to the kernel
    #   to files.
    # - With -DHLS_VERIFICATION_PATH, the files are written
    #   inside 'paths.sim_dir'.
    # - The code that writes the files is C++,
    #   so we compile <kernel_name>.c with clang++.
    exec_cmd(f"""
        "{paths.clangxx}" "{c_source}"
        -D HLS_VERIFICATION
        -DHLS_VERIFICATION_PATH="{paths.sim_dir}"
        -I "{paths.include_dir}"
        -Wno-deprecated
        -o "{io_gen_executable}"
    """)

    exec_cmd(f'"{io_gen_executable}"')


def exec_hls_verifier(
    paths: Paths,
    kernel_name: str,
    handshake_export_mlir: Path,
    simulator: Simulator,
    testbench_hdl: TestbenchHdl,
    timeout: int,
):
    """Simulates the circuit in 'paths.sim_hdl_src_dir',
    and compares the outputs of the circuit with the expected outputs.

    - 'handshake_export_mlir' is the location of the file
      that 'make_handshake_export' returns.
    - hls-verifier reads the arguments of the kernel
      from 'handshake_export_mlir'.

    - 'simulator' is the simulator that runs the simulation.
    - The executable of 'simulator' must be on PATH.

    - 'testbench_hdl' is the language of the testbench
      that hls-verifier generates.

    - 'timeout' is the maximum number of clock cycles of the simulation.
    - With timeout=0, the simulation has no maximum.

    Returns the location of report.txt in 'paths.sim_dir'.
    """

    report_txt = paths.sim_dir / "report.txt"

    # - 'simulator.value' is the value of 'simulator', e.g. "vsim".
    # - 'testbench_hdl.value' is the value of 'testbench_hdl', e.g. "vhdl".
    exec_cmd(
        f"""
            "{paths.hls_verifier}"
            --sim-path="{paths.sim_dir}"
            --kernel-name="{kernel_name}"
            --handshake-mlir="{handshake_export_mlir}"
            --simulator={simulator.value}
            --hdl={testbench_hdl.value}
            --timeout={timeout}
        """,
        stdout_file=report_txt,
        stderr_to_stdout_file=True,
        working_dir=paths.sim_hls_verify_dir,
    )

    return report_txt


def read_latency(paths: Paths):
    """Reads the latency of the simulated circuit in cycles
    from report.txt in 'paths.sim_dir'.

    - The simulation writes one line with the latency, e.g.
      "Simulation done! Latency = 1066 cycles"

    Returns the latency.
    """

    report_txt = paths.sim_dir / "report.txt"

    # - search returns the first place in report.txt that fits the pattern.
    # - With "(\d+)", the number of cycles is kept as group 1.
    match = re.search(
        r"Simulation done! Latency = (\d+) cycles",
        report_txt.read_text(),
    )

    if match is None:
        raise RuntimeError(f"'{report_txt}' does not contain the latency.")

    return int(match.group(1))

