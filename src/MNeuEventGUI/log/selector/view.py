import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html

from MNeuEventGUI.plot_area.view import PLOT
from MNeuEventGUI.view_template import ViewTemplate

# suffixes for the IDs of the selector's components
MODAL = '-modal'
SELECTION = '-selection'
SELECTED = '-selected'
OK = '-ok'
CANCEL = '-cancel'
MAX = '-max'
MEAN = '-mean'
MIN = '-min'
STD = '-std'


class SampleLogSelectorView(ViewTemplate):
    """
    A class for the view of the sample log
    selector pop up. This follows the MVP pattern.
    """

    def generate(self, presenter):
        """
        Creates the pop up, with a dropdown and the
        statistics of the sample log next to its plot.
        :param presenter: the presenter for the widget
        :returns: the layout of the pop up
        """
        _id = presenter.component_id
        text = html.Div([html.H4('Sample log:'),
                         dcc.Dropdown([],
                                      id=_id(SELECTION),
                                      clearable=False),
                         html.Hr(),
                         html.H4('Statistics'),
                         html.P('max: 0.0', id=_id(MAX)),
                         html.P('mean: 0.0', id=_id(MEAN)),
                         html.P('min: 0.0', id=_id(MIN)),
                         html.Hr(),
                         html.P('sigma (std): 0.0', id=_id(STD)),
                         ])
        # set width of the text area
        text_width = 4

        body = dbc.Row([dbc.Col(text, width=text_width),
                        dbc.Col(presenter._plot.layout,
                                width=12-text_width)],
                       className="g-0", align='center')

        btns = html.Div([dbc.Button('ok',
                                    color='secondary',
                                    id=_id(OK),
                                    n_clicks=0,
                                    className='ms-auto'),
                         dbc.Button('cancel',
                                    color='secondary',
                                    n_clicks=0,
                                    id=_id(CANCEL),
                                    className='ms-md-2')])

        return html.Div([
            dcc.Store(id=_id(SELECTED)),
            dbc.Modal(
                [dbc.ModalHeader(dbc.ModalTitle('Sample log selection'),
                                 close_button=False),
                 dbc.ModalBody(body),
                 dbc.ModalFooter(btns)],
                id=_id(MODAL),
                size='xl',
                is_open=False),
            ])

    def set_callbacks(self, presenter):
        """
        Sets the callbacks for filling the dropdown when
        the pop up opens, showing the sample log being
        looked at, and closing the pop up.
        :param presenter: the presenter for the widget
        """
        _id = presenter.component_id

        callback([Output(_id(SELECTION), 'options'),
                  Output(_id(SELECTION), 'value')],
                 Input(_id(MODAL), 'is_open'),
                 prevent_initial_call=True)(presenter.fill)

        callback([Output(presenter._plot.component_id(PLOT), 'figure',
                         allow_duplicate=True),
                  Output(_id(MAX), 'children'),
                  Output(_id(MEAN), 'children'),
                  Output(_id(MIN), 'children'),
                  Output(_id(STD), 'children')],
                 Input(_id(SELECTION), 'value'),
                 prevent_initial_call=True)(presenter.show_log_data)

        callback([Output(_id(MODAL), 'is_open', allow_duplicate=True),
                  Output(_id(SELECTED), 'data')],
                 Input(_id(OK), 'n_clicks'),
                 State(_id(SELECTION), 'value'),
                 prevent_initial_call=True)(presenter.confirm)

        callback(Output(_id(MODAL), 'is_open', allow_duplicate=True),
                 Input(_id(CANCEL), 'n_clicks'),
                 prevent_initial_call=True)(presenter.cancel)
