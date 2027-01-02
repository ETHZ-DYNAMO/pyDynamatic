import json

from pydynamatic.sim.blocks import read_latency
from pydynamatic.synth.blocks import (
    read_achieved_clock_period,
    read_utilization,
)
from pydynamatic.utils.paths import Paths

# The keys of the results that 'collate_and_write_post_sim_results'
# and 'collate_and_write_post_synth_results' write to results.json.
CYCLES = "cycles"
SLICES = "slices"
LUTS = "luts"
FFS = "ffs"
BRAMS = "brams"
DSPS = "dsps"
ACHIEVED_CLOCK_PERIOD = "achieved_clock_period"


def collate_and_write_post_sim_results(paths: Paths):
    """Collates post-simulation results from 'paths.sim_dir',
    and writes the results to results.json in 'paths.output_dir'.

    - The latency in cycles is stored under the key 'CYCLES'.

    Returns the results.
    """

    results = {}

    results[CYCLES] = read_latency(paths)

    results_json = paths.output_dir / "results.json"

    # - dumps turns 'results' into JSON text.
    # - With indent=4, each result is on its own line.
    results_json.write_text(json.dumps(results, indent=4) + "\n")

    return results


def collate_and_write_post_synth_results(paths: Paths):
    """Collates post-synthesis results from 'paths.sim_dir'
    and from 'paths.synth_dir',
    and writes the results to results.json in 'paths.output_dir'.

    - The latency in cycles is stored under the key 'CYCLES'.
    - The used number of each resource after place and route is stored
      under the keys 'SLICES', 'LUTS', 'FFS', 'BRAMS' and 'DSPS'.
    - The achieved clock period in ns is stored
      under the key 'ACHIEVED_CLOCK_PERIOD'.

    Returns the results.
    """

    results = {}

    results[CYCLES] = read_latency(paths)

    # - The second argument is the name of the resource
    #   in the utilization report from Vivado.
    results[SLICES] = read_utilization(paths, "Slice")
    results[LUTS] = read_utilization(paths, "Slice LUTs")
    results[FFS] = read_utilization(paths, "Slice Registers")
    results[BRAMS] = read_utilization(paths, "Block RAM Tile")
    results[DSPS] = read_utilization(paths, "DSPs")

    results[ACHIEVED_CLOCK_PERIOD] = read_achieved_clock_period(paths)

    results_json = paths.output_dir / "results.json"

    # - dumps turns 'results' into JSON text.
    # - With indent=4, each result is on its own line.
    results_json.write_text(json.dumps(results, indent=4) + "\n")

    return results
