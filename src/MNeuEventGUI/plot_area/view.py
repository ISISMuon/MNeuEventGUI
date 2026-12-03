from dash import dcc, html

from MNeuEventGUI.view_template import ViewTemplate

# suffixes for the IDs of the plot's components
PLOT = '_plot'
TOOLTIP = '_tooltip'


class PlotAreaView(ViewTemplate):
    """
    Create the view for the Plot Area widget.
    This follows the MVP pattern.
    """
    def generate(self, presenter):
        """
        Creates the layout for the widget.
        :param presenter: the presenter for the widget
        :returns: the layout for the view.
        """
        # a plot that fills its container is sized by the browser,
        # so the figure is given no height of its own (see the
        # presenter) and the graph is told to follow the container
        fill = {'height': '100%'} if presenter.fill else {}
        return html.Div([
            html.Div(dcc.Graph(id=presenter.component_id(PLOT),
                               clear_on_unhover=True,
                               responsive=presenter.fill,
                               style=fill),
                     style={'width': '100%',
                            'display': 'inline-block',
                            'padding': '0 20',
                            **fill}),
            dcc.Tooltip(id=presenter.component_id(TOOLTIP)),
                     ],
                        style={'width': '100%', **fill})
