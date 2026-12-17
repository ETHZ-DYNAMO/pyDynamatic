from dataclasses import dataclass, fields
from pathlib import Path


# - With frozen=True, Python raises an error if we set an attribute
#   of a 'Paths' object after the construction of the 'Paths' object.
@dataclass(frozen=True)
class Paths:
    """The locations on disk of the folders and files that PyDynamatic uses.

    - Each field must be a pathlib.Path.
    - Each field must be an absolute path.
    """

    dynamatic_dir: Path
    src_dir: Path
    output_dir: Path

    # - The @dataclass decorator generates the constructor of 'Paths'.
    # - The generated constructor calls '__post_init__' as the last step.
    def __post_init__(self):
        # - We use fields(self) to get each field that is declared above.
        for field in fields(self):
            value = getattr(self, field.name)
            if not isinstance(value, Path):
                raise TypeError(
                    f"'Paths.{field.name}' must be a pathlib.Path, "
                    f"but 'Paths.{field.name}' is a {type(value).__name__}. "
                    "Each field of 'Paths' must be a location on disk."
                )

            # - A block that runs an executable with 'working_dir'
            #   does not work if a field is a relative path.
            if not value.is_absolute():
                raise ValueError(
                    f"'Paths.{field.name}' must be an absolute path, "
                    f"but 'Paths.{field.name}' is '{value}'."
                )

    # - With @property, we write 'paths.clang' and not 'paths.clang()'.

    # Executables

    @property
    def source_rewriter(self):
        return self.dynamatic_dir / "bin" / "source-rewriter"

    @property
    def clang(self):
        return self.dynamatic_dir / "bin" / "clang"

    @property
    def clangxx(self):
        return self.dynamatic_dir / "bin" / "clang++"

    @property
    def opt(self):
        return self.dynamatic_dir / "bin" / "opt"

    @property
    def translate_llvm_to_std(self):
        return self.dynamatic_dir / "build" / "bin" / "translate-llvm-to-std"

    @property
    def dynamatic_opt(self):
        return self.dynamatic_dir / "bin" / "dynamatic-opt"

    @property
    def frequency_profiler(self):
        return self.dynamatic_dir / "bin" / "exp-frequency-profiler"

    @property
    def export_dot(self):
        return self.dynamatic_dir / "bin" / "export-dot"

    @property
    def export_cfg(self):
        return self.dynamatic_dir / "bin" / "export-cfg"

    @property
    def export_rtl(self):
        return self.dynamatic_dir / "bin" / "export-rtl"

    @property
    def hls_verifier(self):
        return self.dynamatic_dir / "bin" / "hls-verifier"

    # Plugins

    @property
    def dyn_pragmas_plugin(self):
        return self.dynamatic_dir / "build" / "lib" / "DynPragmasPlugin.so"

    @property
    def array_partition_plugin(self):
        return self.dynamatic_dir / "build" / "lib" / "ArrayPartition.so"

    @property
    def mem_dep_analysis_plugin(self):
        return self.dynamatic_dir / "build" / "lib" / "MemDepAnalysis.so"

    @property
    def canonicalize_geps_plugin(self):
        return self.dynamatic_dir / "build" / "lib" / "CanonicalizeGEPs.so"

    # Include folders

    @property
    def include_dir(self):
        return self.dynamatic_dir / "include"

    @property
    def clang_headers_dir(self):
        return self.dynamatic_dir / "build" / "include" / "clang_headers"

    # Data folder

    @property
    def data_dir(self):
        return self.dynamatic_dir / "data"

    # Timing models

    @property
    def components_json(self):
        return self.dynamatic_dir / "data" / "components.json"

    @property
    def spec_timing_json(self):
        return self.dynamatic_dir / "data" / "spec-timing.json"

    # BLIF files

    @property
    def aig_dir(self):
        return self.dynamatic_dir / "data" / "aig"

    # Simulation resources

    @property
    def hls_verifier_resources_dir(self):
        return self.dynamatic_dir / "tools" / "hls-verifier" / "resources"

    @property
    def vhdl_testbench_templates_dir(self):
        return self.hls_verifier_resources_dir / "templates_vhdl"

    @property
    def modelsim_ini(self):
        return self.hls_verifier_resources_dir / "modelsim.ini"

    # Synthesis resources

    @property
    def synth_resources_dir(self):
        return self.dynamatic_dir / "tools" / "backend" / "synth-resources"

    # Output folders

    @property
    def comp_dir(self):
        return self.output_dir / "comp"

    @property
    def hdl_dir(self):
        return self.output_dir / "hdl"

    @property
    def sim_dir(self):
        return self.output_dir / "sim"

    @property
    def synth_dir(self):
        return self.output_dir / "synth"

    # Simulation subfolders

    @property
    def sim_c_src_dir(self):
        return self.sim_dir / "C_SRC"

    @property
    def sim_c_out_dir(self):
        return self.sim_dir / "C_OUT"

    @property
    def sim_hdl_src_dir(self):
        return self.sim_dir / "HDL_SRC"

    @property
    def sim_hdl_out_dir(self):
        return self.sim_dir / "HDL_OUT"

    @property
    def sim_input_vectors_dir(self):
        return self.sim_dir / "INPUT_VECTORS"

    @property
    def sim_hls_verify_dir(self):
        return self.sim_dir / "HLS_VERIFY"

    # Synthesis subfolders

    @property
    def synth_hdl_dir(self):
        return self.synth_dir / "hdl"
