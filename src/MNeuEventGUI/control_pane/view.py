import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, html

from MNeuEventGUI.batch.presenter import ACTIVE, EDITED
from MNeuEventGUI.load_bar.view import FILE_NAME
from MNeuEventGUI.log.presenter import LOG_TABLE
from MNeuEventGUI.plot_area.view import PLOT, TOOLTIP
from MNeuEventGUI.table.view import CHANGED_STATE
from MNeuEventGUI.time.presenter import TIME_TABLE
from MNeuEventGUI.view_template import ViewTemplate

# the ID of the box holding the batch and filter controls
CONTROLS = 'controls'
# the ID of the message shown over the controls, and its text
CONTROLS_MSG = 'controls_message'
NO_DATA = 'Load event data to get started.'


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

        # the batch bar chooses which batch the filters show.
        # The controls are boxed together, and are faded out
        # until there is data to filter. The message is a
        # sibling of the box, so that it is not faded too.
        batches = html.Div([
            dbc.Card([
                presenter._batch.layout,
                presenter._filters.layout,
                ],
                     id=presenter.component_id(CONTROLS),
                     # the column is narrow, so the box is given
                     # less padding than a card body's. The box
                     # shrinks to leave room for the sweep wizard's
                     # button below it, so the filters scroll
                     # rather than the app (the controls are the
                     # card's own children, so that they can be
                     # sized by it)
                     class_name='p-2 w-100 flex-shrink-1',
                     style=self.controls_style(False)),
            # the wizard's button is outside the box, so it is
            # not faded with it (it is disabled instead)
            presenter._batch.wizard.layout,
            html.H5(NO_DATA,
                    id=presenter.component_id(CONTROLS_MSG),
                    style=self.message_style(False)),
            ],
                           className='position-relative w-100 d-flex '
                                     'flex-column justify-content-center')

        # the row takes up the space left by the bars above and
        # below it. The columns fill its height, so that the box
        # can be capped at it and the plot can fill it
        return dbc.Row([
                    dbc.Col(batches, width=filter_width,
                            class_name='d-flex mh-100'),
                    dbc.Col(presenter._plot.layout, width=12-filter_width,
                            class_name='d-flex mh-100')
                    ],
                        className="g-0 flex-grow-1 overflow-hidden",
                        style={'minHeight': 0})

    @staticmethod
    def controls_style(loaded):
        """
        :param loaded: if a file is loaded
        :returns: the style of the box holding the batch and
        filter controls, which is faded out and cannot be
        used when there is no data
        """
        # the box can shrink below the height of its contents
        style = {'minHeight': 0}
        if loaded:
            return style
        return {**style, 'opacity': 0.25, 'pointerEvents': 'none'}

    @staticmethod
    def message_style(loaded):
        """
        :param loaded: if a file is loaded
        :returns: the style of the message asking for data,
        which is centred over the faded out controls (and
        hidden once there is data)
        """
        if loaded:
            return {'display': 'none'}
        return {'position': 'absolute',
                'top': '50%',
                'left': 0,
                'right': 0,
                'transform': 'translateY(-50%)',
                'textAlign': 'center',
                'color': 'black',
                # clicks go to the controls, not the message
                'pointerEvents': 'none'}

    def set_callbacks(self, presenter):
        """
        Set the callbacks for the widget
        :param pressenter: the presenter for the widget
        """
        plot = presenter._plot.component_id(PLOT)
        tooltip = presenter._plot.component_id(TOOLTIP)

        # the controls are faded out, under a message asking
        # for data, until a file is loaded
        callback([Output(presenter.component_id(CONTROLS), 'style'),
                  Output(presenter.component_id(CONTROLS_MSG), 'style')],
                 Input(FILE_NAME, 'children'),
                 prevent_initial_call=True)(presenter.enable_controls)

        # the plot shows every batch, which it reads from the data.
        # The tables show the active batch, and are refilled when it
        # changes or a batch is added or removed, so they are the
        # signal for the data having changed. Editing a batch can
        # change its colour, so that redraws the plot too.
        # The filter type is picked up from the model, so we trigger
        # off the time table's changed state signal. Using the dropdown
        # directly would race with the callback that updates the model.
        callback(Output(plot, 'figure', allow_duplicate=True),
                 [Input(TIME_TABLE, 'rowData'),
                  Input(LOG_TABLE, 'rowData'),
                  Input(TIME_TABLE + CHANGED_STATE, 'data'),
                  Input(EDITED, 'data')],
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
