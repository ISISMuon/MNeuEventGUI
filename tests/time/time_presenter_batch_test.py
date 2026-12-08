import unittest
from unittest import mock

from MNeuEventLib import BatchData

from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.time.presenter import TIME_TABLE, TimePresenter
from MNeuEventGUI.utils.errors import GUIError
from tests.data_paths import FILE


def get_validation_data_start(new_value):
    change = [{'rowIndex': 1,
               'rowId': '1',
               'data': {'Delete_time-table': '',
                        'Name_time-table': 'default_2',
                        'Start_time-table': new_value,
                        'End_time-table': 1100},
               'oldValue': 800,
               'value': new_value,
               'colId': 'Start_time-table',
               'timestamp': 10}]

    data = [{'Delete_time-table': '',
             'Name_time-table': 'default_1',
             'Start_time-table': 400,
             'End_time-table': 600},
            {'Delete_time-table': '',
             'Name_time-table': 'default_2',
             'Start_time-table': new_value,
             'End_time-table': 1100}]

    return change, data


class TimePresenterBatchTest(TestHelper):
    """
    Check that the presenter only changes the
    filters for the active batch.
    """

    @mock.patch("MNeuEventGUI.time.presenter.TimeView")
    def setUp(self, view):
        self.presenter = TimePresenter()
        self.data = BatchData(FILE, 64, 2)
        # the GUI names every batch (see BatchPresenter)
        for index in range(2):
            self.data.set_label(index, f'Subrun {index}')
        self.presenter.set_data(self.data)
        self.presenter.set_time_range(0, 1000)

    def assert_batch_0_unchanged(self):
        self.assertEqual(self.data._dict(0)['time_filters'], {})

    def test_add(self):
        self.presenter.add(1)
        self.assertEqual(list(self.data._dict(1)['time_filters']),
                         ['filter 1'])
        self.assert_batch_0_unchanged()

    def test_add_name_in_use(self):
        self.data.add_time_filter(1, 'filter 1', 200, 400)
        self.presenter.add(1)
        self.assertEqual(sorted(self.data._dict(1)['time_filters']),
                         ['filter 1', 'filter 2'])

    def test_delete_row(self):
        self.data.add_time_filter(1, 'default_1', 200, 400)
        table = self.presenter.load(self.data._dict(1)['time_filters'])
        result = self.presenter.delete_row({'rowIndex': 0}, table, 1)
        self.assertEqual(result, [])
        self.assertEqual(self.data._dict(1)['time_filters'], {})

    def test_edit_row(self):
        self.data.add_time_filter(1, 'default_1', 200, 400)
        table = self.presenter.load(self.data._dict(1)['time_filters'])
        info = [{'rowIndex': 0,
                 'colId': 'End_time-table',
                 'data': {**table[0], 'End_time-table': 500}}]
        self.presenter.edit_row(info, table, 1)
        self.assertEqual(self.data._dict(1)['time_filters']['default_1'],
                         {'start': 200, 'end': 500})
        self.assert_batch_0_unchanged()

    def test_edit_row_rename(self):
        self.data.add_time_filter(1, 'default_1', 200, 400)
        table = self.presenter.load(self.data._dict(1)['time_filters'])
        info = [{'rowIndex': 0,
                 'colId': 'Name_time-table',
                 'data': {**table[0], 'Name_time-table': 'renamed'}}]
        self.presenter.edit_row(info, table, 1)
        self.assertEqual(list(self.data._dict(1)['time_filters']),
                         ['renamed'])
        self.assert_batch_0_unchanged()

    def test_set_state(self):
        self.presenter.set_state('Exclude', 1)
        self.assertEqual(self.data._dict(1)['time_filter_type'], 'Exclude')
        self.assertEqual(self.data._dict(0)['time_filter_type'], 'Include')

    def test_validate_row_error_has_batch(self):
        change, data = get_validation_data_start(1200)
        with self.assertRaises(GUIError) as context:
            self.presenter.validate(change, data, 1)
        self.assertTrue(str(context.exception).startswith('Subrun 1: '))
        self.assertIn(TIME_TABLE, context.exception.revert)


if __name__ == '__main__':
    unittest.main()
