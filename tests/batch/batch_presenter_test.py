import unittest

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
from tests.data_paths import FILE

# the tests use several batches
NUM_BATCHES = 3


class BatchUtilsTest(unittest.TestCase):

    def test_batch_file_names(self):
        self.assertEqual(batch_file_names('/a/out.nxs', 2),
                         ['/a/out_0.nxs', '/a/out_1.nxs'])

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
        self.assertEqual(self.presenter.batch_options(),
                         [{'label': 'Batch 0', 'value': 0},
                          {'label': 'Batch 1', 'value': 1},
                          {'label': 'Batch 2', 'value': 2}])

    def test_batch_controls_middle(self):
        (options, prev_disabled, next_disabled,
         remove_disabled, swatch) = self.presenter.batch_controls(1, 3)
        self.assertEqual(len(options), NUM_BATCHES)
        self.assertFalse(prev_disabled)
        self.assertFalse(next_disabled)
        self.assertFalse(remove_disabled)
        self.assertEqual(swatch['backgroundColor'], batch_colour(1))

    def test_batch_controls_ends(self):
        # the previous and next buttons wrap around
        for active in (0, 2):
            _, prev_disabled, next_disabled, _, _ = \
                self.presenter.batch_controls(active, 3)
            self.assertFalse(prev_disabled)
            self.assertFalse(next_disabled)

    def test_batch_controls_only_batch(self):
        presenter = BatchPresenter(FilterPresenter())
        _, prev_disabled, next_disabled, remove_disabled, _ = \
            presenter.batch_controls(0, 1)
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
        self.assertEqual(self.presenter.batch_options(),
                         [{'label': 'Batch 0', 'value': 0},
                          {'label': 'Batch 1', 'value': 1}])


if __name__ == '__main__':
    unittest.main()
