import argparse
from pathlib import Path

from pydynamatic.flows import fpl22_to_synth
from pydynamatic.utils.paths import Paths

parser = argparse.ArgumentParser(
    description=(
        "A simple frontend wrapper of the example flow fpl22_to_synth. "
        "fpl22_to_synth compiles a kernel with fpl22 buffers, exports VHDL, "
        "simulates the circuit in ModelSim, "
        "and synthesizes the circuit with Vivado."
    ),
)
parser.add_argument(
    "--dynamatic-dir",
    type=Path,
    required=True,
    help="absolute path of the top folder of Dynamatic",
)
parser.add_argument(
    "--src-dir",
    type=Path,
    required=True,
    help="absolute path of the folder that holds <kernel-name>.c",
)
parser.add_argument(
    "--kernel-name",
    required=True,
    help="name of the kernel, e.g. fir",
)
parser.add_argument(
    "--output-dir",
    type=Path,
    help="absolute path of the output folder (default: <src-dir>/out)",
)
parser.add_argument(
    "--clock-period",
    type=float,
    default=4.0,
    help="target clock period in ns (default: 4.0)",
)
args = parser.parse_args()

# - Without --output-dir, the output folder is "out" in --src-dir.
if args.output_dir is None:
    output_dir = args.src_dir / "out"
else:
    output_dir = args.output_dir

paths = Paths(
    dynamatic_dir=args.dynamatic_dir,
    src_dir=args.src_dir,
    output_dir=output_dir,
)

sim_report_txt, synth_report_txt = fpl22_to_synth(
    paths,
    args.kernel_name,
    args.clock_period,
)

print(f"The report of the simulation is at {sim_report_txt}")
print(f"The report of the synthesis is at {synth_report_txt}")
