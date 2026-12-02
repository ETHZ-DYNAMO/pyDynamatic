from pathlib import Path

from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


def copy_c_source(paths: Paths, kernel_name: str):
    """Copies <kernel_name>.c from 'paths.src_dir' into 'paths.comp_dir'.

    Returns the location of the copy.
    """

    c_source = paths.src_dir / f"{kernel_name}.c"
    c_copy = paths.comp_dir / f"{kernel_name}.c"

    # - With -p, mkdir also creates the output folder
    #   if the output folder does not exist.
    # - With -p, mkdir does not fail if the comp folder already exists.
    exec_cmd(f'mkdir -p "{paths.comp_dir}"')

    exec_cmd(f'cp "{c_source}" "{c_copy}"')

    return c_copy


def exec_source_rewriter(paths: Paths, c_file: Path):
    """Rewrites && and || in 'c_file' so that && and || do not short-circuit."""

    exec_cmd(f"""
        "{paths.source_rewriter}" "{c_file}"
        --
        -I "{paths.include_dir}"
        -I "{paths.src_dir}"
        -I "{paths.clang_headers_dir}"
    """)
