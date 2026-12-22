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
        self.data = BatchData(FILE, 64, 1)
        self.presenter = SampleLogSelectorPresenter(
            'test-selector', lambda: self.data, lambda: self.excluded)

    def test_options(self):
        self.assertArrays(self.presenter.options(), ['B', 'I', 'Temp'])

    def test_options_excluded(self):
        self.excluded = ['B', 'Temp']
        self.assertArrays(self.presenter.options(), ['I'])

    def test_options_no_data(self):
        self.data = None
        self.assertEqual(self.presenter.options(), [])

    def test_default_log(self):
        # the defaults, the excluded logs, and the expected log
        cases = [(['Temp_Sample', 'Temp'], [], 'Temp'),
                 # with no default, the first log is used
                 (['not a log'], [], 'B'),
                 (['not a log', 'I'], [], 'I'),
                 # an excluded default is skipped
                 (['Temp_Sample', 'Temp'], ['Temp'], 'B'),
                 (['Temp_Sample', 'Temp'], ['B', 'I', 'Temp'], '')]
        for defaults, excluded, expected in cases:
            with self.subTest(defaults=defaults, excluded=excluded):
                self.presenter._defaults = defaults
                self.excluded = excluded
                self.assertEqual(self.presenter.default_log(), expected)

    def test_default_log_no_data(self):
        self.data = None
        self.assertEqual(self.presenter.default_log(), '')

    def test_default_log_given_options(self):
        self.assertEqual(self.presenter.default_log(['I']), 'I')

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

    def assert_closes(self, close, expected):
        """
        Check that closing the pop up gives the expected result,
        and forgets the plot and the sample log it opened on.
        :param close: the function that closes the pop up
        :param expected: what it should return
        """
        self.presenter.open('B')
        self.presenter._plot.fig = 'fig'
        self.assertEqual(close(), expected)
        self.assertIsNone(self.presenter._plot.fig)
        self.assertIsNone(self.presenter._initial)

    def test_confirm(self):
        self.assert_closes(lambda: self.presenter.confirm(1, 'I'),
                           (False, 'I'))

    def test_cancel(self):
        self.assert_closes(lambda: self.presenter.cancel(1), False)


if __name__ == '__main__':
    unittest.main()
