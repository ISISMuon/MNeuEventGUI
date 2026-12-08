import unittest
from unittest import mock

from dash.exceptions import PreventUpdate
from MNeuEventLib import BatchData

from MNeuEventGUI.log.selector.presenter import SampleLogSelectorPresenter
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from tests.data_paths import FILE


class SampleLogSelectorPresenterTest(TestHelper):

    @mock.patch("MNeuEventGUI.log.selector.presenter.SampleLogSelectorView")
    def setUp(self, view):
        self.excluded = []
        self.presenter = SampleLogSelectorPresenter(
            'test-selector', lambda: self.excluded)
        self.data = BatchData(FILE, 64, 1)
        self.presenter.set_data(self.data)

    def test_init(self):
        presenter = SampleLogSelectorPresenter('other')
        self.assertEqual(presenter.component_id('-modal'), 'other-modal')
        self.assertIsNone(presenter.data)
        self.assertEqual(presenter._defaults, ['Temp_Sample', 'Temp'])
        self.assertEqual(presenter._excluded(), [])

    def test_options(self):
        self.assertArrays(self.presenter.options(), ['B', 'I', 'Temp'])

    def test_options_excluded(self):
        self.excluded = ['B', 'Temp']
        self.assertArrays(self.presenter.options(), ['I'])

    def test_options_no_data(self):
        self.presenter.set_data(None)
        self.assertEqual(self.presenter.options(), [])

    def test_default_log_default(self):
        self.assertEqual(self.presenter.default_log(), 'Temp')

    def test_default_log_no_data(self):
        self.presenter.set_data(None)
        self.assertEqual(self.presenter.default_log(), '')

    def test_default_log_no_default(self):
        self.presenter._defaults = ['not a log']
        # use the first log
        self.assertEqual(self.presenter.default_log(), 'B')

    def test_default_log_second_default(self):
        self.presenter._defaults = ['not a log', 'I']
        self.assertEqual(self.presenter.default_log(), 'I')

    def test_default_log_excluded(self):
        # an excluded default is skipped
        self.excluded = ['Temp']
        self.assertEqual(self.presenter.default_log(), 'B')

    def test_default_log_all_excluded(self):
        self.excluded = ['B', 'I', 'Temp']
        self.assertEqual(self.presenter.default_log(), '')

    def test_fill_default(self):
        self.assertTrue(self.presenter.open())
        options, value = self.presenter.fill(True)
        self.assertArrays(options, ['B', 'I', 'Temp'])
        self.assertEqual(value, 'Temp')

    def test_fill_initial(self):
        self.presenter.open('B')
        options, value = self.presenter.fill(True)
        self.assertArrays(options, ['B', 'I', 'Temp'])
        self.assertEqual(value, 'B')

    def test_fill_excluded(self):
        self.excluded = ['Temp']
        options, value = self.presenter.fill(True)
        self.assertArrays(options, ['B', 'I'])
        self.assertEqual(value, 'B')

    def test_fill_closed(self):
        with self.assertRaises(PreventUpdate):
            self.presenter.fill(False)

    def test_show_log_data(self):
        self.presenter._plot.new_plot = mock.Mock()

        result = self.presenter.show_log_data('B')
        self.presenter._plot.new_plot.assert_called_once()
        self.assertEqual(result[1], 'Max: 1.000')
        self.assertEqual(result[2], 'Mean: 0.885')
        self.assertEqual(result[3], 'Min: 0.697')
        self.assertEqual(result[4], 'Sigma (std): 0.112')

    def test_show_log_data_no_name(self):
        with self.assertRaises(PreventUpdate):
            self.presenter.show_log_data(None)

    def test_confirm(self):
        self.presenter.open('B')
        self.presenter._plot.fig = 'fig'
        self.assertEqual(self.presenter.confirm(1, 'I'), (False, 'I'))
        self.assertIsNone(self.presenter._plot.fig)
        self.assertIsNone(self.presenter._initial)

    def test_cancel(self):
        self.presenter.open('B')
        self.presenter._plot.fig = 'fig'
        self.assertFalse(self.presenter.cancel(1))
        self.assertIsNone(self.presenter._plot.fig)
        self.assertIsNone(self.presenter._initial)


if __name__ == '__main__':
    unittest.main()
