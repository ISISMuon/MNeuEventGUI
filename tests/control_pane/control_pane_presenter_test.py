import os
import sys
import unittest
from unittest import mock

import numpy as np
from dash import no_update
from MNeuEventLib import BatchData

from MNeuEventGUI.batch.presenter import default_colour
from MNeuEventGUI.control_pane.presenter import ControlPanePresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.append(parent)
from data_paths import FILE  # noqa: E402

# the tests use several batches
NUM_BATCHES = 3

TT = '_time-table'
LT = '_log-table'


def log_row(name, log, f_type, y0, yN):
    return {'Name' + LT: name,
            'sample' + LT: log,
            'filter' + LT: f_type,
            'y0' + LT: y0,
            'yN' + LT: yN,
            'magic': f_type,
            'y_min' + LT: 0.,
            'y_max' + LT: 1.}


TEMP_ROW = log_row('log_temp', 'Temp', 'between', 0.2, 0.8)
B_ROW = log_row('log_B', 'B', 'above', 0.6, 1.)


class ControlPanePresenterTest(TestHelper):

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)

        self.presenter = ControlPanePresenter(NUM_BATCHES)
        self.presenter.set_data(self.data)

    def make_plot(self, active=0):
        """
        Make the plot, as the callback would.
        :param active: the index of the active batch
        """
        self.presenter.make_plot([], [], False, 0, active)

    def assert_new_plot(self, names):
        """
        Check that new_plot was called once with the
        named sample logs from the data.
        :param names: the expected sample log names
        """
        self.presenter._plot.new_plot.assert_called_once()
        plot_names, logs = self.presenter._plot.new_plot.call_args[0]
        self.assertEqual(plot_names, names)
        self.assertEqual(len(logs), len(names))
        for name, log in zip(names, logs):
            expected = self.data.dataset.get_sample_log(name)
            self.assertEqual(log['name'], name)
            self.assertArrays(log['time'], expected['time'])
            self.assertArrays(log['value'], expected['value'])

    def shading_calls(self):
        """
        :returns: the arguments for each call to
        add_filter_shading
        """
        return [call[0] for call in
                self.presenter.add_filter_shading.call_args_list]

    def mock_plot(self):
        self.presenter._plot.new_plot = mock.Mock()
        self.presenter._plot.plot = mock.Mock()
        self.presenter.add_filter_shading = mock.Mock()

    def test_make_plot_with_real_plot(self):
        self.data.add_log_filter(0, 'log_temp', 'Temp', 36., 37.)
        self.data.add_time_filter(1, 'first', 1., 4.)
        fig = self.presenter.make_plot([], [], False, 0, 0)

        self.assertEqual([trace.name for trace in fig.data], ['Temp'])
        rects = [shape for shape in fig.layout.shapes
                 if shape.type == 'rect']
        # one shaded region per batch, with the active batch last
        self.assertEqual([rect.fillcolor for rect in rects],
                         [default_colour(1), default_colour(2),
                          default_colour(0)])
        # the log filter for batch 0 is drawn with two lines
        lines = [shape.y0 for shape in fig.layout.shapes
                 if shape.type == 'line']
        self.assertEqual(lines, [36., 37.])

    def test_clear(self):
        filters = self.presenter._filters
        self.assertIsNotNone(self.presenter._data)
        self.assertIsNotNone(filters._data)
        self.assertIsNotNone(filters._time.data)
        self.assertIsNotNone(filters._log.data)
        self.assertIsNotNone(filters._amp.data)
        self.assertIsNotNone(filters._hist_settings.data)

        self.presenter.clear()
        self.assertEqual(self.presenter._data, None)
        self.assertEqual(filters._data, None)
        self.assertEqual(filters._time.data, None)
        self.assertEqual(filters._log.data, None)
        self.assertEqual(filters._amp.data, None)
        self.assertEqual(filters._hist_settings.data, None)

    def test_empty(self):
        self.presenter._plot.plot = mock.Mock()
        self.presenter.empty()

        self.assertMockOnce(self.presenter._plot.plot,
                            [[''],
                             [[1]],
                             [[1]]])

    def test_plot_default(self):
        self.presenter._filters._log.default_log = mock.Mock()
        self.presenter._filters._log.default_log.return_value = 'I'
        self.presenter._plot.new_plot = mock.Mock()

        self.presenter.plot_default()
        self.assert_new_plot(['I'])

    def test_plot_default_empty(self):
        self.presenter._plot.plot = mock.Mock()
        self.presenter.clear()

        self.presenter.plot_default()
        self.assertMockOnce(self.presenter._plot.plot,
                            [[''],
                             [[1]],
                             [[1]]])

    def test_enable_controls(self):
        controls, message = self.presenter.enable_controls('run.nxs')
        # the box is not faded, but can still shrink
        self.assertEqual(controls, {'minHeight': 0})
        # the message asking for data is only shown without it
        self.assertEqual(message, {'display': 'none'})

    def test_enable_controls_no_file(self):
        # the file browser was cancelled, or a load failed
        for name in ('', 'None'):
            controls, message = self.presenter.enable_controls(name)
            self.assertEqual(controls['opacity'], 0.25)
            self.assertEqual(controls['pointerEvents'], 'none')
            self.assertEqual(message['color'], 'black')

    def test_plot_log_names_default(self):
        self.assertEqual(self.presenter.plot_log_names([[], [], []]),
                         ['Temp'])

    def test_plot_log_names_union(self):
        # ordered by first appearance, with no repeats
        names = self.presenter.plot_log_names(
            [[B_ROW], [TEMP_ROW, B_ROW],
             [log_row('a', 'I', 'between', 0, 1)]])
        self.assertEqual(names, ['B', 'Temp', 'I'])

    def test_make_plot_empty_data(self):
        self.mock_plot()
        self.presenter.clear()

        self.make_plot()
        self.presenter.add_filter_shading.assert_not_called()

        self.assertMockOnce(self.presenter._plot.plot,
                            [[''],
                             [[1]],
                             [[1]]])

    def test_make_plot_empty_filters(self):
        self.mock_plot()
        self.make_plot()

        self.assert_new_plot(['Temp'])
        # every batch keeps all of the data
        calls = self.shading_calls()
        self.assertEqual(len(calls), NUM_BATCHES)
        for batch, start, stop, log_data, names, outline in calls:
            self.assertEqual(start, [])
            self.assertEqual(stop, [])
            self.assertEqual(log_data, [])
            self.assertEqual(names, ['Temp'])
            self.assertEqual(outline, batch == 0)

    def test_make_plot_active_batch_last(self):
        self.mock_plot()
        self.make_plot(1)

        calls = self.shading_calls()
        self.assertEqual([call[0] for call in calls], [0, 2, 1])
        # only the active batch has an outline
        self.assertEqual([call[5] for call in calls],
                         [False, False, True])

    def test_make_plot_logs_from_all_batches(self):
        self.mock_plot()
        # the filters are read from the data, for every batch
        self.data.add_log_filter(0, 'log_temp', 'Temp', 36., 37.)
        self.data.add_log_filter(2, 'log_B', 'B', 0.7, 0.9)

        self.make_plot()

        self.assert_new_plot(['Temp', 'B'])
        # each batch gets its own log filters
        logs = {batch: [row['Name' + LT] for row in rows]
                for batch, _, _, rows, _, _ in self.shading_calls()}
        self.assertEqual(logs, {0: ['log_temp'], 1: [], 2: ['log_B']})

    def test_make_plot_time_filter(self):
        self.mock_plot()
        self.data.add_time_filter(1, 'time_Filter', 1., 4.)

        self.make_plot()

        calls = {call[0]: call for call in self.shading_calls()}
        # filter times are converted from ns to seconds
        self.assertArrays(calls[1][1], [1.])
        self.assertArrays(calls[1][2], [4.])
        # the other batches are unfiltered
        self.assertEqual(calls[0][1], [])
        self.assertEqual(calls[2][1], [])

    def test_make_plot_adds_time_filter_lines(self):
        self.presenter._plot.new_plot = mock.Mock()
        self.presenter.add_filter_shading = mock.Mock()
        self.presenter.add_time_filter_lines = mock.Mock()

        time_data = [{'Name' + TT: 'time_Filter',
                      'Start' + TT: 1,
                      'End' + TT: 4}]
        self.data.add_time_filter(0, 'time_Filter', 1., 4.)

        self.presenter.make_plot(time_data,
                                 [],
                                 False,
                                 0,
                                 0)

        self.assertMockOnce(self.presenter.add_time_filter_lines,
                            [time_data])

    def test_make_plot_adds_time_filter_lines_when_all_excluded(self):
        self.presenter._plot.new_plot = mock.Mock()
        self.presenter.add_filter_shading = mock.Mock()
        self.presenter.add_time_filter_lines = mock.Mock()

        time_data = [{'Name' + TT: 'everything',
                      'Start' + TT: 1,
                      'End' + TT: 4}]
        self.data.add_time_filter(0, 'everything', 1., 4.)
        self.data.set_time_type(0, 'Exclude')

        # the filters keep no data
        with mock.patch('MNeuEventGUI.control_pane.presenter.'
                        '_get_filter_times',
                        return_value=([], [])):
            self.presenter.make_plot(time_data,
                                     [],
                                     False,
                                     0,
                                     0)

        # batch 0 keeps no data, so it has nothing to shade
        # (the unfiltered batches keep everything)
        self.assertEqual([call[0] for call in self.shading_calls()],
                         [1, 2])
        self.assertMockOnce(self.presenter.add_time_filter_lines,
                            [time_data])

    def test_add_time_filter_lines(self):
        self.presenter._plot.add_vline = mock.Mock()

        self.presenter.add_time_filter_lines([{'Name' + TT: 'unit',
                                               'Start' + TT: 0.4,
                                               'End' + TT: 0.6},
                                              {'Name' + TT: 'test',
                                               'Start' + TT: 0.2,
                                               'End' + TT: 0.7},
                                              ])

        self.assertEqual(self.presenter._plot.add_vline.call_count, 4)
        values = [args[0][0] for args in
                  self.presenter._plot.add_vline.call_args_list]
        self.assertArrays(values, [0.4, 0.6, 0.2, 0.7])

    def test_set_data(self):
        reset = mock.Mock()
        self.presenter._plot.reset_plot_range = reset
        # the batch presenter needs the number of batches
        data = mock.MagicMock()
        data.__len__.return_value = 3
        data.dataset.get_frame_times = mock.Mock(
            return_value=np.array([0.1, 3, 6, 11]))

        self.presenter.set_data(data)

        self.assertEqual(reset.call_count, 1)
        self.assertEqual(self.presenter._data, data)
        self.assertEqual(self.presenter._filters._data, data)
        self.assertEqual(self.presenter._batch._data, data)
        self.assertEqual(self.presenter._batch.num_batches, 3)

    def test_headers(self):
        # just check the number of header groups
        self.assertEqual(len(self.presenter.headers), 3)

    def test_refresh(self):
        self.data.set_time_type(1, 'exclude')
        self.data.add_time_filter(1, 'first', 0.01, 0.02)
        self.data.set_ampl_baseline(1, 2.7)
        self.data.set_histogram_settings(1, 0.5, 15.22, 1024)

        (data, log_data, amp, state,
         min_time, max_time,
         num_bins, cols) = self.presenter.refresh(1)

        self.assertEqual(data, [{'Name' + TT: 'first',
                                 'Start' + TT: 0.01,
                                 'End' + TT: 0.02}])
        self.assertEqual(log_data, [])
        self.assertEqual(amp, 2.7)
        self.assertEqual(state, 'Exclude')
        self.assertEqual(min_time, 0.5)
        self.assertEqual(max_time, 15.22)
        self.assertEqual(num_bins, 1024)
        self.assertEqual(cols[2]['headerName'], 'Exclude Filter details')

        # the other batches are unchanged
        values = self.presenter.refresh(0)
        self.assertEqual(values[0], [])
        self.assertEqual(values[3], 'Include')


class BatchPlotTest(TestHelper):
    """
    Tests for the plot after the batches change.
    """

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.presenter = ControlPanePresenter(NUM_BATCHES)
        self.presenter.set_data(self.data)

    def test_initial_batches(self):
        presenter = ControlPanePresenter()
        self.assertEqual(presenter.num_batches, 1)

    def test_make_plot_after_remove(self):
        self.presenter._batch.remove_batch(None, 0)
        self.presenter._plot = mock.Mock()
        self.presenter.add_filter_shading = mock.Mock()
        self.presenter.make_plot([], [], False, 0, 1)
        calls = [call[0] for call in
                 self.presenter.add_filter_shading.call_args_list]
        self.assertEqual([call[0] for call in calls], [0, 1])
        self.assertEqual([call[-1] for call in calls], [False, True])


class DisplayHoverTest(TestHelper):

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.presenter = ControlPanePresenter(NUM_BATCHES)
        self.presenter.set_data(self.data)
        self.hover = {'points': [{'bbox': [1, 2, 3, 4],
                                  'x': 0.5,
                                  'y': 0.5}]}

    def check_hover_text(self, hover, x, status):
        """
        Check the tooltip text.
        :param hover: the tooltip
        :param x: the expected x value
        :param status: the expected status line for each batch
        """
        expect = ['Data Point',
                  f'x: {x:.3f},  y: 0.500',
                  'Status',
                  *status]
        self.assertEqual([child.children for child in hover.children],
                         expect)

    def hover_at(self, x):
        self.hover['points'][0]['x'] = x
        return self.hover

    def test_none(self):
        result = self.presenter.display_hover(None)
        self.assertEqual(result, (False, no_update, no_update))

    def test_no_data(self):
        presenter = ControlPanePresenter(NUM_BATCHES)
        result = presenter.display_hover(self.hover)
        self.assertEqual(result, (False, no_update, no_update))

    def test_no_filters(self):
        # a batch with no filters keeps all of the data
        self.data.set_time_type(1, 'exclude')
        result = self.presenter.display_hover(self.hover)
        self.assertEqual(result[0], True)
        self.assertArrays(result[1], [1, 2, 3, 4])
        self.check_hover_text(result[2], 0.5,
                              ['Subrun 0: Keep data: True',
                               'Subrun 1: Keep data: True',
                               'Subrun 2: Keep data: True'])

    def test_filters_per_batch(self):
        self.data.add_time_filter(0, 'unit', 0.4, 0.6)
        self.data.add_time_filter(0, 'test', 0.2, 0.7)
        self.data.set_time_type(1, 'exclude')
        self.data.add_time_filter(1, 'test', 0.2, 0.7)
        self.data.set_time_type(2, 'exclude')
        self.data.add_time_filter(2, 'unit', 0.4, 0.6)
        result = self.presenter.display_hover(self.hover)
        lines = [child.children for child in result[2].children][3:]
        # the data does not keep the order the filters were added
        self.assertIn(lines[0],
                      ['Subrun 0: Keep data: True. Added by: unit, test',
                       'Subrun 0: Keep data: True. Added by: test, unit'])
        self.assertEqual(lines[1:],
                         ['Subrun 1: Keep data: False. Removed by: test',
                          'Subrun 2: Keep data: False. Removed by: unit'])

    def test_not_over_filters(self):
        self.data.add_time_filter(0, 'unit', 0.4, 0.6)
        self.data.set_time_type(1, 'exclude')
        self.data.add_time_filter(1, 'unit', 0.4, 0.6)
        result = self.presenter.display_hover(self.hover_at(0.2))
        # batch 1 excludes nothing here, but the point is before
        # the first frame, so it has no data to keep either
        self.check_hover_text(result[2], 0.2,
                              ['Subrun 0: Keep data: False',
                               'Subrun 1: Keep data: False',
                               'Subrun 2: Keep data: True'])

    def test_log_filter(self):
        # the sample log is 36 K from 1 s to 3 s
        self.data.add_log_filter(0, 'log_temp', 'Temp', 35.5, 36.5)
        self.data.add_time_filter(1, 'unit', 0., 4.)
        self.data.add_log_filter(1, 'log_temp', 'Temp', 35.5, 36.5)
        result = self.presenter.display_hover(self.hover_at(2.))
        self.check_hover_text(result[2], 2.,
                              ['Subrun 0: Keep data: True',
                               'Subrun 1: Keep data: True. Added by: unit',
                               'Subrun 2: Keep data: True'])

    def test_outside_log_filter(self):
        # the data is kept by the time filter, but the sample
        # log is outside of the log filter at 3.5 s
        self.data.add_log_filter(0, 'log_temp', 'Temp', 35.5, 36.5)
        self.data.add_time_filter(1, 'unit', 0., 4.)
        self.data.add_log_filter(1, 'log_temp', 'Temp', 35.5, 36.5)
        result = self.presenter.display_hover(self.hover_at(3.5))
        self.check_hover_text(result[2], 3.5,
                              ['Subrun 0: Keep data: False',
                               'Subrun 1: Keep data: False. Added by: unit',
                               'Subrun 2: Keep data: True'])



class ControlPaneDataTest(TestHelper):
    """
    Tests for loading and replacing the data.
    """

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.presenter = ControlPanePresenter(NUM_BATCHES)
        self.presenter.set_data(self.data)
        self.wizard = self.presenter._batch.wizard
        self.wizard.add_time_axis()

    def test_set_data_resets_wizard(self):
        self.presenter.set_data(BatchData(FILE, 64, NUM_BATCHES))
        self.assertEqual(self.wizard.axes(), [])

    def test_replace_data(self):
        new = BatchData(FILE, 64, 5)
        self.presenter.replace_data(new)
        self.assertIs(self.presenter.data, new)
        self.assertIs(self.presenter._filters._data, new)
        self.assertIs(self.presenter._filters._log.data, new)
        self.assertIs(self.wizard.data, new)
        self.assertEqual(self.presenter.num_batches, 5)
        self.assertEqual(len(self.presenter._filters._batches), 5)
        # the wizard keeps its sweeps, so they can be changed
        self.assertTrue(self.wizard.has_time())


if __name__ == '__main__':
    unittest.main()
