import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html

from MNeuEventGUI.batch.wizard.view import (
    APPLY,
    AXES_CANVAS,
    COMBINE,
    SWEEPS_CANVAS,
)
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
         remove_disabled) = presenter.batch_controls()
        return html.Div([
            dcc.Store(id=presenter.component_id('count'),
                      data=presenter.num_batches),
            icon_button('bi-chevron-left', presenter.component_id('prev'),
                        'Previous batch', prev_disabled),
            dcc.Dropdown(options,
                         active,
                         id=presenter.component_id('select'),
                         clearable=False,
                         searchable=True,
                         placeholder='Search batches',
                         # the dropdown takes the space left by the
                         # buttons, so a long name is cut short (see
                         # batch_option) rather than widening the bar.
                         # The bar wraps rather than squeezing the
                         # dropdown too narrow to read a batch's name
                         style={'flex': '1 1 0', 'minWidth': '6rem'}),
            icon_button('bi-chevron-right', presenter.component_id('next'),
                        'Next batch', next_disabled),
            icon_button('bi-plus-lg', presenter.component_id('add'),
                        'Add a batch'),
            icon_button('bi-trash', presenter.component_id('remove'),
                        'Remove this batch', remove_disabled),
            ],
                        className='d-flex flex-wrap align-items-center '
                                  'mb-2 flex-shrink-0')

    @staticmethod
    def swatch_style(colour):
        """
        :param colour: the colour of a batch
        :returns: the style of the mark showing the
        batch's colour (as used in the plot)
        """
        return {'backgroundColor': colour,
                'display': 'inline-block',
                'verticalAlign': 'middle',
                'width': '0.75rem',
                'height': '0.75rem',
                'borderRadius': '50%',
                'marginRight': '0.25rem'}

    @staticmethod
    def batch_option(colour, label):
        """
        :param colour: the colour of the batch
        :param label: the name of the batch
        :returns: the label of the batch's entry in the
        dropdown, which is its name marked with its colour.
        A name too long to fit ends with '...', and is shown
        in full when hovered over
        """
        return html.Span([html.Span(style=BatchView.swatch_style(colour)),
                          label],
                         title=label,
                         style={'display': 'block',
                                'overflow': 'hidden',
                                'textOverflow': 'ellipsis',
                                'whiteSpace': 'nowrap'})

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

        # the dropdown options and buttons depend on
        # the number of batches
        callback([Output(active, 'options'),
                  Output(prev, 'disabled'),
                  Output(next_, 'disabled'),
                  Output(remove, 'disabled')],
                 Input(num_batches, 'data'),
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

        # the sweep wizard replaces the batches
        wizard = presenter.wizard.component_id
        callback([Output(active, 'value', allow_duplicate=True),
                  Output(num_batches, 'data', allow_duplicate=True),
                  Output(wizard(AXES_CANVAS), 'is_open',
                         allow_duplicate=True),
                  Output(wizard(SWEEPS_CANVAS), 'is_open',
                         allow_duplicate=True)],
                 Input(wizard(APPLY), 'data'),
                 [State(wizard(COMBINE), 'value'),
                  State(active, 'value')],
                 prevent_initial_call=True)(presenter.set_sweeps)
