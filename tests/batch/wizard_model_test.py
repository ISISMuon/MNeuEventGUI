import unittest

from MNeuEventLib import (
    slog_geomspace,
    slog_linspace,
    slog_range,
    time_geomspace,
    time_linspace,
    time_range,
)

from MNeuEventGUI.batch.wizard.model import (
    CombineTypes,
    Sweep,
    SweepTypes,
    SweepWizardModel,
    concat_slog_sweeps,
    concat_time_sweeps,
)


def filter_sets(data):
    """
    :param data: a BatchData object
    :returns: the filters of each of its filter sets
    """
    return [data._dict(index) for index in range(len(data.labels))]


def time_filters(data):
    """
    :param data: a BatchData object
    :returns: the time filters of each of its filter sets
    """
    return [filters['time_filters'] for filters in filter_sets(data)]


def log_filters(data):
    """
    :param data: a BatchData object
    :returns: the sample log filters of each of its filter sets
    """
    return [filters['sample_log_filters'] for filters in filter_sets(data)]


def time_sweep(start=0, end=10, spacing=3):
    """
    :param start: the start of the sweep
    :param end: the end of the sweep
    :param spacing: the number of filter sets in the sweep
    :returns: a linearly spaced sweep
    """
    return Sweep(SweepTypes.LINSPACE, start, end, spacing)


class SweepTest(unittest.TestCase):
    """
    Tests for converting a single sweep to a BatchData.
    """

    def test_to_time_data(self):
        """
        Test that sweeps are successfully converted to time filters.
        """
        for sweep_type, function in [
                (SweepTypes.LINSPACE, time_linspace),
                (SweepTypes.GEOMSPACE, time_geomspace),
                (SweepTypes.RANGE, time_range),
                ]:
            with self.subTest(sweep_type=sweep_type):
                sweep = Sweep(sweep_type, 1, 100, 4)
                self.assertEqual(filter_sets(sweep.to_time_data('t')),
                                 filter_sets(function('t', 1, 100, 4)))

    def test_to_slog_data(self):
        """
        Test that sweeps are successfully converted to log filters.
        """
        for sweep_type, function in [
                (SweepTypes.LINSPACE, slog_linspace),
                (SweepTypes.GEOMSPACE, slog_geomspace),
                (SweepTypes.RANGE, slog_range),
                ]:
            with self.subTest(sweep_type=sweep_type):
                sweep = Sweep(sweep_type, 1, 100, 4)
                self.assertEqual(
                        filter_sets(sweep.to_slog_data('s', 'temp')),
                        filter_sets(function('s', 'temp', 1, 100, 4)))


class ConcatSweepsTest(unittest.TestCase):
    """
    Tests for concatenating sweeps along a single axis.
    """

    def test_concat_time_empty(self):
        """
        Test that concatenating no time sweeps gives None.
        """
        self.assertIsNone(concat_time_sweeps({}))

    def test_concat_slog_empty(self):
        """
        Test that concatenating no sample log sweeps gives None.
        """
        self.assertIsNone(concat_slog_sweeps({}, 'temp'))

    def test_concat_time_single(self):
        """
        Test that a single time sweep is converted unchanged.
        """
        sweep = time_sweep()
        self.assertEqual(filter_sets(concat_time_sweeps({'t1': sweep})),
                         filter_sets(sweep.to_time_data('t1')))

    def test_concat_slog_single(self):
        """
        Test that a single sample log sweep is converted unchanged.
        """
        sweep = time_sweep()
        self.assertEqual(
                filter_sets(concat_slog_sweeps({'s1': sweep}, 'temp')),
                filter_sets(sweep.to_slog_data('s1', 'temp'))
            )

    def test_concat_time_many(self):
        """
        Test that several time sweeps are concatenated in order.
        """
        sweeps = {'t1': time_sweep(0, 10, 3),
                  't2': time_sweep(10, 20, 2),
                  't3': time_sweep(20, 30, 4)}
        data = concat_time_sweeps(sweeps)
        expected = [filters
                    for name, sweep in sweeps.items()
                    for filters in time_filters(sweep.to_time_data(name))]
        self.assertEqual(time_filters(data), expected)

    def test_concat_slog_many(self):
        """
        Test that several sample log sweeps are concatenated in order.
        """
        sweeps = {'s1': time_sweep(0, 10, 3),
                  's2': time_sweep(10, 20, 2)}
        data = concat_slog_sweeps(sweeps, 'temp')
        expected = [filters
                    for name, sweep in sweeps.items()
                    for filters in log_filters(
                        sweep.to_slog_data(name, 'temp'))]
        self.assertEqual(log_filters(data), expected)


class SweepWizardModelTest(unittest.TestCase):
    """
    Tests for combining all the wizard's sweeps into a BatchData.
    """
    def test_time_only(self):
        """
        Test that a model with only time sweeps gives the
        concatenated time sweeps, however sweeps are combined.
        """
        sweeps = {'t1': time_sweep(), 't2': time_sweep(10, 20)}
        model = SweepWizardModel(sweeps, {})
        for combine_type in CombineTypes:
            with self.subTest(combine_type=combine_type):
                self.assertEqual(
                        filter_sets(model.to_batch_data(combine_type)),
                        filter_sets(concat_time_sweeps(sweeps)))

    def test_log_only(self):
        """
        Test that a model with only sample log sweeps gives
        the sample log sweeps, with no time filters.
        """
        model = SweepWizardModel({}, {'temp': {'s': time_sweep()}})
        data = model.to_batch_data(CombineTypes.MATCH)
        self.assertEqual(
                log_filters(data),
                log_filters(time_sweep().to_slog_data('s', 'temp')))
        self.assertEqual(time_filters(data), [{}] * 3)

    def test_match_different_lengths(self):
        """
        Test that matching sweeps of different lengths
        raises an error.
        """
        model = SweepWizardModel({'t': time_sweep(spacing=3)},
                                 {'temp': {'s': time_sweep(spacing=4)}})
        with self.assertRaises(ValueError):
            model.to_batch_data(CombineTypes.MATCH)

    def test_combinations(self):
        """
        Test that combining sweeps gives a filter set for each
        combination, each with a filter from every sweep.
        """
        model = SweepWizardModel({'t': time_sweep(spacing=3)},
                                 {'temp': {'s': time_sweep(spacing=4)},
                                  'field': {'f': time_sweep(spacing=2)}})
        data = model.to_batch_data(CombineTypes.COMBINATIONS)
        self.assertEqual(len(data.labels), 3 * 4 * 2)
        # every filter set has a filter from each axis
        for filters in filter_sets(data):
            self.assertEqual(filters['time_filters'].keys(), {'t'})
            self.assertEqual(filters['sample_log_filters'].keys(),
                             {'s', 'f'})

    def test_concatenates_within_axis(self):
        """
        Test that several sweeps on one axis are concatenated
        before the axes are combined.
        """
        model = SweepWizardModel(
                {'t1': time_sweep(spacing=2),
                 't2': time_sweep(10, 20, spacing=3)},
                {'temp': {'s': time_sweep(spacing=5)}})
        data = model.to_batch_data(CombineTypes.MATCH)
        self.assertEqual(len(data.labels), 5)
