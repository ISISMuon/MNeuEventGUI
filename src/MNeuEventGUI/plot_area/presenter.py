import numpy as np
import plotly
from plotly.subplots import make_subplots

from MNeuEventGUI.plot_area.view import PlotAreaView
from MNeuEventGUI.presenter_template import PresenterTemplate

DEFAULT_COLOUR = 'PaleGreen'
# the height of a plot that does not fill its container
FIXED_HEIGHT = 900


class PlotAreaPresenter(PresenterTemplate):
    """
    A class for the plotting widget's presenter.
    This follows the MVP pattern.
    """

    def __init__(self, ID, fill=False):
        """
        Creates a Plot Area Presenter.
        This widget deals with plotly.
        We have multiple plots, so need a
        way to tell them apart.
        :param ID: the ID (unique name) for
        the plot presenter.
        :param fill: if the plot fills the height of
        its container, instead of having a fixed one
        """
        self.ID = ID
        self.fill = fill
        self._view = PlotAreaView(self)
        self.reset_plot_range()
        # the number of subplots in the figure
        self._rows = 0
        self.fig = None

    @property
    def fig(self):
        """
        Gets the figure, with any shapes that have been added
        since it was last asked for.
        Plotly checks every shape on a figure each time one is
        added, which is very slow for many shapes (e.g. the
        shading for many batches). So shapes are kept until the
        figure is needed, then all added to it at once.
        :returns: the figure
        """
        if self._shapes:
            self._fig.update_layout(
                shapes=[*self._fig.layout.shapes, *self._shapes])
            self._shapes = []
        return self._fig

    @fig.setter
    def fig(self, fig):
        """
        Sets the figure, forgetting any shapes not yet added.
        :param fig: the figure
        """
        self._fig = fig
        self._shapes = []

    def _subplots(self, row='all'):
        """
        :param row: the subplot row (from 1), or 'all'
        :returns: the suffix of the axes of each of the subplots
        (the first subplot's axes have no number)
        """
        rows = range(1, self._rows + 1) if row == 'all' else [row]
        return ['' if k == 1 else str(k) for k in rows]

    @staticmethod
    def _style(colour, outline):
        """
        Gets the style for a shaded region.
        :param colour: the fill colour
        :param outline: if to draw the outline
        :returns: the shape properties
        """
        line = {'color': 'black', 'width': 4} if outline else {'width': 0}
        return {'fillcolor': colour,
                'opacity': 0.3,
                'layer': 'above',
                'line': line}

    def reset_plot_range(self):
        """
        Resets the plot range.
        So when new data is plotted
        it will correctly get the
        min and max time values.
        """
        self._min = 1000
        self._max = -1000

    def add_hline(self, value, row='all', colour='gray'):
        """
        Adds a horizontal line at
        value.
        :param value: the y value to
        place the line at
        :param row: the subplot row to add the
        line to (default is all of them)
        :param colour: the colour of the line
        """
        line = {'width': 2, 'dash': 'dash', 'color': colour}
        self._shapes.extend({'type': 'line', 'xref': f'x{ax} domain',
                             'yref': f'y{ax}', 'x0': 0, 'x1': 1,
                             'y0': value, 'y1': value, 'line': line}
                            for ax in self._subplots(row))

    def add_vline(self, value):
        """
        Adds a vertical line at
        value.
        :param value: the y value to
        place the line at
        """
        line = {'width': 2, 'dash': 'dash', 'color': 'gray'}
        self._shapes.extend({'type': 'line', 'xref': f'x{ax}',
                             'yref': f'y{ax} domain', 'x0': value,
                             'x1': value, 'y0': 0, 'y1': 1, 'line': line}
                            for ax in self._subplots())

    def add_rect(self, x0, y0, x1, y1, axis,
                 colour=DEFAULT_COLOUR, outline=True, domain=False):
        """
        Adds a rectangle to a specific subplot.
        :param x0: the x value for the bottom left corner
        :param y0: the y value for the bottom left corner
        :param x1: the x value for the top right corner
        :param y1: the y value for the top right corner
        :param axis: the subplot to add the rectanlge to
        :param colour: the fill colour
        :param outline: if to draw the outline
        :param domain: if the y values are a fraction of the
        subplot's height, rather than data values
        """
        self._shapes.append({'type': 'rect',
                             'xref': f'x{axis}',
                             'yref': (f'y{axis} domain' if domain
                                      else f'y{axis}'),
                             'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1,
                             **self._style(colour, outline)})

    def add_shaded_region(self, start, stop,
                          colour=DEFAULT_COLOUR, outline=True):
        """
        Adds a shaded region to the plot.
        :param start: when to start the shaded
        region
        :param stop: when to stop the shaded region
        :param colour: the fill colour
        :param outline: if to draw the outline
        """
        for ax in self._subplots():
            self.add_rect(start, 0, stop, 1, ax, colour, outline,
                          domain=True)

    def shade_all(self):
        """
        For a new main plot, lets assume all of
        the data is shaded (included)
        """
        self.add_shaded_region(self._min, self._max)

    def new_plot(self, names: list[str], logs: list[dict]):
        """
        A method to create a plot from the
        sample logs. This will always create a
        fresh plot.
        :param names: a list of sample log names
        to plot
        :param logs: the sample log objects
        :returns: the figure object
        """
        x_list = []
        y_list = []
        y_titles = []
        for name, log in zip(names, logs):
            x_list.append(log['time'])
            y_list.append(log['value'])
            # some sample logs do not have a unit
            unit = log['unit'].strip()
            y_titles.append(f'{name} ({unit})' if unit else name)
        return self.plot(names, x_list, y_list, y_titles=y_titles)

    def add_trace(self, x, y, name, row, col):
        """
        A simple wrapper for the plotly scatter
        method. This is done to make mocking easier
        :param x: the x data
        :param y: the y data
        :param name: the label for the data
        :param row: the subplot row to place the data into
        :param col: the subplot col to place the data into
        """
        self.fig.add_trace(plotly.graph_objects.Scatter(
                    x=x,
                    y=y,
                    name=name,
                    mode='lines'
                    ),
                          row, col)

    def plot(self, labels, x_list, y_list, x_title='time', y_titles=None):
        """
        A method to plot a list of data as a vertically
        stacked figure. All of the list must match
        i.e. be in the same order.
        :param labels: the list of labels for the data
        :param x_list: a list of x values (list of lists)
        :param y_list: a list of y values (list of lists)
        :param x_title: the title for the shared x axis
        :param y_titles: the titles for the y axes, if
        none are given the labels are used
        :returns: the figure object
        """
        N = len(labels)

        if y_titles is None:
            y_titles = labels

        if N == 0:
            return self.fig

        # only stack vertically
        self.fig = make_subplots(rows=N,
                                 cols=1,
                                 x_title=x_title,
                                 shared_xaxes=True,
                                 vertical_spacing=0.02,
                                 start_cell='top-left')
        self._rows = N
        self.fig.update_layout(height=None if self.fill else FIXED_HEIGHT)

        # add data to the subplots
        for i, name in enumerate(labels):
            x = x_list[i]
            # plot lines as this is much faster than points
            self.add_trace(x,
                           y_list[i],
                           name,
                           i + 1,
                           1)
            self._min = min(self._min, np.min(x))

            self._max = max(self._max, np.max(x))
            self.fig.update_traces(hoverinfo='none')
            self.fig.update_yaxes(title_text=y_titles[i], row=i+1, col=1)
            # manually set y limits for subplots
            y_min = np.min(y_list[i])
            y_max = np.max(y_list[i])
            # padding for the plot of 3% of the data range
            dy = (y_max - y_min)*0.03
            self.fig.update_yaxes(range=[y_min - dy,
                                         y_max + dy],
                                  row=i+1)
        return self.fig
