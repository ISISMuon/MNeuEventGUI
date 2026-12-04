import os
import sys
import unittest
from unittest import mock

import numpy as np
from MNeuEventLib import BatchData

from MNeuEventGUI.filters.presenter import FilterPresenter, amp_filters
from MNeuEventGUI.test_helpers.unit_test import TestHelper

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.append(parent)

from data_paths import FILE  # noqa: E402

TT = '_time-table'
LT = '_log-table'


def badge_count(title):
    """
    :param title: an accordion title, which is the name of
    the filters and (if there are any) a badge
    :returns: the number on the badge, or None if there is none
    """
    _, *badge = title.children
    return badge[0].children if badge else None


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

    def test_filter_titles(self):
        titles = self.presenter.filter_titles([{'a': 1}, {'b': 2}], [], 2.5)
        self.assertEqual([badge_count(title) for title in titles],
                         [2, None, 1])

    def test_filter_titles_empty(self):
        # an accordion with no filters is not badged
        titles = self.presenter.filter_titles([], [], 0)
        self.assertEqual([badge_count(title) for title in titles],
                         [None] * 3)

    def test_amp_filters(self):
        for amp in (2.5, '2.5', -1):
            self.assertEqual(amp_filters(amp), 1)
        # no threshold is no filter
        for amp in (0, '0', '', None, 'abc'):
            self.assertEqual(amp_filters(amp), 0)


if __name__ == '__main__':
    unittest.main()
