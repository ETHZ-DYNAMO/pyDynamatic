from enum import Enum
from pathlib import Path

from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


# - We write a value of 'Hdl' after --hdl in the export-rtl command.
#   e.g. the value of Hdl.VHDL is "vhdl", and we write: --hdl "vhdl"
class Hdl(Enum):
    VHDL = "vhdl"
    VERILOG = "verilog"
    SMV = "smv"


def export_rtl(paths: Paths, hw_mlir: Path, rtl_config_json: Path, hdl: Hdl):
    """Exports the circuit in 'hw_mlir' as RTL, written to 'paths.hdl_dir'.

    - 'rtl_config_json' is the location of an RTL configuration file.
    - The RTL configuration file says how the RTL of each unit is generated.
    - 'hdl' is the language of the top level of the design.
    - export-rtl must run inside the Python venv of Dynamatic,
      at build/python3-venv in 'paths.dynamatic_dir'.
    """

    # - We delete 'paths.hdl_dir', so that no file
    #   from an earlier export remains.
    exec_cmd(f'rm -rf "{paths.hdl_dir}"')
    exec_cmd(f'mkdir -p "{paths.hdl_dir}"')

    # - 'hdl.value' is the value of 'hdl', e.g. "vhdl".
    exec_cmd(f"""
        "{paths.export_rtl}" "{hw_mlir}" "{paths.hdl_dir}" "{rtl_config_json}"
        --dynamatic-path "{paths.dynamatic_dir}"
        --hdl "{hdl.value}"
    """)
