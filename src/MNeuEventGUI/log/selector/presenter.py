"""
A pop up for choosing a sample log, showing a plot
and statistics of the log being looked at. It is
shared by everything that needs the user to pick a
sample log (e.g. the sample log filter table).

The widget that uses the selector opens it by calling
`open` and setting the modal's `is_open` to True from
its own callback. When the user confirms a sample log,
its name is written to the `selected` store, which the
widget listens to.
"""
import numpy as np
from dash.exceptions import PreventUpdate

from MNeuEventGUI.log.selector.view import SampleLogSelectorView
from MNeuEventGUI.plot_area.presenter import PlotAreaPresenter
from MNeuEventGUI.presenter_template import PresenterTemplate

# the sample logs to choose first, in order of preference
DEFAULT_LOGS = ['Temp_Sample', 'Temp']


class SampleLogSelectorPresenter(PresenterTemplate):
    """
    A class for the presenter of the sample log
    selector pop up. This follows the MVP pattern.
    """

    def __init__(self, ID, get_data, excluded=None):
        """
        Creates the presenter for the selector.
        :param ID: the prefix for the IDs of the selector's
        components, so that there can be more than one
        :param get_data: a function returning the BatchData
        object of the widget using the selector (or None)
        :param excluded: a function returning the names of
        the sample logs that cannot be chosen (by default,
        every sample log can be chosen)
        """
        self.ID = ID
        self._get_data = get_data
        self._excluded = excluded or list
        self._defaults = DEFAULT_LOGS
        # the sample log to show when the pop up opens
        # (None means the default one)
        self._initial = None
        self._plot = PlotAreaPresenter(ID + '-plot')
        self._view = SampleLogSelectorView(self)

    @property
    def data(self):
        """
        :returns: the BatchData object (None if there is no data)
        """
        return self._get_data()

    def options(self):
        """
        :returns: the names of the sample logs that
        can be chosen
        """
        if self.data is None:
            return []
        excluded = self._excluded()
        return [name for name in self.data.dataset.sample_log_names
                if name not in excluded]

    def default_log(self, options=None):
        """
        Gets the sample log to show first, which is the
        first of the defaults that can be chosen, or else
        the first sample log that can be chosen.
        :param options: the sample logs that can be chosen,
        if they are already known
        :returns: the name of the sample log, or an empty
        string if there are none
        """
        if options is None:
            options = self.options()
        for default in self._defaults:
            if default in options:
                return default
        return options[0] if options else ''

    def open(self, initial=None):
        """
        Prepares the selector to be opened. The widget using
        the selector must also open the modal.
        :param initial: the sample log to show when the pop
        up opens, or None for the default one
        :returns: that the modal should be open
        """
        self._initial = initial
        return True

    def fill(self, is_open):
        """
        Sets up the dropdown when the pop up opens.
        :param is_open: if the pop up is open
        :returns: the names of the sample logs that can
        be chosen and the one to show
        """
        if not is_open:
            raise PreventUpdate
        options = self.options()
        if self._initial is not None:
            return options, self._initial
        return options, self.default_log(options)

    def show_log_data(self, name):
        """
        Populates the pop up with a plot and the
        statistics of a sample log.
        :param name: the name of the sample log
        :returns: the plot of the sample log, and its max,
        mean, min and sigma (std)
        """
        if not name or self.data is None:
            raise PreventUpdate
        log = self.data.dataset.get_sample_log(name)
        value = log['value']

        return (self._plot.new_plot([name], [log]),
                f'Max: {np.max(value):.3f}',
                f'Mean: {np.mean(value):.3f}',
                f'Min: {np.min(value):.3f}',
                f'Sigma (std): {np.std(value):.3f}')

    def _close(self):
        """
        Forgets the plot, which is rebuilt when the
        pop up is next opened.
        """
        self._plot.fig = None
        self._initial = None

    def confirm(self, n_clicks, name):
        """
        Closes the pop up, choosing the sample log.
        :param n_clicks: the number of clicks of the ok button
        :param name: the name of the sample log being viewed
        :returns: that the modal is closed and the
        chosen sample log
        """
        self._close()
        return False, name

    def cancel(self, n_clicks):
        """
        Closes the pop up without choosing a sample log.
        :param n_clicks: the number of clicks of the cancel button
        :returns: that the modal is closed
        """
        self._close()
        return False
