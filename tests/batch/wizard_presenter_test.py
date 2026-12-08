import unittest
from unittest import mock

import numpy as np
from dash import no_update
from dash.exceptions import PreventUpdate
from MNeuEventLib import BatchData

from MNeuEventGUI.batch.wizard.model import (
    FIELDS,
    CombineTypes,
    Sweep,
    SweepTypes,
)
from MNeuEventGUI.batch.wizard.presenter import (
    TIME_AXIS,
    SweepWizardPresenter,
    viridis_colours,
)
from MNeuEventGUI.test_helpers.unit_test import TestHelper
from MNeuEventGUI.utils.errors import GUIError
from tests.data_paths import FILE

# the range of the data in the test file
TIME_MIN, TIME_MAX = 0.99375522, 3.1737624 + 50e-6
TEMP_MIN, TEMP_MAX = 35., 39.


class SweepWizardPresenterTest(TestHelper):

    @mock.patch("MNeuEventGUI.batch.wizard.presenter.SweepWizardView")
    def setUp(self, view):
        self.has_filters = False
        self.data = BatchData(FILE, 64, 1)
        self.presenter = SweepWizardPresenter(lambda: self.has_filters,
                                              lambda: self.data)

    def add_sweep(self, axis=TIME_AXIS, sweep_type=SweepTypes.LINSPACE):
        if axis == TIME_AXIS:
            self.presenter.add_time_axis()
        else:
            self.presenter.add_log_axis(axis)
        return self.presenter.add_sweep(axis, sweep_type)

    def sweep(self, axis, sweep_id):
        return self.presenter.sweeps(axis)[sweep_id]

    def edit(self, axis, sweep_id, *values):
        """
        Edit one sweep as the view would.
        :returns: the names of the invalid fields
        """
        result = self.presenter.edit_sweeps(
            *([value] for value in values), [{'sweep': sweep_id}], axis)
        return {field for field, invalid in zip(FIELDS, result)
                if invalid[0]}

    # ------------------------------------------------------------ axes

    def test_add_axes(self):
        self.presenter.add_log_axis('Temp')
        self.presenter.add_time_axis()
        self.presenter.add_log_axis('B')
        # time is always first
        self.assertEqual(self.presenter.axes(), [TIME_AXIS, 'Temp', 'B'])
        self.assertTrue(self.presenter.has_time())
        self.assertEqual(self.presenter.log_axes(), ['Temp', 'B'])

    def test_add_axis_again_keeps_sweeps(self):
        sweep_id = self.add_sweep('Temp')
        self.presenter.add_log_axis('Temp')
        self.presenter.add_time_axis()
        self.add_sweep()
        self.presenter.add_time_axis()
        self.assertIn(sweep_id, self.presenter.sweeps('Temp'))
        self.assertEqual(len(self.presenter.sweeps(TIME_AXIS)), 1)

    def test_delete_axes(self):
        self.presenter.add_time_axis()
        self.presenter.add_log_axis('Temp')
        self.presenter.add_log_axis('B')
        self.presenter.delete_axis(TIME_AXIS)
        self.presenter.delete_axis('Temp')
        self.assertEqual(self.presenter.axes(), ['B'])
        self.assertFalse(self.presenter.has_time())
        # deleting an axis that is not there does nothing
        self.presenter.delete_axis('Temp')

    def test_selector_excludes_log_axes(self):
        self.presenter.add_log_axis('Temp')
        self.assertArrays(self.presenter.selector.options(), ['B', 'I'])

    def test_add_sweep_bad_log(self):
        with self.assertRaises(GUIError):
            self.presenter.add_sweep('not a log', SweepTypes.LINSPACE)

    # ---------------------------------------------------------- sweeps

    def test_add_time_sweep(self):
        sweep = self.sweep(TIME_AXIS, self.add_sweep())
        self.assertEqual(sweep.sweep_type, SweepTypes.LINSPACE)
        self.assertEqual(sweep.name, 'Sweep 1')
        self.assertAlmostEqual(sweep.start, TIME_MIN, 5)
        self.assertAlmostEqual(sweep.end, TIME_MAX, 5)
        self.assertEqual(sweep.spacing, 5)
        self.assertEqual(sweep.errors(), {})

    def test_add_range_sweep(self):
        sweep = self.sweep('I', self.add_sweep('I', SweepTypes.RANGE))
        # the step makes 5 subruns, even for a small range
        self.assertAlmostEqual(sweep.spacing, (1. - 0.4493289) / 5, 5)
        self.assertEqual(len(sweep.subruns()), 5)

    def test_add_geomspace_sweep_starts_above_zero(self):
        self.presenter.add_log_axis('Temp')
        values = np.array([-1., 0., 2., 5.])
        with mock.patch.object(self.presenter, '_axis_values',
                               return_value=values):
            sweep_id = self.presenter.add_sweep('Temp', SweepTypes.GEOMSPACE)
        sweep = self.sweep('Temp', sweep_id)
        self.assertEqual((sweep.start, sweep.end), (2., 5.))
        self.assertEqual(sweep.errors(), {})

    def test_sweep_names_unique(self):
        first = self.add_sweep()
        self.edit(TIME_AXIS, first, 'Sweep 2', 0.99, 3., 5)
        second = self.add_sweep('Temp')
        third = self.add_sweep('B')
        # names are unique across the axes, skipping those in use
        self.assertEqual(self.sweep('Temp', second).name, 'Sweep 1')
        self.assertEqual(self.sweep('B', third).name, 'Sweep 3')

    def test_update_sweep(self):
        sweep_id = self.add_sweep('Temp')
        errors = self.edit('Temp', sweep_id, 'temps', 36., 38., 4)
        self.assertEqual(errors, set())
        self.assertEqual(self.sweep('Temp', sweep_id),
                         Sweep(SweepTypes.LINSPACE, 'temps', 36., 38., 4))

    def test_update_sweep_invalid_unchanged(self):
        sweep_id = self.add_sweep('Temp')
        before = self.sweep('Temp', sweep_id)
        errors = self.edit('Temp', sweep_id, 'temps', 38., 36., 4)
        self.assertEqual(errors, {'end'})
        self.assertEqual(self.sweep('Temp', sweep_id), before)

    def test_update_sweep_duplicate_name(self):
        self.add_sweep()
        sweep_id = self.add_sweep('Temp')
        errors = self.edit('Temp', sweep_id, 'Sweep 1', 36., 38., 4)
        self.assertEqual(errors, {'name'})
        self.assertEqual(self.sweep('Temp', sweep_id).name, 'Sweep 2')

    def test_update_sweep_keeps_own_name(self):
        sweep_id = self.add_sweep('Temp')
        errors = self.edit('Temp', sweep_id, 'Sweep 1', 36., 38., 4)
        self.assertEqual(errors, set())

    def test_axis_subruns(self):
        self.presenter.add_log_axis('Temp')
        self.assertEqual(self.presenter.axis_subruns('Temp'), 0)
        self.add_sweep('Temp')
        self.add_sweep('Temp', SweepTypes.RANGE)
        self.assertEqual(self.presenter.axis_subruns('Temp'), 10)

    def test_combine_hidden(self):
        self.presenter.add_time_axis()
        self.add_sweep('Temp')
        # the time axis has no sweeps
        self.assertTrue(self.presenter.render_axes()[2])
        self.add_sweep()
        self.assertFalse(self.presenter.render_axes()[2])

    def test_total_subruns(self):
        self.assertEqual(self.presenter.total_subruns(CombineTypes.MATCH), 0)
        self.add_sweep()
        temp = self.add_sweep('Temp')
        self.assertEqual(self.presenter.total_subruns(CombineTypes.MATCH), 5)
        self.edit('Temp', temp, 'Sweep 2', 36., 38., 3)
        self.assertEqual(
            self.presenter.total_subruns(CombineTypes.COMBINATIONS), 15)

    def test_total_subruns_mismatch(self):
        self.add_sweep()
        temp = self.add_sweep('Temp')
        self.edit('Temp', temp, 'Sweep 2', 36., 38., 3)
        with self.assertRaisesRegex(GUIError, 'Time: 5, Temp: 3'):
            self.presenter.total_subruns(CombineTypes.MATCH)

    def test_get_sweep_batch_data_no_sweeps(self):
        self.presenter.add_time_axis()
        with self.assertRaises(GUIError):
            self.presenter.get_sweep_batch_data(CombineTypes.MATCH)

    def test_label_batches(self):
        self.add_sweep()
        temp = self.add_sweep('Temp')
        self.edit('Temp', temp, 'temps', 35., 39., 5)
        data = self.presenter.get_sweep_batch_data(CombineTypes.MATCH)
        self.presenter.label_batches(data)
        self.assertEqual(data.labels[0],
                         'Sweep 1 [0.994–1.43] × Temp: temps [35–35.8]')
        self.assertEqual(len(set(data.labels)), 5)

    def test_label_batches_repeated(self):
        data = BatchData(FILE, 64, 2)
        data.add_time_filter('all', 'same', 1., 2.)
        self.presenter.label_batches(data)
        self.assertEqual(data.labels, ['same [1–2]', 'same [1–2] (Subrun 1)'])

    def test_label_batches_no_description(self):
        # a batch with no filters is left for the
        # BatchPresenter to give a default name
        data = BatchData(FILE, 64, 2)
        data.add_time_filter(1, 'only', 1., 2.)
        self.presenter.label_batches(data)
        self.assertEqual(data.labels, [None, 'only [1–2]'])

    # -------------------------------------------------------- the view

    def test_render_axes(self):
        self.add_sweep()
        self.presenter.add_log_axis('Temp')
        rows, add_time_disabled, combine_hidden, total = (
            self.presenter.render_axes())
        self.presenter._view.axis_row.assert_has_calls(
            [mock.call(TIME_AXIS, 'Time', 5), mock.call('Temp', 'Temp', 0)])
        self.assertEqual(len(rows), 2)
        self.assertTrue(add_time_disabled)
        self.assertTrue(combine_hidden)
        self.assertEqual(total, 'Number of subruns: Not calculated')

    def test_buttons_disabled(self):
        self.assertEqual(self.presenter.buttons_disabled(1, False),
                         (True, True))
        self.add_sweep()
        self.assertEqual(self.presenter.buttons_disabled(1, False),
                         (False, False))
        self.assertEqual(self.presenter.buttons_disabled(1, True),
                         (True, True))

    def test_render_sweeps(self):
        self.add_sweep('Temp')
        self.add_sweep('Temp', SweepTypes.RANGE)
        title, rows, fig, invalid = self.presenter.render_sweeps('Temp')
        self.assertEqual(title, 'Edit sweeps: Temp')
        self.assertEqual(len(rows), 2)
        self.assertFalse(invalid)
        # the log, then a band for each subrun
        self.assertEqual(len(fig.data), 1 + 10)

    def test_render_sweeps_no_axis(self):
        for axis in (None, 'B'):
            with self.subTest(axis=axis), self.assertRaises(PreventUpdate):
                self.presenter.render_sweeps(axis)

    def test_edit_sweeps(self):
        first = self.add_sweep('Temp')
        second = self.add_sweep('Temp')
        ids = [{'sweep': first}, {'sweep': second}]
        result = self.presenter.edit_sweeps(['a', 'a'], [35., 39.],
                                            [36., 36.], [2, 2], ids, 'Temp')
        (name_invalid, start_invalid, end_invalid, spacing_invalid,
         name_msg, _, end_msg, _, fig, invalid) = result
        self.assertEqual(name_invalid, [False, True])
        self.assertEqual(end_invalid, [False, True])
        self.assertEqual(start_invalid, [False, False])
        self.assertEqual(spacing_invalid, [False, False])
        self.assertEqual(name_msg[0], '')
        self.assertIn('already has this name', name_msg[1])
        self.assertIn('greater than the start', end_msg[1])
        self.assertTrue(invalid)
        # only the valid sweep is changed
        self.assertEqual(self.sweep('Temp', first).name, 'a')
        self.assertEqual(self.sweep('Temp', second).name, 'Sweep 2')
        self.assertEqual(len(fig.data), 1 + 2 + 5)

    def test_time_figure(self):
        self.add_sweep()
        fig = self.presenter.sweep_figure(TIME_AXIS)
        # a band for each subrun, and no log
        self.assertEqual(len(fig.data), 5)
        texts = [annotation.text for annotation in fig.layout.annotations]
        self.assertTrue(texts[0].startswith('min time'))
        self.assertTrue(texts[1].startswith('max time'))

    def test_viridis_colours(self):
        self.assertEqual(viridis_colours(0), [])
        # one colour is from the middle of the scale
        self.assertEqual(viridis_colours(1), ['#22908c'])
        colours = viridis_colours(3)
        self.assertEqual(colours[1], '#22908c')
        # hex, in lower case, for the batch colour picker
        for colour in colours:
            self.assertRegex(colour, '^#[0-9a-f]{6}$')

    def test_figure_colours(self):
        self.add_sweep('Temp')
        self.add_sweep('Temp')
        fig = self.presenter.sweep_figure('Temp')
        bands = fig.data[1:]
        # each sweep has a colour, with alternating shades
        self.assertEqual(len({band.fillcolor for band in bands}), 2)
        self.assertEqual([band.opacity for band in bands[:3]],
                         [0.6, 0.3, 0.6])

    def test_calculate(self):
        self.add_sweep()
        self.assertEqual(self.presenter.calculate(1, 'match'),
                         'Number of subruns: 5')

    def test_request_set_no_filters(self):
        self.add_sweep()
        show, apply = self.presenter.request_set(1, 'match')
        self.assertFalse(show)
        self.assertNotEqual(apply, no_update)

    def test_request_set_with_filters(self):
        self.has_filters = True
        self.add_sweep()
        self.assertEqual(self.presenter.request_set(1, 'match'),
                         (True, no_update))

    def test_request_set_invalid(self):
        self.presenter.add_time_axis()
        with self.assertRaises(GUIError):
            self.presenter.request_set(1, 'match')


if __name__ == '__main__':
    unittest.main()
