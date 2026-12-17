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
