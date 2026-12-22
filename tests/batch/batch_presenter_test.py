import unittest
from unittest import mock

from MNeuEventLib import BatchData

from MNeuEventGUI.batch.presenter import (
    BATCH_COLOURS,
    INITIAL_BATCHES,
    BatchPresenter,
    batch_colour,
    batch_file_names,
    batch_label,
)
from MNeuEventGUI.batch.wizard.model import Sweep, SweepTypes
from MNeuEventGUI.batch.wizard.presenter import TIME_AXIS
from MNeuEventGUI.filters.presenter import FilterPresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.utils.errors import GUIError
from tests.data_paths import FILE

# the tests use several batches
NUM_BATCHES = 3


def batch_searches(options):
    """
    :param options: the dropdown options
    :returns: the value and searchable name of each option
    """
    return [(option['value'], option['search']) for option in options]


def option_colour(option):
    """
    :param option: a dropdown option, whose label is the
    batch's name marked with its colour
    :returns: the colour of the mark
    """
    swatch, _ = option['label'].children
    return swatch.style['backgroundColor']


class BatchUtilsTest(unittest.TestCase):

    def test_batch_file_names(self):
        self.assertEqual(batch_file_names('/a/out.nxs', 2),
                         ['/a/out_001.nxs', '/a/out_002.nxs'])

    def test_initial_batches(self):
        self.assertEqual(INITIAL_BATCHES, 1)

    def test_batch_label(self):
        self.assertEqual(batch_label(2), 'Batch 2')

    def test_batch_colours_unique(self):
        colours = [batch_colour(k) for k in range(len(BATCH_COLOURS))]
        self.assertEqual(len(set(colours)), len(BATCH_COLOURS))

    def test_batch_colours_reused(self):
        # there can be more batches than colours
        self.assertEqual(batch_colour(len(BATCH_COLOURS)), batch_colour(0))


class BatchPresenterTest(TestHelper):
    """
    Tests for choosing, adding and removing batches.
    """

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.filters = FilterPresenter(NUM_BATCHES)
        self.filters.set_data(self.data)
        self.presenter = BatchPresenter(self.filters, NUM_BATCHES)
        self.presenter.set_data(self.data)

    def test_initial_batches(self):
        presenter = BatchPresenter(FilterPresenter())
        self.assertEqual(presenter.num_batches, INITIAL_BATCHES)

    def test_batch_options(self):
        self.assertEqual(batch_searches(self.presenter.batch_options()),
                         [(0, 'Batch 0'), (1, 'Batch 1'), (2, 'Batch 2')])

    def test_batch_options_marked_with_colour(self):
        self.assertEqual(
            [option_colour(option)
             for option in self.presenter.batch_options()],
            [batch_colour(index) for index in range(NUM_BATCHES)])

    def test_batch_controls(self):
        (options, prev_disabled, next_disabled,
         remove_disabled) = self.presenter.batch_controls(NUM_BATCHES)
        self.assertEqual(len(options), NUM_BATCHES)
        # the previous and next buttons wrap around
        self.assertFalse(prev_disabled)
        self.assertFalse(next_disabled)
        self.assertFalse(remove_disabled)

    def test_batch_controls_only_batch(self):
        presenter = BatchPresenter(FilterPresenter())
        _, prev_disabled, next_disabled, remove_disabled = \
            presenter.batch_controls(1)
        self.assertTrue(prev_disabled)
        self.assertTrue(next_disabled)
        # the only batch cannot be removed
        self.assertTrue(remove_disabled)

    def test_next_batch(self):
        self.assertEqual(self.presenter.next_batch(1, 0), 1)

    def test_next_batch_at_end(self):
        # wraps around to the first batch
        self.assertEqual(self.presenter.next_batch(1, 2), 0)

    def test_previous_batch(self):
        self.assertEqual(self.presenter.previous_batch(1, 2), 1)

    def test_previous_batch_at_start(self):
        # wraps around to the last batch
        self.assertEqual(self.presenter.previous_batch(1, 0), 2)

    def test_add_batch(self):
        active, num_batches = self.presenter.add_batch(1)

        self.assertEqual(num_batches, NUM_BATCHES + 1)
        self.assertEqual(self.presenter.num_batches, NUM_BATCHES + 1)
        self.assertEqual(len(self.data), NUM_BATCHES + 1)
        # the new batch is made active
        self.assertEqual(active, 3)
        # the new batch can be edited
        self.filters._time.add(3)
        self.assertEqual(list(self.data._dict(3)['time_filters']),
                         ['filter 1'])
        # and shown
        self.assertEqual(len(self.filters.load_batch_values(3)[0]), 1)

    def test_add_batch_no_data(self):
        presenter = BatchPresenter(FilterPresenter())
        self.assertEqual(presenter.add_batch(), (1, 2))
        self.assertEqual(len(presenter._filters._batches), 2)

    def test_remove_batch(self):
        self.data.add_time_filter(2, 'last', 0.1, 0.2)

        active, num_batches = self.presenter.remove_batch(1, 1)

        self.assertEqual(num_batches, NUM_BATCHES - 1)
        self.assertEqual(self.presenter.num_batches, NUM_BATCHES - 1)
        self.assertEqual(len(self.data), NUM_BATCHES - 1)
        self.assertEqual(len(self.filters._batches),
                         NUM_BATCHES - 1)
        # the next batch becomes active, it has moved down
        self.assertEqual(active, 1)
        self.assertEqual(
            list(self.filters._time.batch_filters(1)), ['last'])

    def test_remove_last_batch(self):
        active, _ = self.presenter.remove_batch(1, 2)
        # there is no next batch, so the previous one becomes active
        self.assertEqual(active, 1)

    def test_remove_only_batch(self):
        presenter = BatchPresenter(FilterPresenter())
        with self.assertRaises(GUIError):
            presenter.remove_batch(1, 0)
        self.assertEqual(presenter.num_batches, 1)

    def test_remove_batch_no_data(self):
        presenter = BatchPresenter(FilterPresenter(2), 2)
        self.assertEqual(presenter.remove_batch(1, 0), (0, 1))

    def test_remove_renumbers_options(self):
        self.presenter.remove_batch(None, 0)
        self.assertEqual(batch_searches(self.presenter.batch_options()),
                         [(0, 'Batch 0'), (1, 'Batch 1')])



class BatchSweepsTest(TestHelper):
    """
    Tests for replacing the batches with the sweep wizard's.
    """

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.filters = FilterPresenter(NUM_BATCHES)
        self.filters.set_data(self.data)
        self.replace = mock.Mock()
        self.presenter = BatchPresenter(self.filters, NUM_BATCHES,
                                        self.replace)
        self.presenter.set_data(self.data)
        # the active batch has filters and settings
        self.data.add_time_filter(1, 'tf', 1., 2.)
        self.data.add_log_filter(1, 'lf', 'Temp', 36., 37.)
        self.data.set_ampl_baseline(1, 5.)
        self.data.set_histogram_settings(1, 0.1, 10., 100)
        self.data.set_time_type(1, 'exclude')

        wizard = self.presenter.wizard
        wizard.add_time_axis()
        sweep = wizard.add_sweep(TIME_AXIS, SweepTypes.LINSPACE)
        wizard.sweeps(TIME_AXIS)[sweep] = Sweep(
            SweepTypes.LINSPACE, 't', 1., 3., 2)
        wizard.add_log_axis('Temp')
        sweep = wizard.add_sweep('Temp', SweepTypes.LINSPACE)
        wizard.sweeps('Temp')[sweep] = Sweep(
            SweepTypes.LINSPACE, 'temps', 35., 39., 3)

    def set_sweeps(self, combine='combinations'):
        result = self.presenter.set_sweeps(1, combine, 1)
        self.replace.assert_called_once()
        return result, self.replace.call_args[0][0]

    def test_set_sweeps(self):
        # the replaced data would update num_batches (see set_data)
        self.replace.side_effect = self.presenter.set_data
        result, data = self.set_sweeps()
        self.assertEqual(result, (0, 6, False, False))
        self.assertIsNotNone(data.dataset)
        self.assertEqual(len(data), 6)

    def test_set_sweeps_filters(self):
        _, data = self.set_sweeps()
        filters = data._dict(4)
        # the old filters are replaced by the sweeps
        self.assertEqual(filters['time_filters'],
                         {'t': {'start': 2., 'end': 3.}})
        self.assertEqual(list(filters['sample_log_filters']), ['temps'])

    def test_set_sweeps_keeps_active_settings(self):
        _, data = self.set_sweeps()
        for index in range(len(data)):
            filters = data._dict(index)
            # the amplitude baseline is stored for every detector
            self.assertEqual(filters['amplitudes'],
                             {'18446744073709551615': 5.})
            self.assertEqual(filters['hist_settings'],
                             {'min_time': 100, 'max_time': 10000,
                              'n_bins': 100})
            # the sweeps choose the data to keep
            self.assertEqual(filters['time_filter_type'], 'Include')

    def test_set_sweeps_labels(self):
        wizard = self.presenter.wizard
        sweep = next(iter(wizard.sweeps('Temp')))
        wizard.sweeps('Temp')[sweep] = Sweep(
            SweepTypes.LINSPACE, 'temps', 35., 39., 2)
        _, data = self.set_sweeps('match')
        self.assertEqual(data.labels,
                         ['t [1–2] × Temp: temps [35–37]',
                          't [2–3] × Temp: temps [37–39]'])

    def test_set_sweeps_mismatch(self):
        # time has 2 subruns and Temp has 3, so they cannot be paired
        with self.assertRaises(GUIError):
            self.presenter.set_sweeps(1, 'match', 1)
        self.replace.assert_not_called()
        # the data is checked before it is changed
        self.assertEqual(len(self.data), NUM_BATCHES)

    def test_set_sweeps_no_data(self):
        self.presenter.clear()
        with self.assertRaises(GUIError):
            self.presenter.set_sweeps(1, 'match', 0)

    def test_labels(self):
        self.data.set_label(1, 'named')
        self.assertEqual(self.presenter.labels(),
                         ['Batch 0', 'named', 'Batch 2'])
        self.assertEqual(batch_searches(self.presenter.batch_options()),
                         [(0, 'Batch 0'), (1, 'named'), (2, 'Batch 2')])

    def test_clear_resets_wizard(self):
        self.presenter.clear()
        self.assertEqual(self.presenter.wizard.axes(), [])
        self.assertIsNone(self.presenter.wizard.data)


if __name__ == '__main__':
    unittest.main()
