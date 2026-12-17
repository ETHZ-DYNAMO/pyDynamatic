from pydynamatic.utils.exec_cmd import exec_cmd
from pydynamatic.utils.paths import Paths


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
