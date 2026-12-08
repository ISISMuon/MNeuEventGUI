from dash import no_update
from MNeuEventLib import _get_filter_times

from MNeuEventGUI.batch.presenter import INITIAL_BATCHES, BatchPresenter
from MNeuEventGUI.control_pane.view import ControlPaneView
from MNeuEventGUI.filters.presenter import FilterPresenter
from MNeuEventGUI.load_bar.presenter import file_loaded
from MNeuEventGUI.log.presenter import LOG_TABLE
from MNeuEventGUI.plot_area.presenter import PlotAreaPresenter
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.time.presenter import NS_TO_S, TIME_TABLE, TimePresenter


class ControlPanePresenter(PresenterTemplate):
    """
    The control pane contains the
    filters and the plot area.
    This is the presenter for the
    widget. This follows the MVP
    pattern.

    There is one set of filter widgets, which shows the
    active batch (see batch/presenter.py).
    """
    def __init__(self, num_batches=INITIAL_BATCHES):
        """
        This creates the presenter object for the
        widget.
        :param num_batches: the number of batches to start with
        """
        self._data = None
        self._filters = FilterPresenter(num_batches)
        self._batch = BatchPresenter(self._filters, num_batches,
                                     self.replace_data)
        self._plot = PlotAreaPresenter('main', fill=True)
        self._view = ControlPaneView(self)

    @property
    def num_batches(self):
        """
        :returns: the number of batches
        """
        return self._batch.num_batches

    def clear(self):
        """
        Clears the stored data when a bad file is
        loaded.
        """
        self._data = None
        self._filters.clear()
        self._batch.clear()

    @staticmethod
    def enable_controls(name):
        """
        :param name: the name on the load bar
        :returns: the style of the batch and filter controls,
        which cannot be used until a file is loaded, and the
        style of the message asking for data
        """
        loaded = file_loaded(name)
        return (ControlPaneView.controls_style(loaded),
                ControlPaneView.message_style(loaded))

    def empty(self):
        """
        A method to return an empty plot, for loading
        bad file after a good one.
        :returns: an empty plot
        """
        return self._plot.plot([''], [[1]], [[1]])

    def plot_default(self):
        """
        This method generates the default plot (for
        after initial load). It will automatically
        get the default sample log.
        :returns: the figure object
        """
        if self._data is None:
            return self.empty()

        name = self._filters._log.default_log()
        log = self._data.dataset.get_sample_log(name)
        return self._plot.new_plot([name], [log])

    def plot_log_names(self, log_data):
        """
        Gets the names of the sample logs to plot.
        This is every sample log that is filtered on
        by at least one batch, in order of first
        appearance. If there are none, it is the
        default sample log.
        :param log_data: the sample log table data
        for each batch
        :returns: the names of the sample logs
        """
        names = []
        for table in log_data:
            for row in table:
                name = row['sample_' + LOG_TABLE]
                if name not in names:
                    names.append(name)
        if len(names) == 0:
            names = [self._filters._log.default_log()]
        return names

    def make_plot(self, time_data, log_data, state_changed, edited,
                  active):
        """
        This method creates a plot.
        If no sample logs are selected, it will just plot a
        default. The plot will include shaded regions
        for the data that is kept by each batch, which
        are read from the data (the tables only show the
        active batch).
        :param time_data: the data from the time filter table
        (only used to redraw the plot when it changes)
        :param log_data: the data from the sample log filter table
        (only used to redraw the plot when it changes)
        :param state_changed: the signal for the state of the time
        filters (inc/exc) having changed
        :param active: the index of the active batch
        :returns: an updated figure
        """
        if self._data is None:
            return self.empty()

        log_data = [self._filters._log.load(
                        self._data._dict(batch)['sample_log_filters'])
                    for batch in range(self.num_batches)]
        names = self.plot_log_names(log_data)
        logs = [self._data.dataset.get_sample_log(n) for n in names]
        self._plot.new_plot(names, logs)

        # draw the active batch last, so it is on top
        order = [batch for batch in range(self.num_batches)
                 if batch != active] + [active]

        for batch in order:
            start, stop = _get_filter_times(batch, self._data)

            filters = self._data._dict(batch)
            if start or not (filters["time_filters"]
                             or filters["sample_log_filters"]):
                start = [x * NS_TO_S for x in start]
                stop = [x * NS_TO_S for x in stop]
                self.add_filter_shading(batch, start, stop,
                                        log_data[batch], names,
                                        batch == active)

        # the lines are added last, so they are on top of any shading
        self.add_time_filter_lines(time_data)

        return self._plot.fig

    def add_time_filter_lines(self, time_data):
        """
        This adds a pair of vertical lines for each
        time filter, one at its start and one at its
        end.
        :param time_data: the data from the time filter table
        """
        for filter_details in time_data:
            start, end = self._filters._time.get_range(filter_details)
            self._plot.add_vline(start)
            self._plot.add_vline(end)

    def add_filter_shading(self, batch, start, stop,
                           log_data, names, outline):
        """
        This plots shaded regions corresponding
        to the data kept by a batch, as defined by
        its tables.
        :param batch: the index of the batch
        :param start: the start times for the filters
        (both time and log)
        :param stop: the end times for the filters
        (both time and log)
        :param log_data: the log values from
        the batch's sample log table.
        :param names: the names of the plotted sample logs
        :param outline: if to outline the shaded regions
        """
        colour = self._batch.colour(batch)
        # with no filters, all of the data is kept
        intervals = (list(zip(start, stop))
                     or [(self._plot._min, self._plot._max)])

        if len(log_data) == 0:
            # If only have time filters
            for x0, x1 in intervals:
                self._plot.add_shaded_region(x0, x1, colour, outline)
            return

        # loop over plots (sample logs)
        for k, name in enumerate(names):
            #  first axis has no number, second is number 2
            ax = str(k + 1) if k > 0 else ''
            rows = [row for row in log_data
                    if row['sample_' + LOG_TABLE] == name]

            if len(rows) == 0:
                # the batch does not filter on this sample log
                for x0, x1 in intervals:
                    self._plot.add_rect(x0, 0, x1, 1, ax,
                                        colour, outline, domain=True)

            for row in rows:
                y_min, y_max = self._filters.get_log_y_range(row)
                self._plot.add_hline(y_min, row=k + 1, colour=colour)
                self._plot.add_hline(y_max, row=k + 1, colour=colour)
                for x0, x1 in intervals:
                    self._plot.add_rect(x0, y_min, x1, y_max, ax,
                                        colour, outline)

    @property
    def data(self):
        """
        :returns: the BatchData object (None if no file is loaded)
        """
        return self._data

    def set_data(self, data):
        """
        Sets the data for a newly loaded file.
        Will also reset the range for the plot
        and the sweep wizard.
        :param data: the BatchData object
        """
        self._set_data(data)
        self._batch.wizard.reset()

    def replace_data(self, data):
        """
        Replaces the data with a new BatchData object for the
        same file (e.g. one made by the sweep wizard), which
        may have a different number of batches.
        :param data: the BatchData object
        """
        self._set_data(data)
        self._filters.reset_batches(len(data))

    def _set_data(self, data):
        """
        Gives the data to the widgets.
        :param data: the BatchData object
        """
        self._plot.reset_plot_range()
        self._data = data
        self._filters.set_data(data)
        self._batch.set_data(data)

    @property
    def headers(self):
        """
        :returns: the column headers
        """
        return self._filters.headers

    @property
    def no_events_str(self):
        """
        :returns: the string for when the number of
        events has not been calculated
        """
        return self._filters.no_events_str

    def keeps_data(self, batch, x):
        """
        :param batch: the index of the batch
        :param x: the time of a point, in seconds
        :returns: if the batch keeps the data at that time. This
        is the data that is shaded in the plot, so it accounts
        for the sample log filters as well as the time ones
        """
        filters = self._data._dict(batch)
        # with no filters, all of the data is kept
        if not (filters['time_filters'] or filters['sample_log_filters']):
            return True
        start, stop = _get_filter_times(batch, self._data)
        return any(x0 * NS_TO_S <= x <= x1 * NS_TO_S
                   for x0, x1 in zip(start, stop))

    @staticmethod
    def _hover_txt(x, keep, filters, state):
        """
        Gets the text for if a batch keeps the data at a
        point, and which of its time filters cover it.
        :param x: the x value of the point
        :param keep: if the batch keeps the data at the point
        :param filters: the batch's time filters
        :param state: if the filters are an exclude or include
        :returns: the text
        """
        names = []
        for filter_details in filters:
            start, end = TimePresenter.get_range(filter_details)
            if start <= x and end >= x:
                names.append(filter_details['Name_' + TIME_TABLE])

        txt = f'Keep data: {keep}'
        if names:
            include = state == 'Include'
            txt += f". {'Added' if include else 'Removed'} by: "
            txt += ', '.join(names)
        return txt

    def display_hover(self, hover_info):
        """
        A method for getting the hover text
        for the plot. This will say if data is
        being used in the analysis or not and
        which filters add/remove it, for each batch.
        :param hover_info: the hover data
        :returns: if to show tooltip text, the bounding box for the tooltip
        and the text for the tooltip
        """
        if hover_info is None or self._data is None:
            return False, no_update, no_update
        pt = hover_info['points'][0]
        bbox = pt['bbox']

        lines = []
        for batch, label in enumerate(self._batch.labels()):
            filters = self._data._dict(batch)
            rows = self._filters._time.load(filters['time_filters'])
            lines.append(f'{label}: '
                         + self._hover_txt(pt['x'],
                                           self.keeps_data(batch, pt['x']),
                                           rows,
                                           filters['time_filter_type']))

        children = self._view.hover_text(pt, lines)
        return True, bbox, children

    def refresh(self, active):
        """
        A method to get the active batch's filters
        and settings from the data.
        :param active: the index of the active batch
        :returns: the values for the filters and settings
        (see FilterPresenter.values)
        """
        return self._filters.values(active)
