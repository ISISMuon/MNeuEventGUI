"""
The presenter for the sweep wizard.

The wizard has an axis for time (if the user adds it)
and one for each sample log the user adds. Axes are
identified by a key: TIME_AXIS for time, and the sample
log's name otherwise. Each axis has sweeps, which are
identified by an ID that does not change.
"""
from itertools import count

import numpy as np
import plotly.graph_objects as go
from dash import no_update
from dash.exceptions import PreventUpdate
from plotly.colors import sample_colorscale, unlabel_rgb

from MNeuEventGUI.batch.wizard.model import (
    FIELDS,
    CombineTypes,
    Sweep,
    SweepTypes,
    SweepWizardModel,
    describe_filters,
)
from MNeuEventGUI.batch.wizard.view import (
    NOT_CALCULATED,
    TOTAL_TEXT,
    SweepWizardView,
)
from MNeuEventGUI.load_bar.presenter import file_loaded
from MNeuEventGUI.log.selector.presenter import SampleLogSelectorPresenter
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.utils.errors import GUIError

WIZARD_ID = 'wizard-'
# key used for time so that we don't have to duplicate code
TIME_AXIS = ':time:'
NS_TO_S = 1e-9
# how often ticks should be on the sample log axes (about 2 frame lengths)
AXIS_TICK = 50.e-6
# the default spacing value (num of subruns for spaces, 1/step size for range)
DEFAULT_SPACING = 5
# the relative amount a range sweep's default step is shrunk by
RANGE_EPSILON = 1e-9


def viridis_colours(number):
    """
    Gets colours from evenly spaced points along the Viridis
    colour scale, for the sweeps and the batches made from them.
    :param number: the number of colours
    :returns: the colours, as lower case hex (which the
    batch colour picker needs)
    """
    if number == 0:
        return []
    # the ends of viridis are too dark and too light to see well
    points = [0.5] if number == 1 else list(np.linspace(0.1, 0.9, number))
    return ['#{:02x}{:02x}{:02x}'.format(*map(round, unlabel_rgb(colour)))
            for colour in sample_colorscale('Viridis', points)]


class SweepWizardPresenter(PresenterTemplate):
    """
    Holds and modifies the data for the sweep wizard.
    """
    ID = WIZARD_ID

    def __init__(self, has_filters=None, get_data=None):
        """
        Creates the presenter.
        :param has_filters: a function returning if any batch
        has filters, which setting the sweeps would replace
        :param get_data: a function returning the BatchData
        object (or None if there is no data)
        """
        self._get_data = get_data or (lambda: None)
        self.model = SweepWizardModel()
        self._ids = count()
        self._has_filters = has_filters or (lambda: False)
        # a counter, for telling the view something has changed
        self._changes = count(1)
        # the sample log axes are chosen with the selector,
        # which does not offer the ones already added
        self.selector = SampleLogSelectorPresenter(
            WIZARD_ID + 'selector', lambda: self.data, self.log_axes)
        self._view = SweepWizardView(self)

    @property
    def data(self):
        """
        :returns: the BatchData object (None if there is no data)
        """
        return self._get_data()

    def reset(self):
        """
        Removes all of the axes and sweeps
        (e.g. when a new file is loaded).
        """
        self.model = SweepWizardModel()

    def has_time(self):
        """
        :returns: if there is a time axis
        """
        return self.model.time_data is not None

    def log_axes(self):
        """
        :returns: the names of the sample log axes
        """
        return list(self.model.log_data)

    def axes(self):
        """
        :returns: the keys of the axes, time first
        """
        return ([TIME_AXIS] if self.has_time() else []) + self.log_axes()

    @staticmethod
    def axis_label(axis):
        """
        :param axis: the key of an axis
        :returns: the name of the axis shown to the user
        """
        return 'Time' if axis == TIME_AXIS else axis

    def add_time_axis(self):
        """
        Adds the time axis, if there is not one already.
        """
        if not self.has_time():
            self.model.time_data = {}

    def add_log_axis(self, sample_log: str):
        """
        Adds an axis for a sample log, if there is not one already.
        :param sample_log: The sample log to filter over.
        """
        self.model.log_data.setdefault(sample_log, {})

    def delete_axis(self, axis):
        """
        Removes an axis and its sweeps.
        :param axis: the key of the axis
        """
        if axis == TIME_AXIS:
            self.model.time_data = None
        else:
            self.model.log_data.pop(axis, None)

    def _sample_log(self, sample_log):
        """
        :param sample_log: the name of a sample log
        :returns: the sample log
        :raises GUIError: if the sample log cannot be read
        """
        try:
            return self.data.dataset.get_sample_log(sample_log)
        except RuntimeError as err:
            # the user picks the sample log from the selector,
            # so this should never happen unless there is a developer error
            raise GUIError(f"Failed to load sample log {sample_log}."
                           ) from err

    def _axis_values(self, axis):
        """
        :param axis: the key of an axis
        :returns: the values of the axis in the data
        (for time, the start and end of the data)
        """
        if axis == TIME_AXIS:
            times = self.data.dataset.get_frame_times() * NS_TO_S
            return np.array([times[0], times[-1] + AXIS_TICK])
        return np.asarray(self._sample_log(axis)['value'], dtype=float)

    def sweeps(self, axis) -> dict[int, Sweep]:
        """
        :param axis: the key of an axis
        :returns: the axis's sweeps, keyed by ID
        """
        if axis == TIME_AXIS:
            return self.model.time_data
        return self.model.log_data[axis]

    def _all_sweeps(self):
        """
        :returns: every sweep, on every axis
        """
        return [sweep for axis in self.axes()
                for sweep in self.sweeps(axis).values()]

    def add_sweep(self, axis, sweep_type: SweepTypes) -> int:
        """
        Adds a sweep to an axis. The sweep covers all of the
        data, so the user can see how the sweep type works.
        :param axis: the key of the axis
        :param sweep_type: The type of sweep (linspace, geomspace or range).
        :returns: the ID of the new sweep
        """
        values = self._axis_values(axis)
        start, end = values.min(), values.max()
        if sweep_type is SweepTypes.GEOMSPACE and start <= 0:
            # a logarithmic sweep must start above 0
            positive = values[values > 0]
            if len(positive) and positive.min() < end:
                start = positive.min()

        if sweep_type is SweepTypes.RANGE:
            # shrink the step slightly, as the last subrun is dropped
            # if floating point error leaves it short of the end
            spacing = (end - start) / DEFAULT_SPACING * (1 - RANGE_EPSILON)
        else:
            spacing = DEFAULT_SPACING

        # the new sweep's name is the first one not in use
        names = {sweep.name for sweep in self._all_sweeps()}
        number = 1
        while f'Sweep {number}' in names:
            number += 1

        sweep_id = next(self._ids)
        self.sweeps(axis)[sweep_id] = Sweep(sweep_type=sweep_type,
                                            name=f'Sweep {number}',
                                            start=float(start),
                                            end=float(end),
                                            spacing=spacing)
        return sweep_id

    def delete_sweep(self, axis, sweep_id):
        """
        Removes a sweep from an axis.
        :param axis: the key of the axis
        :param sweep_id: the ID of the sweep
        """
        self.sweeps(axis).pop(sweep_id, None)

    def axis_subruns(self, axis):
        """
        :param axis: the key of an axis
        :returns: the number of subruns along the axis
        """
        return sum(len(sweep.subruns())
                   for sweep in self.sweeps(axis).values())

    def swept_axes(self):
        """
        :returns: the keys of the axes that have sweeps
        """
        return [axis for axis in self.axes() if self.sweeps(axis)]

    def total_subruns(self, combine_type: CombineTypes):
        """
        :param combine_type: how the axes are combined
        :returns: the number of subruns (batches) the sweeps make
        :raises GUIError: if the axes are paired in order,
        but have different numbers of subruns
        """
        counts = {axis: self.axis_subruns(axis)
                  for axis in self.swept_axes()}
        if not counts:
            return 0
        if combine_type is CombineTypes.MATCH or len(counts) == 1:
            if len(set(counts.values())) > 1:
                lengths = ', '.join(f'{self.axis_label(axis)}: {n}'
                                    for axis, n in counts.items())
                raise GUIError('To pair the sweeps in order, every axis '
                               'must have the same number of subruns '
                               f'({lengths}).')
            return next(iter(counts.values()))
        return int(np.prod(list(counts.values())))

    def check_sweeps(self, combine_type: CombineTypes):
        """
        Checks that the sweeps can be set.
        :param combine_type: how the axes are combined
        :raises GUIError: if there are no sweeps, or the
        axes cannot be combined
        """
        if not self.total_subruns(combine_type):
            raise GUIError('Add a sweep before setting the sweeps.')

    def get_sweep_batch_data(self, combine_type: CombineTypes):
        """
        Get the filter data from the sweep wizard sweeps.
        :param combine_type: how the axes are combined
        :returns: the BatchData object (with no dataset)
        :raises GUIError: if there are no sweeps, or the
        axes cannot be combined
        """
        self.check_sweeps(combine_type)
        return self.model.to_batch_data(combine_type)

    @staticmethod
    def label_batches(data):
        """
        Labels each batch with a description of its filters,
        which is the batch's initial name. Labels must be unique,
        so a repeated description has the index of the batch
        added. A batch with no description is left unlabelled,
        to be given a default name (see BatchPresenter).
        :param data: the BatchData made by the wizard
        """
        used = set()
        for index in range(len(data)):
            label = describe_filters(data._dict(index))
            if not label:
                continue
            if label in used:
                label = f'{label} (Subrun {index})'
            used.add(label)
            data.set_label(index, label)

    def changed(self):
        """
        :returns: a new value for a store, so that the
        callbacks listening to it are run
        """
        return next(self._changes)

    @staticmethod
    def open_disabled(name):
        """
        :param name: the name of the loaded file
        :returns: if the button to open the wizard is disabled
        (which it is until a file is loaded)
        """
        return not file_loaded(name)

    def render_axes(self, changed=None):
        """
        Draws the list of axes.
        :param changed: the change counter (unused)
        :returns: the rows of the list, if the button for adding
        time is disabled, if the dropdown for combining the axes
        is hidden, and the text for the total number of subruns
        (which is reset, as it may be out of date)
        """
        rows = [self._view.axis_row(axis, self.axis_label(axis),
                                    self.axis_subruns(axis))
                for axis in self.axes()]
        # the way the axes are combined only matters
        # if more than one has sweeps
        return (rows, self.has_time(), len(self.swept_axes()) < 2,
                NOT_CALCULATED)

    def buttons_disabled(self, changed=None, invalid=False):
        """
        :param changed: the change counter (unused)
        :param invalid: if a sweep being edited has an invalid value
        :returns: if the calculate and set buttons are disabled
        (they are if there are no sweeps, or any are invalid)
        """
        disabled = invalid or not self.swept_axes()
        return disabled, disabled

    def _colours(self, axis):
        """
        :param axis: the key of an axis
        :returns: the colour of each of the axis's sweeps
        """
        return viridis_colours(len(self.sweeps(axis)))

    def render_sweeps(self, axis, changed=None):
        """
        Draws the sweeps of the axis being edited.
        :param axis: the key of the axis being edited
        :param changed: the change counter (unused)
        :returns: the title of the offcanvas, the rows of the
        sweeps, the plot of the sweeps, and that no sweep
        is invalid (the sweeps are drawn from the model,
        which only has valid values)
        """
        if axis is None or axis not in self.axes():
            raise PreventUpdate
        rows = [self._view.sweep_row(sweep_id, sweep, colour)
                for (sweep_id, sweep), colour
                in zip(self.sweeps(axis).items(), self._colours(axis))]
        return (f'Edit sweeps: {self.axis_label(axis)}', rows,
                self.sweep_figure(axis), False)

    def edit_sweeps(self, names, starts, ends, spacings, ids, axis):
        """
        Updates the sweeps being edited from the view. A sweep
        is only changed if all of its values are valid. Its name
        must be unique across all of the axes, as they are
        combined into one filter set.
        :param names: the name of each sweep
        :param starts: the start of each sweep
        :param ends: the end of each sweep
        :param spacings: the spacing of each sweep
        :param ids: the pattern-matching IDs of the name inputs
        :param axis: the key of the axis being edited
        :returns: if each field of each sweep is invalid, the
        feedback for each field of each sweep, the plot of the
        sweeps, and if any sweep is invalid
        """
        if axis is None or axis not in self.axes():
            raise PreventUpdate
        sweeps = self.sweeps(axis)
        errors = []
        for component, name, start, end, spacing in zip(
                ids, names, starts, ends, spacings):
            current = sweeps[component['sweep']]
            new = Sweep(current.sweep_type, name, start, end, spacing)
            sweep_errors = new.errors()
            if 'name' not in sweep_errors and any(
                    sweep.name == name for sweep in self._all_sweeps()
                    if sweep is not current):
                sweep_errors['name'] = 'Another sweep already has this name.'
            if not sweep_errors:
                sweeps[component['sweep']] = new
            errors.append(sweep_errors)
        invalid = [[field in sweep_errors for sweep_errors in errors]
                   for field in FIELDS]
        feedback = [[sweep_errors.get(field, '') for sweep_errors in errors]
                    for field in FIELDS]
        return (*invalid, *feedback, self.sweep_figure(axis),
                any(errors))

    def calculate(self, n_clicks, combine):
        """
        :param n_clicks: the number of clicks of the calculate button
        :param combine: how the axes are combined
        :returns: the text for the total number of subruns
        :raises GUIError: if the axes cannot be combined
        """
        total = self.total_subruns(CombineTypes(combine))
        return TOTAL_TEXT.format(total)

    def request_set(self, n_clicks, combine):
        """
        Asks for the sweeps to be applied, checking with the user
        first if it would replace any filters.
        :param n_clicks: the number of clicks of the set button
        :param combine: how the axes are combined
        :returns: if to show the confirm dialog, and the new
        value of the store for applying the sweeps (which is
        only changed if the dialog is not shown)
        :raises GUIError: if the axes cannot be combined
        """
        # check before asking, so the user is not asked for nothing
        self.check_sweeps(CombineTypes(combine))
        if self._has_filters():
            return True, no_update
        return False, self.changed()

    def sweep_figure(self, axis):
        """
        Plots the subruns the sweeps on an axis make. Each sweep
        has a colour, and its subruns alternate between a light
        and dark shade of it.
        For a sample log, the log is plotted with a horizontal
        band for each subrun. For time, there is a vertical band
        for each subrun over the time range of the data.
        :param axis: the key of the axis
        :returns: the figure
        """
        is_time = axis == TIME_AXIS
        # the traces are made first (as dicts, which plotly only
        # checks once, when the figure is made), then the figure is
        # made from them all at once, which is much faster than
        # adding go.Scatter objects one at a time
        traces = []
        if is_time:
            times = self._axis_values(axis)
            x_range = (times.min(), times.max())
        else:
            log = self._sample_log(axis)
            x_range = (float(np.min(log['time'])), float(np.max(log['time'])))
            traces.append({'type': 'scatter', 'x': log['time'],
                           'y': log['value'], 'mode': 'lines',
                           'name': axis, 'line': {'color': 'black'},
                           'hoverinfo': 'skip'})

        for sweep, colour in zip(self.sweeps(axis).values(),
                                 self._colours(axis)):
            name = sweep.name
            for index, (start, end) in enumerate(sweep.subruns()):
                if is_time:
                    x = [start, end, end, start, start]
                    y = [0, 0, 1, 1, 0]
                else:
                    x = [x_range[0], x_range[1], x_range[1],
                         x_range[0], x_range[0]]
                    y = [start, start, end, end, start]
                traces.append({
                    'type': 'scatter', 'x': x, 'y': y, 'fill': 'toself',
                    'mode': 'lines', 'fillcolor': colour,
                    'line': {'width': 0},
                    'opacity': 0.6 if index % 2 == 0 else 0.3,
                    'hoveron': 'fills', 'hoverinfo': 'text',
                    'text': f'{name}, subrun {index + 1}: '
                            f'{start:.4g} to {end:.4g}',
                    'name': name, 'legendgroup': name,
                    'showlegend': index == 0})

        fig = go.Figure(data=traces)
        fig.update_layout(margin={'l': 40, 'r': 10, 't': 40, 'b': 40},
                          plot_bgcolor='white',
                          legend={'orientation': 'h', 'y': -0.15})
        fig.update_xaxes(title='time (s)' if is_time else 'time',
                         range=list(x_range), showline=True,
                         linecolor='lightgray')
        if is_time:
            low, high = x_range
            for x, end, anchor in ((low, 'min', 'left'),
                                   (high, 'max', 'right')):
                fig.add_annotation(x=x, y=1,
                                   text=f'{end} time<br>{x:.3g} s',
                                   showarrow=False, yanchor='bottom',
                                   xanchor=anchor)
            fig.update_yaxes(visible=False, range=[0, 1])
            # the frame the bands are drawn in
            fig.add_shape(type='rect', x0=low, x1=high, y0=0, y1=1,
                          line={'color': 'gray'}, layer='below')
        else:
            fig.update_yaxes(title=axis, showline=True,
                             linecolor='lightgray')
        return fig
