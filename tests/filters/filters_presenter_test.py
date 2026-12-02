import os
import sys
import unittest
from unittest import mock

import numpy as np
from dash import no_update
from dash.exceptions import PreventUpdate
from MNeuEventLib import BatchData

from MNeuEventGUI.amp.presenter import BASELINE
from MNeuEventGUI.filters.presenter import FilterPresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.utils.errors import GUIError

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.append(parent)

from data_paths import FILE, FILTER  # noqa: E402

TT = '_time-table'
LT = '_log-table'


def load_data():
    """
    Load the test data file.
    :returns: a BatchData object with a single filter set
    """
    return BatchData(FILE, 64, 1)


class FilterPresenterTest(TestHelper):

    def setUp(self):
        self.presenter = FilterPresenter()

    def set_file_data(self):
        """
        Set up the presenter as if a filter file
        had been loaded. Uses fake values for the
        tables (should be dicts, but just checks they match)
        """
        self.presenter._batches[0].update(file='test.json', time='time',
                                          log='log', amp=2)
        data = load_data()
        data.set_histogram_settings(0, 0., 1., 2)
        self.presenter._data = data

    def test_show_file_match(self):
        self.set_file_data()
        self.assertFalse(self.presenter.show_file('test.json', 'time', 'log',
                                                  2, 0., 1., 2, 0))

    def test_show_file_match_amp_fails(self):
        self.set_file_data()
        self.assertTrue(self.presenter.show_file('test.json', 'time', 'log',
                                                 4, 0., 1., 2, 0))

    def test_show_file_time_match(self):
        self.set_file_data()
        self.assertTrue(self.presenter.show_file('test.json', 'time', 'new',
                                                 2, 0., 1., 2, 0))

    def test_show_file_log_match(self):
        self.set_file_data()
        self.assertTrue(self.presenter.show_file('test.json', 'new', 'log',
                                                 2, 0., 1., 2., 0))

    def test_show_file_hist_fails(self):
        """
        Test that histogram settings changing causes a non-match.
        """
        self.set_file_data()
        for hist_settings in [
            (1., 1., 2),
            (0., 2., 2),
            (0., 1., 5),
            ]:
            self.assertTrue(
                self.presenter.show_file('test.json', 'time', 'log', 2,
                                         *hist_settings, 0)
                )

    def test_show_file_no_match(self):
        self.set_file_data()
        self.assertTrue(self.presenter.show_file('test.json', 'unit', 'test',
                                                 3, 5., 6.5, 7, 0))

    def test_headers(self):
        self.assertEqual(len(self.presenter.headers), 3)

    def test_set_data(self):
        data = mock.Mock()
        # frame times are in ns
        data.dataset.get_frame_times.return_value = np.array([1e9, 2e9, 6e9])

        self.presenter._time.set_time_range = mock.Mock()

        self.presenter.set_data(data)
        self.presenter._time.set_time_range.assert_called_once()
        start, end = self.presenter._time.set_time_range.call_args[0]
        self.assertAlmostEqual(start, 1)
        self.assertAlmostEqual(end, 6 + 32e-6)
        self.assertEqual(self.presenter._data, data)
        self.assertEqual(self.presenter._time.data, data)
        self.assertEqual(self.presenter._log.data, data)

    def test_get_log_y_range_between(self):
        log = {'magic': 'between',
               'sample' + LT: 'Temp',
               'y0' + LT: 36,
               'yN' + LT: 37,
               'y_min' + LT: 35,
               'y_max' + LT: 39}

        self.presenter.set_data(load_data())
        low, high = self.presenter.get_log_y_range(log)
        self.assertEqual(low, 36)
        self.assertEqual(high, 37)

    def test_get_log_y_range_below(self):
        log = {'magic': 'below',
               'sample' + LT: 'Temp',
               'y0' + LT: 36,
               'yN' + LT: 37,
               'y_min' + LT: 35,
               'y_max' + LT: 39}

        self.presenter.set_data(load_data())
        low, high = self.presenter.get_log_y_range(log)
        self.assertEqual(low, 35)
        self.assertEqual(high, 37)

    def test_get_log_y_range_above(self):
        log = {'magic': 'above',
               'sample' + LT: 'Temp',
               'y0' + LT: 36,
               'yN' + LT: 37,
               'y_min' + LT: 35,
               'y_max' + LT: 39}

        self.presenter.set_data(load_data())
        low, high = self.presenter.get_log_y_range(log)
        self.assertEqual(low, 36)
        self.assertEqual(high, 39)

    def test_n_events_no_filters(self):
        self.presenter._data = load_data()
        self.presenter._data.calculate()
        N_str = self.presenter.n_events(0)
        self.assertEqual(N_str.children,
                         'Events in this batch: 64,147')

    def test_n_events_amp_filter(self):
        data = load_data()
        data.set_ampl_baseline(0, 2500.)
        self.presenter._data = data
        self.presenter._data.calculate()
        N_str = self.presenter.n_events(0)
        self.assertEqual(N_str.children,
                         'Events in this batch: 7,944')

    def test_n_events_with_exclude_filter(self):
        data = load_data()
        data.set_time_type(0, 'exclude')
        data.add_time_filter(0, 'unit', 0.1, 1.2)
        self.presenter._data = data
        self.presenter._data.calculate()
        N_str = self.presenter.n_events(0)
        self.assertEqual(N_str.children,
                         'Events in this batch: 57,653')

    def test_n_events_with_include_filter(self):
        data = load_data()
        data.set_time_type(0, 'include')
        data.add_time_filter(0, 'unit', 0.1, 1.2)
        self.presenter._data = data
        self.presenter._data.calculate()
        N_str = self.presenter.n_events(0)
        self.assertEqual(N_str.children,
                         'Events in this batch: 6,494')

    def test_n_events_with_log_filter(self):
        data = load_data()
        data.add_log_filter_above(0, 'log', 'Temp', 35.5)
        self.presenter._data = data
        self.presenter._data.calculate()
        N_str = self.presenter.n_events(0)
        self.assertEqual(N_str.children,
                         'Events in this batch: 58,972')

    def test_load_include(self):
        data = load_data()
        data.set_time_type(0, 'include')
        data.add_time_filter(0, 'unit', 1., 2.)
        data.add_time_filter(0, 'test', 3., 4.)
        data.add_log_filter(0, 'log_default_1', 'Temp', 36., 37.)
        data.set_ampl_baseline(0, 1.2)
        data.set_histogram_settings(0, 0.5, 15.22, 1024)
        self.presenter.set_data(data)

        (times, logs, amps, state,
         min_time, max_time,
         num_bins, headers) = self.presenter.values(0)
        self.assertEqual(state, 'Include')
        # the data does not preserve the order the filters were added
        self.assertCountEqual(times, [{'Name' + TT: 'unit',
                                     'Start' + TT: 1,
                                     'End' + TT: 2},
                                    {'Name' + TT: 'test',
                                     'Start' + TT: 3,
                                     'End' + TT: 4}])
        self.assertEqual(logs, [{'Name_log-table': 'log_default_1',
                                 'filter_log-table': 'between',
                                 'magic': 'between',
                                 'sample_log-table': 'Temp',
                                 'y0_log-table': 36,
                                 'yN_log-table': 37,
                                 'y_max_log-table': 39.0,
                                 'y_min_log-table': 35.0}
                                ])
        self.assertEqual(amps, 1.2)
        # the data stores times in ns, the GUI uses microseconds
        self.assertEqual(min_time, 0.5)
        self.assertEqual(max_time, 15.22)
        self.assertEqual(num_bins, 1024)
        self.assertEqual(len(headers), 3)
        self.assertEqual(headers[2]['headerName'], 'Include Filter details')

    def test_load_exclude(self):
        data = load_data()
        data.set_time_type(0, 'exclude')
        data.add_time_filter(0, 'more', 5., 6.)
        data.add_time_filter(0, 'tests', 7., 8.)
        data.set_ampl_baseline(0, 1.2)
        self.presenter.set_data(data)

        (times, logs, amps, state,
         min_time, max_time,
         num_bins, headers) = self.presenter.values(0)
        self.assertEqual(state, 'Exclude')
        # the data does not preserve the order the filters were added
        self.assertCountEqual(times, [{'Name' + TT: 'more',
                                     'Start' + TT: 5,
                                     'End' + TT: 6},
                                    {'Name' + TT: 'tests',
                                     'Start' + TT: 7,
                                     'End' + TT: 8}])
        self.assertEqual(logs, [])
        self.assertEqual(amps, 1.2)
        # the defaults from the data
        self.assertEqual(min_time, 0.)
        self.assertEqual(max_time, 32.768)
        self.assertEqual(num_bins, 2048)
        self.assertEqual(len(headers), 3)
        self.assertEqual(headers[2]['headerName'], 'Exclude Filter details')

    def test_update_N_events_success(self):
        for col_id in ['Start_time-table',
                       'End_time-table',
                       'filter_log-table',
                       'y0_log-table',
                       'yN_log-table',]:
            result = self.presenter.update_N_events(
                    [{'colId': col_id}], 'old'
                    , 0)
            self.assertEqual(result, 'Events in this batch: Not Calculated')

    def test_update_N_events_fail(self):
        result = self.presenter.update_N_events([{'colId': 'unit test'}],
                                                'old', 0)
        self.assertEqual(result, 'old')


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

    def test_fill(self):
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        values = self.presenter.fill(1, 2)
        self.assertEqual(values[:8], self.presenter.values(1))
        # no filter file and no number of events
        self.assertEqual(values[8:], ('', self.presenter.no_events_str))

    def test_fill_no_data(self):
        with self.assertRaises(PreventUpdate):
            FilterPresenter(2).fill(1, 2)

    def test_load_filter_file(self):
        (time_data, log_data, amp, state, min_time, max_time, num_bins,
         _, name, n_events) = self.presenter.load_filter_file(FILTER, 1)
        self.assertEqual(len(time_data), 2)
        self.assertEqual(len(log_data), 1)
        self.assertEqual(amp, 3.14)
        self.assertEqual(state, 'Include')
        self.assertEqual(name, FILTER)
        self.assertEqual(n_events, self.presenter.no_events_str)
        self.assertEqual(sorted(self.data._dict(1)['time_filters']),
                         ['first', 'second'])
        self.assertEqual(self.data._dict(0)['time_filters'], {})
        # matches the file, so the file name is shown
        self.assertFalse(self.presenter.show_file(FILTER, time_data,
                                                  log_data, amp, min_time,
                                                  max_time, num_bins, 1))
        # the file name is only shown for its batch
        self.assertEqual(self.presenter.fill(1)[8], FILTER)
        self.assertEqual(self.presenter.fill(0)[8], '')

    def test_load_filter_file_fail(self):
        bad_file = 'nonexistent_filters.json'
        with self.assertRaises(GUIError) as context:
            self.presenter.load_filter_file(bad_file, 1)

        self.assertEqual(str(context.exception),
                         f'The filter file {bad_file} could not be loaded.')
        # the original error is kept, so the user can see it
        self.assertTrue(isinstance(context.exception.__cause__,
                                   RuntimeError))

    def test_load_filter_file_none(self):
        # the file browser was cancelled
        self.assertEqual(self.presenter.load_filter_file('None', 1),
                         (no_update,) * 10)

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
        self.assertEqual(self.presenter.fill(0)[9].children,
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
        # changing a batch resets all of the data's results
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        self.presenter.uncount(1)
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
        self.assertEqual(self.presenter.fill(2)[8:],
                         ('', self.presenter.no_events_str))

    def test_remove_batch(self):
        self.presenter.load_filter_file(FILTER, 1)
        self.presenter.remove_batch(0)
        self.data.remove_batch(0)
        # the later batch moves down
        self.assertEqual(self.presenter.fill(0)[8], FILTER)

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
