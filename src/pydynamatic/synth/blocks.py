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
