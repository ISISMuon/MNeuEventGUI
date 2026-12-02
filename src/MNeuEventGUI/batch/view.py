import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html

from MNeuEventGUI.view_template import ViewTemplate


def icon_button(icon, component_id, title, disabled=False):
    """
    Creates a small button with an icon.
    :param icon: the bootstrap icon class
    :param component_id: the ID of the button
    :param title: the text shown when hovering on the button
    :param disabled: if the button starts disabled
    :returns: the button
    """
    return dbc.Button(html.I(className=icon),
                      id=component_id,
                      n_clicks=0,
                      color='link',
                      size='sm',
                      class_name='px-1',
                      title=title,
                      disabled=disabled)


class BatchView(ViewTemplate):
    """
    A class for the view of the bar for choosing,
    adding and removing batches. This follows the
    MVP pattern.
    """

    def generate(self, presenter):
        """
        Creates the batch bar. The batch is chosen with the
        back/forward buttons or the dropdown (which can be
        searched).
        :param presenter: the presenter for the widget
        :returns: the layout of the widget
        """
        active = 0
        (options, prev_disabled, next_disabled,
         remove_disabled, swatch) = presenter.batch_controls(active)
        return html.Div([
            dcc.Store(id=presenter.component_id('count'),
                      data=presenter.num_batches),
            icon_button('bi-chevron-left', presenter.component_id('prev'),
                        'Previous batch', prev_disabled),
            html.Span(id=presenter.component_id('swatch'), style=swatch),
            dcc.Dropdown(options,
                         active,
                         id=presenter.component_id('select'),
                         clearable=False,
                         searchable=True,
                         placeholder='Search batches',
                         style={'flex': '1 1 auto', 'minWidth': 0}),
            icon_button('bi-chevron-right', presenter.component_id('next'),
                        'Next batch', next_disabled),
            icon_button('bi-plus-lg', presenter.component_id('add'),
                        'Add a batch'),
            icon_button('bi-trash', presenter.component_id('remove'),
                        'Remove this batch', remove_disabled),
            ],
                        className='d-flex align-items-center mb-2')

    @staticmethod
    def swatch_style(colour):
        """
        :param colour: the colour of the active batch
        :returns: the style of the mark showing the
        active batch's colour (as used in the plot)
        """
        return {'backgroundColor': colour,
                'width': '0.75rem',
                'height': '0.75rem',
                'borderRadius': '50%',
                'flex': '0 0 auto',
                'marginRight': '0.25rem'}

    def set_callbacks(self, presenter):
        """
        Sets the callbacks for choosing, adding and
        removing batches.
        :param presenter: the presenter for the widget
        """
        active = presenter.component_id('select')
        num_batches = presenter.component_id('count')
        prev = presenter.component_id('prev')
        next_ = presenter.component_id('next')
        add = presenter.component_id('add')
        remove = presenter.component_id('remove')
        swatch = presenter.component_id('swatch')

        # the dropdown options and buttons depend on which batch is
        # active and on the number of batches
        callback([Output(active, 'options'),
                  Output(prev, 'disabled'),
                  Output(next_, 'disabled'),
                  Output(remove, 'disabled'),
                  Output(swatch, 'style')],
                 [Input(active, 'value'),
                  Input(num_batches, 'data')],
                 prevent_initial_call=True)(presenter.batch_controls)

        callback(Output(active, 'value', allow_duplicate=True),
                 Input(prev, 'n_clicks'),
                 State(active, 'value'),
                 prevent_initial_call=True)(presenter.previous_batch)

        callback(Output(active, 'value', allow_duplicate=True),
                 Input(next_, 'n_clicks'),
                 State(active, 'value'),
                 prevent_initial_call=True)(presenter.next_batch)

        callback([Output(active, 'value', allow_duplicate=True),
                  Output(num_batches, 'data', allow_duplicate=True)],
                 Input(add, 'n_clicks'),
                 prevent_initial_call=True)(presenter.add_batch)

        callback([Output(active, 'value', allow_duplicate=True),
                  Output(num_batches, 'data', allow_duplicate=True)],
                 Input(remove, 'n_clicks'),
                 State(active, 'value'),
                 prevent_initial_call=True)(presenter.remove_batch)
