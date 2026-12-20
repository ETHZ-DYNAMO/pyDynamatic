import argparse
from pathlib import Path

from pydynamatic.compile.blocks import MilpAlgorithm, MilpSolver
from pydynamatic.compile.flows import compile_with_milp_buffers
from pydynamatic.utils.paths import Paths

parser = argparse.ArgumentParser()
parser.add_argument("--dynamatic-dir", type=Path, required=True)
parser.add_argument("--src-dir", type=Path, required=True)
parser.add_argument("--kernel-name", required=True)
parser.add_argument("--clock-period", type=float, default=4.0)
args = parser.parse_args()

paths = Paths(
    dynamatic_dir=args.dynamatic_dir,
    src_dir=args.src_dir,
    output_dir=args.src_dir / "out",
)

_, handshake_export_mlir = compile_with_milp_buffers(
    paths,
    args.kernel_name,
    MilpAlgorithm.FPL22,
    MilpSolver.GUROBI,
    args.clock_period,
)

print(f"The buffered circuit is in {handshake_export_mlir}")
