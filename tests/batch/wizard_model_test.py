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
    concat_sweeps,
)


def filter_sets(data):
    """
    :param data: a BatchData object
    :returns: the filters of each of its filter sets
    """
    return [data._dict(index) for index in range(len(data))]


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


def time_sweep(start=0, end=10, spacing=3, name='t'):
    """
    :param start: the start of the sweep
    :param end: the end of the sweep
    :param spacing: the number of filter sets in the sweep
    :param name: the name of the sweep
    :returns: a linearly spaced sweep
    """
    return Sweep(SweepTypes.LINSPACE, name, start, end, spacing)


class SweepTest(unittest.TestCase):
    """
    Tests for checking a single sweep and converting it to a BatchData.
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
                sweep = Sweep(sweep_type, 't', 1, 100, 4)
                self.assertEqual(filter_sets(sweep.to_data()),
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
                sweep = Sweep(sweep_type, 's', 1, 100, 4)
                self.assertEqual(
                        filter_sets(sweep.to_data('temp')),
                        filter_sets(function('s', 'temp', 1, 100, 4)))


    def errors(self, sweep_type=SweepTypes.LINSPACE, name='s', start=1.,
               end=10., spacing=3):
        return Sweep(sweep_type, name, start, end, spacing).errors()

    def test_valid(self):
        for sweep_type, spacing in [(SweepTypes.LINSPACE, 3),
                                    (SweepTypes.GEOMSPACE, 3),
                                    (SweepTypes.RANGE, 2.5)]:
            with self.subTest(sweep_type=sweep_type):
                self.assertEqual(self.errors(sweep_type, spacing=spacing), {})

    def test_whole_float_subruns_valid(self):
        # number inputs can give whole numbers as floats
        self.assertEqual(self.errors(spacing=3.0), {})

    def test_missing_values(self):
        errors = self.errors(name='', start=None, end=None, spacing=None)
        self.assertEqual(set(errors), {'name', 'start', 'end', 'spacing'})

    def test_start_not_below_end(self):
        self.assertEqual(set(self.errors(start=10., end=10.)), {'end'})

    def test_geomspace_start_not_positive(self):
        errors = self.errors(SweepTypes.GEOMSPACE, start=0.)
        self.assertEqual(set(errors), {'start'})

    def test_subruns_not_whole(self):
        for spacing in (2.5, 0, -1):
            with self.subTest(spacing=spacing):
                self.assertEqual(set(self.errors(spacing=spacing)),
                                 {'spacing'})

    def test_step_not_positive(self):
        for spacing in (0, -1.):
            with self.subTest(spacing=spacing):
                self.assertEqual(
                    set(self.errors(SweepTypes.RANGE, spacing=spacing)),
                    {'spacing'})

    def test_step_wider_than_sweep(self):
        self.assertEqual(set(self.errors(SweepTypes.RANGE, spacing=20.)),
                         {'spacing'})

    def test_subruns(self):
        sweep = Sweep(SweepTypes.LINSPACE, 's', 0., 9., 3)
        self.assertEqual(sweep.subruns(), [(0., 3.), (3., 6.), (6., 9.)])


class ConcatSweepsTest(unittest.TestCase):
    """
    Tests for concatenating sweeps along a single axis,
    over time (no sample log) and over a sample log.
    """

    @staticmethod
    def filters(data, sample_log_name):
        """
        :returns: the filters of the axis's type in each filter set
        """
        return (time_filters(data) if sample_log_name is None
                else log_filters(data))

    def test_concat_empty(self):
        """
        Test that concatenating no sweeps gives None.
        """
        for sweeps in (None, {}):
            for log in (None, 'temp'):
                with self.subTest(sweeps=sweeps, log=log):
                    self.assertIsNone(concat_sweeps(sweeps, log))

    def test_concat_many(self):
        """
        Test that several sweeps are concatenated in order.
        """
        sweeps = {0: time_sweep(0, 10, 3, 's1'),
                  1: time_sweep(10, 20, 2, 's2'),
                  2: time_sweep(20, 30, 4, 's3')}
        for log in (None, 'temp'):
            with self.subTest(log=log):
                expected = [filters for sweep in sweeps.values()
                            for filters in self.filters(
                                sweep.to_data(log), log)]
                self.assertEqual(
                    self.filters(concat_sweeps(sweeps, log), log),
                    expected)


class SweepWizardModelTest(unittest.TestCase):
    """
    Tests for combining all the wizard's sweeps into a BatchData.
    """
    def test_log_only(self):
        """
        Test that a model with only sample log sweeps gives
        the sample log sweeps, with no time filters.
        """
        model = SweepWizardModel({}, {'temp': {0: time_sweep(name='s')}})
        data = model.to_batch_data(CombineTypes.MATCH)
        self.assertEqual(
                log_filters(data),
                log_filters(time_sweep(name='s').to_data('temp')))
        self.assertEqual(time_filters(data), [{}] * 3)

    def test_combinations(self):
        """
        Test that combining sweeps gives a filter set for each
        combination, each with a filter from every sweep.
        """
        model = SweepWizardModel({0: time_sweep(spacing=3)},
                                 {'temp': {1: time_sweep(spacing=4,
                                                         name='s')},
                                  'field': {2: time_sweep(spacing=2,
                                                          name='f')}})
        data = model.to_batch_data(CombineTypes.COMBINATIONS)
        self.assertEqual(len(data), 3 * 4 * 2)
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
                {0: time_sweep(spacing=2, name='t1'),
                 1: time_sweep(10, 20, spacing=3, name='t2')},
                {'temp': {2: time_sweep(spacing=5, name='s')}})
        data = model.to_batch_data(CombineTypes.MATCH)
        self.assertEqual(len(data), 5)
