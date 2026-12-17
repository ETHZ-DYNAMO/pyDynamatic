from pathlib import Path

from pydynamatic.export_rtl import blocks
from pydynamatic.utils.paths import Paths


def export_rtl_vhdl(paths: Paths, hw_mlir: Path):
    """Exports the circuit in 'hw_mlir' as RTL, written to 'paths.hdl_dir'.

    - The top level of the design is VHDL.
    - The RTL of each unit is generated
      as rtl-config-vhdl.json in 'paths.data_dir' says.
    """

    rtl_config_json = paths.data_dir / "rtl-config-vhdl.json"

    blocks.export_rtl(paths, hw_mlir, rtl_config_json, blocks.Hdl.VHDL)


def export_rtl_verilog(paths: Paths, hw_mlir: Path):
    """Exports the circuit in 'hw_mlir' as RTL, written to 'paths.hdl_dir'.

    - The top level of the design is Verilog.
    - The RTL of each unit is generated
      as rtl-config-verilog.json in 'paths.data_dir' says.
    """

    rtl_config_json = paths.data_dir / "rtl-config-verilog.json"

    blocks.export_rtl(paths, hw_mlir, rtl_config_json, blocks.Hdl.VERILOG)


def export_rtl_smv(paths: Paths, hw_mlir: Path):
    """Exports the circuit in 'hw_mlir' as RTL, written to 'paths.hdl_dir'.

    - The top level of the design is SMV.
    - The RTL of each unit is generated
      as rtl-config-smv.json in 'paths.data_dir' says.
    """

    rtl_config_json = paths.data_dir / "rtl-config-smv.json"

    blocks.export_rtl(paths, hw_mlir, rtl_config_json, blocks.Hdl.SMV)


def export_rtl_verilog_beta(paths: Paths, hw_mlir: Path):
    """Exports the circuit in 'hw_mlir' as RTL, written to 'paths.hdl_dir'.

    - The top level of the design is Verilog.
    - The RTL of each unit is generated
      as rtl-config-verilog-beta.json in 'paths.data_dir' says.
    """

    rtl_config_json = paths.data_dir / "rtl-config-verilog-beta.json"

    blocks.export_rtl(paths, hw_mlir, rtl_config_json, blocks.Hdl.VERILOG)
