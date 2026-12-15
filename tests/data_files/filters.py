"""Example filter sets used by tests.

These are turned into JSON files for testing
by the setup function `handle_test_json_data`
in conftest.py.

Each one is a BatchData object, which is saved
with the filters for all of its filter sets.
"""
from MNeuEventLib import BatchData

from tests.data_paths import FILE

N_SPEC = 64


def _batch(num_batches):
    """
    Create a BatchData object with empty filter sets.
    :param num_batches: the number of filter sets
    :returns: the BatchData object
    """
    return BatchData(FILE, N_SPEC, num_batches)

# three filter sets: the first is empty, the second
# has every type of filter and the third excludes
LOAD_FILTER_BATCHES = 3
load_filter = _batch(LOAD_FILTER_BATCHES)
load_filter.set_time_type(1, 'include')
load_filter.add_time_filter(1, 'first', 0.01, 0.02)
load_filter.add_time_filter(1, 'second', 0.05, 0.06)
load_filter.add_log_filter(1, 'log_default_1', 'Temp', 0.0044, 0.163)
load_filter.set_ampl_baseline(1, 3.14)
load_filter.set_histogram_settings(1, 0.5, 15.22, 1024)
load_filter.set_time_type(2, 'exclude')
load_filter.add_time_filter(2, 'third', 0.1, 0.2)
