import unittest

from dash import no_update
from MNeuEventLib import BatchData

from MNeuEventGUI.batch.presenter import (
    BATCH_COLOURS,
    INITIAL_BATCHES,
    BatchPresenter,
    batch_colour,
    batch_file_names,
    batch_label,
)
from MNeuEventGUI.filters.presenter import FilterPresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.utils.errors import GUIError
from tests.data_files.filters import LOAD_FILTER_BATCHES
from tests.data_paths import FILE, FILTER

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

    def test_load_filter_file(self):
        # the file has the same number of batches, so
        # the active batch stays the same
        self.assertEqual(self.presenter.load_filter_file(FILTER, 2),
                         (2, LOAD_FILTER_BATCHES))
        self.assertEqual(self.presenter.num_batches, LOAD_FILTER_BATCHES)
        self.assertEqual(list(self.data._dict(2)['time_filters']),
                         ['third'])

    def test_load_filter_file_fewer_batches(self):
        presenter, data = self.make_presenter(LOAD_FILTER_BATCHES + 2)
        # the active batch is not in the file, so the first is active
        self.assertEqual(
            presenter.load_filter_file(FILTER, LOAD_FILTER_BATCHES + 1),
            (0, LOAD_FILTER_BATCHES))
        self.assertEqual(len(data), LOAD_FILTER_BATCHES)
        self.assertEqual(batch_searches(presenter.batch_options()),
                         [(k, f'Batch {k}')
                          for k in range(LOAD_FILTER_BATCHES)])
        # the previous, next and remove buttons are enabled
        self.assertEqual(presenter.batch_controls()[1:],
                         (False, False, False))

    def test_load_filter_file_more_batches(self):
        presenter, data = self.make_presenter(1)
        self.assertEqual(presenter.load_filter_file(FILTER, 0),
                         (0, LOAD_FILTER_BATCHES))
        self.assertEqual(len(data), LOAD_FILTER_BATCHES)
        self.assertEqual(len(presenter._filters._batches),
                         LOAD_FILTER_BATCHES)

    def test_load_filter_file_cancelled(self):
        self.assertEqual(self.presenter.load_filter_file('None', 1),
                         (no_update, no_update))
        self.assertEqual(self.presenter.load_filter_file(None, 1),
                         (no_update, no_update))
        self.assertEqual(self.presenter.num_batches, NUM_BATCHES)

    def test_load_filter_file_fail(self):
        with self.assertRaises(GUIError):
            self.presenter.load_filter_file('nonexistent.json', 1)
        self.assertEqual(self.presenter.num_batches, NUM_BATCHES)

    @staticmethod
    def make_presenter(num_batches):
        """
        :param num_batches: the number of batches
        :returns: a batch presenter with data, and the data
        """
        data = BatchData(FILE, 64, num_batches)
        filters = FilterPresenter(num_batches)
        filters.set_data(data)
        presenter = BatchPresenter(filters, num_batches)
        presenter.set_data(data)
        return presenter, data


if __name__ == '__main__':
    unittest.main()
