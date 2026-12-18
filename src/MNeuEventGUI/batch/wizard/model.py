"""
Data model for the sweep wizard.

A sweep splits a range of time or of a sample log's value
into consecutive filters, one per batch (subrun). The
sweeps on one axis (time, or a sample log) are concatenated,
then the axes are combined, either pairing the subruns of
each axis in order, or taking every combination of them.
"""
import math
from dataclasses import dataclass, field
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

# the fields of a sweep that the user can edit
FIELDS = ('name', 'start', 'end', 'spacing')


@dataclass
class Sweep:
    """
    A single sweep.
    """
    sweep_type: SweepTypes
    name: str
    start: float
    end: float
    # the number of subruns (linspace and geomspace)
    # or the width of each subrun (range)
    spacing: int | float

    @property
    def counts_subruns(self):
        """
        :returns: if the spacing is the number of subruns
        (rather than the width of each subrun)
        """
        return self.sweep_type is not SweepTypes.RANGE

    def errors(self) -> dict[str, str]:
        """
        Checks that the sweep can be converted to filters.
        Uniqueness of the name is not checked, as that
        depends on the other sweeps.
        :returns: an error message for each invalid field
        (empty if the sweep is valid)
        """
        errors = {}
        if not isinstance(self.name, str) or not self.name.strip():
            errors['name'] = 'Enter a name.'
        for name in ('start', 'end', 'spacing'):
            # the GUI gives None for an empty number input
            value = getattr(self, name)
            if (not isinstance(value, (int, float))
                    or isinstance(value, bool) or not math.isfinite(value)):
                errors[name] = 'Enter a number.'
        if errors.keys() & {'start', 'end', 'spacing'}:
            return errors

        if self.start >= self.end:
            errors['end'] = 'The end must be greater than the start.'
        elif (self.sweep_type is SweepTypes.GEOMSPACE
              and self.start <= 0):
            errors['start'] = ('A logarithmic sweep must start '
                               'above 0.')

        if self.counts_subruns:
            if self.spacing != int(self.spacing) or self.spacing < 1:
                errors['spacing'] = ('The number of subruns must be '
                                     'a whole number of at least 1.')
        elif self.spacing <= 0:
            errors['spacing'] = 'The step must be greater than 0.'
        elif 'end' not in errors and self.spacing > self.end - self.start:
            errors['spacing'] = ('The step must not be wider than '
                                 'the sweep.')
        return errors

    def to_data(self, sample_log_name: str | None = None) -> BatchData:
        """
        Convert the sweep to a BatchData object.
        :param sample_log_name: the sample log that the sweep filters
            over, or None if it is over time.
        :returns: the BatchData object corresponding to the sweep.
        """
        # convert to int if using a range
        spacing = int(self.spacing) if self.counts_subruns else self.spacing
        if sample_log_name is None:
            return TIME_SWEEPS[self.sweep_type](self.name, self.start,
                                                self.end, spacing)
        return LOG_SWEEPS[self.sweep_type](self.name, sample_log_name,
                                           self.start, self.end, spacing)

    def subruns(self) -> list[tuple[float, float]]:
        """
        :returns: the range covered by each of the sweep's
        subruns (the split is the same for time and
        sample logs)
        """
        data = self.to_data()
        ranges = []
        for index in range(len(data)):
            time_filter = data._dict(index)['time_filters'][self.name]
            ranges.append((time_filter['start'], time_filter['end']))
        return ranges


@dataclass
class SweepWizardModel:
    """
    A model for holding the data for the sweep wizard.
    Sweeps are keyed by an ID that does not change
    (unlike their names, which the user can edit).
    """
    # None means there is no time axis
    time_data: dict[int, Sweep] | None = None
    # the sweeps for each sample log axis
    log_data: dict[str, dict[int, Sweep]] = field(default_factory=dict)

    def to_batch_data(self, combine_type: CombineTypes) -> BatchData | None:
        """
        Convert the sweep wizard data to a BatchData object.
        Pairing the axes in order needs them to have the same
        number of subruns, which the caller must check.
        :param combine_type: how to combine each sweep.
        :returns: a batch data object corresponding to the sweeps,
            or None if there are no sweeps.
        """
        # concatenate all sweeps into a list of sweeps
        axes = [concat_sweeps(self.time_data)] + [
            concat_sweeps(sweeps, log_name)
            for log_name, sweeps in self.log_data.items()]
        sweeps = [data for data in axes if data is not None]
        if not sweeps:
            return None
        combination_function = (BatchData.add
                                if combine_type is CombineTypes.MATCH
                                else BatchData.combinations)
        return reduce(combination_function, sweeps)


def concat_sweeps(sweeps: dict[int, Sweep] | None,
                  sample_log_name: str | None = None) -> BatchData | None:
    """
    Concatenate the sweeps of one axis into one BatchData.
    :param sweeps: the sweeps to concatenate.
    :param sample_log_name: the sample log that the sweeps filter
        over, or None if they are over time.
    :returns: a BatchData object with the sweeps concatenated,
        or None if there are no sweeps.
    """
    if not sweeps:
        return None
    return reduce(BatchData.concatenate,
                  (sweep.to_data(sample_log_name)
                   for sweep in sweeps.values()))


def describe_filters(filters: dict) -> str:
    """
    Describes the filters of one filter set made by the
    wizard, e.g. 'Sweep 1 [0–3.3] × Temp: Sweep 2 [10–20]'.
    :param filters: the filter set (as given by BatchData._dict)
    :returns: the description
    """
    parts = [f"{name} [{values['start']:.3g}–{values['end']:.3g}]"
             for name, values in filters['time_filters'].items()]
    for name, values in filters['sample_log_filters'].items():
        bounds = values['predicate']['Range']
        parts.append(f"{values['log']}: {name} "
                     f"[{bounds['lower']:.3g}–{bounds['upper']:.3g}]")
    return ' × '.join(parts)
