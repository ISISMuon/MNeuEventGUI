import unittest
from unittest import mock

from MNeuEventLib import BatchData

from MNeuEventGUI.batch.presenter import default_colour
from MNeuEventGUI.control_pane.presenter import ControlPanePresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from tests.data_paths import FILE

# the tests use several batches
NUM_BATCHES = 3

LT = '_log-table'

B_ROW = {'Name' + LT: 'log_B',
         'sample' + LT: 'B',
         'filter' + LT: 'above',
         'y0' + LT: 0.6,
         'yN' + LT: 1.,
         'magic': 'above',
         'y_min' + LT: 0.,
         'y_max' + LT: 1.}


class AddFilterShadingTest(TestHelper):
    """
    Tests for the shaded regions of a single batch.
    """

    def setUp(self):
        self.data = BatchData(FILE, 64, NUM_BATCHES)
        self.presenter = ControlPanePresenter(NUM_BATCHES)
        self.presenter.set_data(self.data)
        self.plot = mock.Mock()
        self.plot._min = 0.
        self.plot._max = 4.
        self.presenter._plot = self.plot

    def test_none(self):
        self.presenter.add_filter_shading(1, [], [], [], ['Temp'], True)
        self.plot.add_shaded_region.assert_called_once_with(
            0., 4., default_colour(1), True)
        self.plot.add_rect.assert_not_called()
        self.plot.add_band.assert_not_called()

    def test_time(self):
        self.presenter.add_filter_shading(2, [1, 3], [2, 4], [],
                                          ['Temp'], False)
        self.assertEqual(self.plot.add_shaded_region.call_args_list,
                         [mock.call(1, 2, default_colour(2), False),
                          mock.call(3, 4, default_colour(2), False)])
        self.plot.add_rect.assert_not_called()

    def test_log(self):
        self.presenter.add_filter_shading(0, [1], [2], [B_ROW],
                                          ['B'], True)
        self.plot.add_shaded_region.assert_not_called()
        self.plot.add_band.assert_not_called()
        self.plot.add_rect.assert_called_once_with(
            1, 0.6, 2, 1., '', default_colour(0), True)
        self.assertEqual(self.plot.add_hline.call_args_list,
                         [mock.call(0.6, row=1, colour=default_colour(0)),
                          mock.call(1., row=1, colour=default_colour(0))])

    def test_log_on_second_subplot(self):
        # the batch only filters on the second sample log,
        # so the first is shaded for the full height
        self.presenter.add_filter_shading(1, [1], [2], [B_ROW],
                                          ['Temp', 'B'], False)
        self.assertEqual(self.plot.add_rect.call_args_list,
                         [mock.call(1, 0, 2, 1, '', default_colour(1),
                                    False, domain=True),
                          mock.call(1, 0.6, 2, 1., '2', default_colour(1),
                                    False)])
        self.assertEqual(self.plot.add_hline.call_args_list,
                         [mock.call(0.6, row=2, colour=default_colour(1)),
                          mock.call(1., row=2, colour=default_colour(1))])


if __name__ == '__main__':
    unittest.main()
