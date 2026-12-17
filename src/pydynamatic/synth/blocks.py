from pathlib import Path

from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


def setup_synth_dir(paths: Paths):
    """Sets up 'paths.synth_dir' for a synthesis.

    - Creates 'paths.synth_hdl_dir'.
    - Copies the files in 'paths.hdl_dir' into 'paths.synth_hdl_dir'.
    """

    # - We delete 'paths.synth_dir', so that no file
    #   from an earlier synthesis remains.
    exec_cmd(f'rm -rf "{paths.synth_dir}"')

    exec_cmd(f'mkdir -p "{paths.synth_hdl_dir}"')

    # - We copy each file in 'paths.hdl_dir' into 'paths.synth_hdl_dir'.
    # - With "/." at the end of 'paths.hdl_dir',
    #   cp copies the files inside 'paths.hdl_dir'.
    # - Without "/.", cp copies the folder 'paths.hdl_dir' itself.
    exec_cmd(f'cp -r "{paths.hdl_dir}/." "{paths.synth_hdl_dir}"')


def write_clock_constraints(paths: Paths, clock_period: float):
    """Writes the clock constraints for Vivado
    to period_<clock_period>.xdc in 'paths.synth_dir'.

    - 'clock_period' is the target clock period in ns.
    - The clock is the port "clk" of the circuit.
    - The clock is high for the first half of 'clock_period'.

    Returns the location of period_<clock_period>.xdc.
    """

    # - With :.3f, a number is written with 3 decimal places,
    #   e.g. 4.0 becomes "4.000"
    full_clock = f"{clock_period:.3f}"
    half_clock = f"{clock_period / 2:.3f}"

    period_xdc = paths.synth_dir / f"period_{full_clock}.xdc"

    # - Inside an f-string, "{{" is the character "{",
    #   and "}}" is the character "}".
    # - write_text creates the file at 'period_xdc' with the provided text.
    period_xdc.write_text(
        f"create_clock -name clk -period {full_clock} "
        f"-waveform {{0.000 {half_clock}}} [get_ports clk]\n"
        "set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]\n"
    )

    return period_xdc


def write_synthesis_script(paths: Paths, kernel_name: str, period_xdc: Path):
    """Writes the Tcl script for Vivado to synthesize.tcl
    in 'paths.synth_dir'.

    - 'period_xdc' is the location of the clock constraints file.
    - 'write_clock_constraints' creates the clock constraints file,
      and returns the location of the clock constraints file.
    - The script reads the HDL files in 'paths.synth_hdl_dir'.
    - The script runs synthesis, and then place and route.
    - The script writes a utilization report and a timing report
      after synthesis, and again after place and route.

    Returns the location of synthesize.tcl.
    """

    synthesize_tcl = paths.synth_dir / "synthesize.tcl"

    script = "set_param general.maxThreads 8\n"

    # - glob returns the files in 'paths.synth_hdl_dir'
    #   that have the given ending.
    # - any is True if glob returns one file or more.
    # - Vivado fails on a read command that matches no file,
    #   so we write a read command only if a file exists.
    if any(paths.synth_hdl_dir.glob("*.vhd")):
        script += f"read_vhdl -vhdl2008 [glob {paths.synth_hdl_dir}/*.vhd]\n"

    if any(paths.synth_hdl_dir.glob("*.v")):
        script += f"read_verilog [glob {paths.synth_hdl_dir}/*.v]\n"

    # - Variables for the Vivado IPs of floating-point operations.
    script += "set vivado_ver [version -short]\n"
    script += "set fpo_ver 7.1\n"
    script += "if {[regexp -nocase {2015\\.1.*} $vivado_ver match]} {\n"
    script += "    set fpo_ver 7.0\n"
    script += "}\n"

    # - We source each Tcl file in 'paths.synth_resources_dir'.
    # - sorted puts the Tcl files in alphabetical order.
    for tcl_file in sorted(paths.synth_resources_dir.glob("*.tcl")):
        script += f"source {tcl_file}\n"

    script += f"read_xdc {period_xdc}\n"

    # - With -top, 'kernel_name' is the top module of the design.
    # - With -part, the target FPGA is a Kintex-7.
    # - With -no_iobuf and -mode out_of_context, Vivado synthesizes
    #   the design as a block inside a larger design,
    #   and adds no buffers on the ports.
    script += f"synth_design -top {kernel_name} -part xc7k160tfbg484-2"
    script += " -no_iobuf -mode out_of_context\n"

    synth_dir = paths.synth_dir

    script += f"report_utilization > {synth_dir}/utilization_post_syn.rpt\n"
    script += f"report_timing > {synth_dir}/timing_post_syn.rpt\n"

    script += "opt_design\n"
    script += "place_design\n"
    script += "phys_opt_design\n"
    script += "route_design\n"

    script += f"report_utilization > {synth_dir}/utilization_post_pr.rpt\n"
    script += f"report_timing > {synth_dir}/timing_post_pr.rpt\n"

    script += "exit\n"

    # - write_text creates the file at 'synthesize_tcl'
    #   with the provided text.
    synthesize_tcl.write_text(script)

    return synthesize_tcl


def exec_vivado(paths: Paths, synthesize_tcl: Path):
    """Runs Vivado with the Tcl script at 'synthesize_tcl'.

    - 'synthesize_tcl' is the location of the Tcl script.
    - 'write_synthesis_script' creates the Tcl script,
      and returns the location of the Tcl script.
    - The vivado executable must be on PATH.
    - The output of Vivado is written to report.txt in 'paths.synth_dir'.

    Returns the location of report.txt.
    """

    report_txt = paths.synth_dir / "report.txt"

    # - Vivado writes log files to the working directory,
    #   so Vivado runs in 'paths.synth_dir'.
    exec_cmd(
        f'vivado -mode tcl -source "{synthesize_tcl}"',
        stdout_file=report_txt,
        working_dir=paths.synth_dir,
    )

    return report_txt
