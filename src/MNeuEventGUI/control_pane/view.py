import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, html

from MNeuEventGUI.batch.presenter import ACTIVE
from MNeuEventGUI.log.presenter import LOG_TABLE
from MNeuEventGUI.plot_area.view import PLOT, TOOLTIP
from MNeuEventGUI.table.view import CHANGED_STATE
from MNeuEventGUI.time.presenter import TIME_TABLE
from MNeuEventGUI.view_template import ViewTemplate


class ControlPaneView(ViewTemplate):
    """
    Creates the main dash app for event filtering.
    """

    def generate(self, presenter):
        """
        Create the view for the app
        :param presenter: the presenter for the widget
        :returns: the app's view
        """

        # set width of the filter tables
        filter_width = 2

        # the batch bar chooses which batch the filters show
        batches = html.Div([
            presenter._batch.layout,
            presenter._filters.layout,
            ])

        # setup the layout
        return dbc.Row([
                    dbc.Col(batches, width=filter_width),
                    dbc.Col(presenter._plot.layout, width=12-filter_width)
                    ],
                        className="g-0", align='center')

    def set_callbacks(self, presenter):
        """
        Set the callbacks for the widget
        :param pressenter: the presenter for the widget
        """
        plot = presenter._plot.component_id(PLOT)
        tooltip = presenter._plot.component_id(TOOLTIP)

        # the plot shows every batch, which it reads from the data.
        # The tables show the active batch, and are refilled when it
        # changes or a batch is added or removed, so they are the
        # signal for the data having changed.
        # The filter type is picked up from the model, so we trigger
        # off the time table's changed state signal. Using the dropdown
        # directly would race with the callback that updates the model.
        callback(Output(plot, 'figure', allow_duplicate=True),
                 [Input(TIME_TABLE, 'rowData'),
                  Input(LOG_TABLE, 'rowData'),
                  Input(TIME_TABLE + CHANGED_STATE, 'data')],
                 State(ACTIVE, 'value'),
                 prevent_initial_call=True)(presenter.make_plot)

        callback([Output(tooltip, 'show', allow_duplicate=True),
                  Output(tooltip, 'bbox', allow_duplicate=True),
                  Output(tooltip, 'children', allow_duplicate=True)],
                 Input(plot, 'hoverData'),
                 prevent_initial_call=True)(presenter.display_hover)

    def hover_text(self, pt, lines):
        """
        A method to generate the text for the tooltip
        (hover text).
        :param pt: the information about the point being hovered on
        :param lines: the status text for each batch
        :returns: An updated layout for the tooltip
        """
        children = html.Div([
            html.H5('Data Point'),
            html.P(f"x: {pt['x']:.3f},  y: {pt['y']:.3f}"),
            html.H5('Status'),
            *[html.P(line) for line in lines]
            ])
        return children
