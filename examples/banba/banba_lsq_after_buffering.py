import argparse
from pathlib import Path

from pydynamatic.compile.blocks import lower_handshake_to_hw, set_banba_arch
from pydynamatic.export_rtl.flows import export_rtl_vhdl
from pydynamatic.utils.paths import Paths

parser = argparse.ArgumentParser()
parser.add_argument("--dynamatic-dir", type=Path, required=True)
parser.add_argument("--src-dir", type=Path, required=True)
parser.add_argument("--array-name", required=True)
parser.add_argument("--shared-qs", action="store_true")
parser.add_argument("--ld-q-depth", type=int, required=True)
parser.add_argument("--st-q-depth", type=int, required=True)
parser.add_argument("--ga-fifo-depth", type=int, required=True)
args = parser.parse_args()

paths = Paths(
    dynamatic_dir=args.dynamatic_dir,
    src_dir=args.src_dir,
    output_dir=args.src_dir / "out",
)

handshake_export_mlir = paths.comp_dir / "handshake_export.mlir"

handshake_banba_arch_mlir = set_banba_arch(
    paths,
    handshake_export_mlir,
    args.array_name,
    args.shared_qs,
    args.ld_q_depth,
    args.st_q_depth,
    args.ga_fifo_depth,
)

hw_mlir = lower_handshake_to_hw(paths, handshake_banba_arch_mlir)

export_rtl_vhdl(paths, hw_mlir)

print(f"The VHDL of the circuit is in {paths.hdl_dir}")
