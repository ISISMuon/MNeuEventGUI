"""
Data model for the sweep wizard.
"""
from dataclasses import dataclass
from enum import StrEnum
from functools import reduce

from MNeuEventLib import (
    BatchData,
    slog_geomspace,
    slog_linspace,
    slog_range,
    time_geomspace,
    time_linspace,
    time_range,
)


class SweepTypes(StrEnum):
    """
    The supported types of sweep.
    """
    LINSPACE = "linspace"
    GEOMSPACE = "geomspace"
    RANGE = "range"


class CombineTypes(StrEnum):
    """
    The supported ways to combine sweeps.
    """
    MATCH = "match"
    COMBINATIONS = "combinations"


# convert between the SweepTypes enum and the relevant time sweep function
TIME_SWEEPS = {
    SweepTypes.LINSPACE: time_linspace,
    SweepTypes.GEOMSPACE: time_geomspace,
    SweepTypes.RANGE: time_range
        }

# convert between the SweepTypes and the relevant sample log sweep function
LOG_SWEEPS = {
    SweepTypes.LINSPACE: slog_linspace,
    SweepTypes.GEOMSPACE: slog_geomspace,
    SweepTypes.RANGE: slog_range
        }


@dataclass
class Sweep:
    """
    A single sweep.
    """
    sweep_type: SweepTypes
    start: float
    end: float
    spacing: int | float

    def to_time_data(self, name: str) -> BatchData:
        """
        Convert the sweep to a BatchData object over time.
        :param name: the name of the sweep's filter.
        :returns: the BatchData object corresponding to the sweep.
        """
        sweep_function = TIME_SWEEPS[self.sweep_type]
        return sweep_function(name, self.start, self.end, self.spacing)


    def to_slog_data(self, name: str, sample_log_name: str) -> BatchData:
        """
        Convert the sweep to a BatchData object over a sample log.
        :param name: the name of the sweep's filter.
        :param sample_log_name: the sample log that the sweep filters over.
        :returns: the BatchData object corresponding to the sweep.
        """
        sweep_function = LOG_SWEEPS[self.sweep_type]
        return sweep_function(name,
                              sample_log_name,
                              self.start,
                              self.end,
                              self.spacing)


@dataclass
class SweepWizardModel:
    """
    A model for holding the data for the sweep wizard.
    """
    # sweeps are keyed by name
    time_data: dict[str, Sweep] = None
    log_data: dict[str, dict[str, Sweep]] = None

    def to_batch_data(self, combine_type: CombineTypes) -> BatchData | None:
        """
        Convert the sweep wizard data to a BatchData object.
        :param combine_type: how to combine each sweep.
        :returns: a batch data object corresponding to the sweeps,
            or None if there are no sweeps.
        """
        time_sweeps: BatchData | None = concat_time_sweeps(self.time_data)

        if not self.log_data:
            return time_sweeps

        # otherwise combine all sweep axes into a list of BatchData
        # (skipping any sample logs with no sweeps)
        sweeps: list[BatchData] = [
                slog_sweeps
                for log_name, log_sweeps in self.log_data.items()
                if (slog_sweeps := concat_slog_sweeps(log_sweeps, log_name))
                is not None
                ]

        if time_sweeps is not None:
            sweeps.append(time_sweeps)

        # if sweeps is empty, just return None now
        if not sweeps:
            return None

        if combine_type is CombineTypes.MATCH:
            # check all sweeps are the same length
            expected_sweep_length = len(sweeps[0].labels)
            if any(len(sweep.labels) != expected_sweep_length
                   for sweep in sweeps):
                raise ValueError(
                        "All sweeps must be the same length to match sweeps."
                        )

            return reduce(lambda result, sweep: result.add(sweep), sweeps)
        # else, combine
        else:
            return reduce(lambda result, sweep: result.combinations(sweep),
                          sweeps)


def concat_time_sweeps(sweeps: dict[str, Sweep]) -> BatchData | None:
    """
    Concatenate a list of time sweeps into one BatchData.
    :param sweeps: the sweeps to concatenate, keyed by name.
    :returns: a BatchData object with the sweeps concatenated
        over the time axis, or None if there are no sweeps.
    """
    if not sweeps:
        return None

    return reduce(lambda result, data: result.concatenate(data),
                  (sweep.to_time_data(name) for name, sweep in sweeps.items()))


def concat_slog_sweeps(sweeps: dict[str, Sweep],
                       sample_log_name: str) -> BatchData | None:
    """
    Concatenate a list of sample log sweeps into one BatchData.
    :param sweeps: the sweeps to concatenate, keyed by name.
    :param sample_log_name: the sample log that the sweeps filter over.
    :returns: a BatchData object with the sweeps concatenated
        over the sample log, or None if there are no sweeps.
    """
    if not sweeps:
        return None

    return reduce(lambda result, data: result.concatenate(data),
                  (sweep.to_slog_data(name, sample_log_name)
                   for name, sweep in sweeps.items()))

