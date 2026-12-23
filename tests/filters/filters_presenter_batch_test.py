import os
import shutil
import tempfile
import unittest
from unittest import mock

from dash import no_update
from dash.exceptions import PreventUpdate
from MNeuEventLib import BatchData

from MNeuEventGUI.amp.presenter import BASELINE
from MNeuEventGUI.filters.presenter import FilterPresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.utils.errors import GUIError
from tests.data_files.filters import LOAD_FILTER_BATCHES
from tests.data_paths import FILE, FILTER

TT = '_time-table'


class FilterPresenterBatchTest(TestHelper):
    """
    Check that the presenter uses the filters for
    the active batch, and keeps the state of the
    widgets that is not in the data for each batch.
    """

    def setUp(self):
        self.presenter = FilterPresenter(2)
        self.data = BatchData(FILE, 64, 2)
        self.presenter.set_data(self.data)

    def test_values(self):
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        self.data.set_ampl_baseline(1, 2.7)
        time_data, _, amp, *_ = self.presenter.values(1)
        self.assertEqual(time_data, [{'Name' + TT: 'first',
                                      'Start' + TT: 0.01,
                                      'End' + TT: 0.02}])
        self.assertEqual(amp, 2.7)
        self.assertEqual(self.presenter.values(0)[:3], ([], [], 0))

    def test_values_header(self):
        self.data.set_time_type(1, 'exclude')
        headers = self.presenter.values(1)[-1]
        self.assertEqual(headers[2]['headerName'], 'Exclude Filter details')
        headers = self.presenter.values(0)[-1]
        self.assertEqual(headers[2]['headerName'], 'Include Filter details')

    def test_values_does_not_change_data(self):
        # changing the data resets the calculated results
        self.data.calculate()
        self.presenter.values(1)
        self.assertFalse(self.data.data_changed())

    def test_load_batch_values(self):
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        values = self.presenter.load_batch_values(1, 2)
        self.assertEqual(values[:8], self.presenter.values(1))
        # no filter file and no number of events
        self.assertEqual(values[8:], ('', self.presenter.no_events_str))

    def test_load_batch_values_no_data(self):
        with self.assertRaises(PreventUpdate):
            FilterPresenter(2).load_batch_values(1, 2)

    def test_load_filter_file(self):
        # the file has more batches than the data had
        self.assertEqual(self.presenter.load_filter_file(FILTER),
                         LOAD_FILTER_BATCHES)
        self.assertEqual(len(self.data), LOAD_FILTER_BATCHES)

        (time_data, log_data, amp, state, min_time, max_time, num_bins,
         _, name, n_events) = self.presenter.load_batch_values(1)
        self.assertEqual(len(time_data), 2)
        self.assertEqual(len(log_data), 1)
        self.assertEqual(amp, 3.14)
        self.assertEqual(state, 'Include')
        self.assertEqual(name, FILTER)
        self.assertEqual(n_events, self.presenter.no_events_str)
        self.assertEqual(sorted(self.data._dict(1)['time_filters']),
                         ['first', 'second'])
        self.assertEqual(self.data._dict(0)['time_filters'], {})
        self.assertEqual(list(self.data._dict(2)['time_filters']),
                         ['third'])
        # matches the file, so the file name is shown
        self.assertFalse(self.presenter.show_file(FILTER, time_data,
                                                  log_data, amp, min_time,
                                                  max_time, num_bins, 1))
        # every batch came from the file
        for batch in range(LOAD_FILTER_BATCHES):
            self.assertEqual(self.presenter.load_batch_values(batch)[8],
                             FILTER)

    def test_load_filter_file_fewer_batches(self):
        presenter = FilterPresenter(4)
        data = BatchData(FILE, 64, 4)
        presenter.set_data(data)
        self.assertEqual(presenter.load_filter_file(FILTER),
                         LOAD_FILTER_BATCHES)
        self.assertEqual(len(data), LOAD_FILTER_BATCHES)
        self.assertEqual(len(presenter._batches), LOAD_FILTER_BATCHES)

    def test_load_filter_file_fail(self):
        bad_file = 'nonexistent_filters.json'
        with self.assertRaises(GUIError) as context:
            self.presenter.load_filter_file(bad_file)

        self.assertEqual(str(context.exception),
                         f'The filter file {bad_file} could not be loaded.')
        # the original error is kept, so the user can see it
        self.assertTrue(isinstance(context.exception.__cause__,
                                   RuntimeError))
        # the batches are unchanged
        self.assertEqual(len(self.presenter._batches), 2)

    def test_load_filter_file_single_batch_file(self):
        # a file saved for one batch is not a file for every batch
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory)
        single = os.path.join(directory, 'single.json')
        self.data.save_filters(0, single)
        with self.assertRaises(GUIError):
            self.presenter.load_filter_file(single)

    def test_show_file_no_file(self):
        self.assertTrue(self.presenter.show_file('', [], [], 0,
                                                 0., 32.768, 2048, 1))

    def test_n_events(self):
        self.data.set_ampl_baseline(1, 2500.)
        self.data.calculate()
        self.assertEqual(self.presenter.n_events(1).children,
                         'Events in this batch: 7,944')

    def test_calculate(self):
        self.data.set_ampl_baseline(1, 2500.)
        result = self.presenter.calculate(1, 1)
        self.assertEqual(result.children, 'Events in this batch: 7,944')
        # every batch is calculated
        self.assertEqual(self.presenter.load_batch_values(0)[9].children,
                         'Events in this batch: 64,147')

    def test_calculate_no_data(self):
        with self.assertRaises(GUIError):
            FilterPresenter(2).calculate(1, 0)

    def test_calculate_with_error(self):
        data = mock.Mock()
        data.calculate.side_effect = RuntimeError("mock throw")
        self.presenter._data = data
        # the global error handler reports this to the user
        with self.assertRaises(RuntimeError):
            self.presenter.calculate(1, 0)

    def test_n_events_kept_when_other_batch_changes(self):
        self.presenter.calculate(1, 0)
        # editing batch 1 resets the results for every batch
        # in the data, but the GUI only uncounts batch 1
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        self.assertTrue(self.data.data_changed())
        self.presenter.uncount(1)
        # so batch 0 keeps its number of events
        self.assertEqual(self.presenter.n_events_text(0).children,
                         'Events in this batch: 64,147')
        self.assertEqual(self.presenter.n_events_text(1),
                         self.presenter.no_events_str)

    def test_set_data_uncounts(self):
        self.presenter.calculate(1, 0)
        self.presenter.set_data(self.data)
        self.assertEqual(self.presenter.n_events_text(0),
                         self.presenter.no_events_str)

    def test_update_N_events(self):
        self.presenter.calculate(1, 0)
        self.presenter.update_N_events([{'colId': 'End' + TT}], 'old', 1)
        self.assertEqual(self.presenter.n_events_text(1),
                         self.presenter.no_events_str)
        self.assertNotEqual(self.presenter.n_events_text(0),
                            self.presenter.no_events_str)

    def test_edit_amp(self):
        self.presenter.calculate(1, 0)
        self.assertEqual(self.presenter.edit_amp(2.5, 1),
                         self.presenter.no_events_str)
        self.assertEqual(self.data._dict(1)['amplitudes'],
                         {str(BASELINE): 2.5})
        self.assertEqual(self.presenter.n_events_text(1),
                         self.presenter.no_events_str)
        self.assertNotEqual(self.presenter.n_events_text(0),
                            self.presenter.no_events_str)

    def test_edit_amp_unchanged(self):
        # e.g. the widget being filled from the data
        self.presenter.calculate(1, 0)
        self.assertEqual(self.presenter.edit_amp(0, 1), no_update)
        self.assertNotEqual(self.presenter.n_events_text(1),
                            self.presenter.no_events_str)

    def test_edit_hist_settings(self):
        self.presenter.calculate(1, 0)
        self.assertEqual(self.presenter.edit_hist_settings(0.5, 15.22,
                                                           1024, 1),
                         self.presenter.no_events_str)
        self.assertEqual(self.data._dict(1)['hist_settings']['n_bins'],
                         1024)
        self.assertNotEqual(self.presenter.n_events_text(0),
                            self.presenter.no_events_str)

    def test_edit_hist_settings_unchanged(self):
        self.presenter.calculate(1, 0)
        self.assertEqual(self.presenter.edit_hist_settings(0., 32.768,
                                                           2048, 1),
                         no_update)

    def test_add_batch(self):
        self.presenter.add_batch()
        self.data.add_batch()
        self.assertEqual(self.presenter.load_batch_values(2)[8:],
                         ('', self.presenter.no_events_str))

    def test_remove_batch(self):
        self.presenter.load_filter_file(FILTER)
        self.presenter.remove_batch(0)
        self.data.remove_batch(0)
        # the later batches move down, keeping the file's values
        time_data, log_data, amp, _, min_time, max_time, num_bins, \
            _, name, _ = self.presenter.load_batch_values(0)
        self.assertEqual(len(time_data), 2)
        self.assertEqual(name, FILTER)
        self.assertFalse(self.presenter.show_file(name, time_data,
                                                  log_data, amp, min_time,
                                                  max_time, num_bins, 0))

    def test_has_filters(self):
        self.assertFalse(self.presenter.has_filters())
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        self.assertTrue(self.presenter.has_filters())

    def test_has_filters_amplitude(self):
        self.presenter.edit_amp(2.5, 1)
        self.assertTrue(self.presenter.has_filters())

    def test_has_filters_no_data(self):
        self.assertFalse(FilterPresenter().has_filters())


if __name__ == '__main__':
    unittest.main()
