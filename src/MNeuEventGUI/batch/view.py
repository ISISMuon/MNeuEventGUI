import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html
from dash.exceptions import PreventUpdate

from MNeuEventGUI.batch.wizard.view import (
    APPLY,
    AXES_CANVAS,
    COMBINE,
    SWEEPS_CANVAS,
)
from MNeuEventGUI.view_template import ViewTemplate

# the type of the pattern-matching IDs of the colour swatches
# in the pop up for editing a batch. Each ID also holds the
# swatch's colour.
SWATCH = 'batch-swatch'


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
    adding, removing and editing batches. This follows the
    MVP pattern.
    """

    def generate(self, presenter):
        """
        Creates the batch bar. The batch is chosen with the
        back/forward buttons or the dropdown (which can be
        searched). The pencil button opens a pop up for renaming
        and recolouring the active batch. Its colour is picked
        from the swatches (the default colours) or with the
        colour picker, which holds the chosen colour. It is
        closed without changes by its close button, escape or
        clicking outside of it.
        :param presenter: the presenter for the widget
        :returns: the layout of the widget
        """
        active = 0
        (options, prev_disabled, next_disabled,
         remove_disabled) = presenter.batch_controls()
        swatches = [html.Button(id={'type': SWATCH, 'colour': colour},
                                n_clicks=0,
                                title=colour,
                                style=self.swatch_button_style(colour))
                    for colour in presenter.SWATCH_COLOURS]
        return html.Div([
            dcc.Store(id=presenter.component_id('count'),
                      data=presenter.num_batches),
            dcc.Store(id=presenter.component_id('edited'), data=0),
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
            icon_button('bi-pencil', presenter.component_id('edit'),
                        'Rename or recolour this batch'),
            icon_button('bi-plus-lg', presenter.component_id('add'),
                        'Add a batch'),
            icon_button('bi-trash', presenter.component_id('remove'),
                        'Remove this batch', remove_disabled),
            dbc.Modal([
                dbc.ModalHeader(dbc.ModalTitle('Edit batch')),
                dbc.ModalBody([
                    dbc.Label('Name',
                              html_for=presenter.component_id('name')),
                    dbc.Input(id=presenter.component_id('name'),
                              type='text',
                              n_submit=0,
                              class_name='mb-3'),
                    dbc.Label('Colour'),
                    html.Div([
                        *swatches,
                        # the browser's colour picker, for any colour
                        html.Span(dbc.Input(
                                      id=presenter.component_id('colour'),
                                      type='color',
                                      class_name='form-control-color'),
                                  title='Choose any colour',
                                  className='ms-1'),
                        ],
                             className='d-flex flex-wrap align-items-center'),
                    html.Div(id=presenter.component_id('edit-error'),
                             className='text-danger mt-2'),
                    ]),
                dbc.ModalFooter(
                    dbc.Button('Save', id=presenter.component_id('save'),
                               n_clicks=0, color='primary')),
                ],
                      id=presenter.component_id('editor'),
                      is_open=False,
                      centered=True),
            ],
                        className='d-flex flex-wrap align-items-center '
                                  'mb-2 flex-shrink-0')

    @staticmethod
    def swatch_button_style(colour, selected=False):
        """
        :param colour: the colour of a swatch
        :param selected: if it is the picked colour
        :returns: the style of the swatch, which is
        outlined if it is the picked colour
        """
        return {'backgroundColor': colour,
                'width': '1.5rem',
                'height': '1.5rem',
                'borderRadius': '50%',
                'border': '2px solid white',
                'boxShadow': f'0 0 0 2px {"black" if selected else colour}',
                'margin': '0.25rem',
                'padding': 0,
                'cursor': 'pointer'}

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
        Sets the callbacks for choosing, adding,
        removing and editing batches.
        :param presenter: the presenter for the widget
        """
        active = presenter.component_id('select')
        num_batches = presenter.component_id('count')
        prev = presenter.component_id('prev')
        next_ = presenter.component_id('next')
        add = presenter.component_id('add')
        remove = presenter.component_id('remove')
        edited = presenter.component_id('edited')
        edit = presenter.component_id('edit')
        editor = presenter.component_id('editor')
        name = presenter.component_id('name')
        colour = presenter.component_id('colour')
        error = presenter.component_id('edit-error')
        save = presenter.component_id('save')

        # the dropdown options and buttons depend on
        # the number of batches and their names
        callback([Output(active, 'options'),
                  Output(prev, 'disabled'),
                  Output(next_, 'disabled'),
                  Output(remove, 'disabled')],
                 [Input(num_batches, 'data'),
                  Input(edited, 'data')],
                 prevent_initial_call=True)(presenter.batch_controls)

        # the pop up for editing the active batch
        callback([Output(editor, 'is_open', allow_duplicate=True),
                  Output(name, 'value'),
                  Output(colour, 'value', allow_duplicate=True),
                  Output(error, 'children', allow_duplicate=True)],
                 Input(edit, 'n_clicks'),
                 State(active, 'value'),
                 prevent_initial_call=True)(presenter.open_editor)

        callback([Output(editor, 'is_open', allow_duplicate=True),
                  Output(error, 'children', allow_duplicate=True),
                  Output(edited, 'data', allow_duplicate=True)],
                 [Input(save, 'n_clicks'),
                  Input(name, 'n_submit')],
                 [State(active, 'value'),
                  State(name, 'value'),
                  State(colour, 'value')],
                 prevent_initial_call=True)(presenter.save_edit)

        # a swatch puts its colour in the colour picker, and the
        # swatch for the picked colour is marked
        callback(Output(colour, 'value', allow_duplicate=True),
                 Input({'type': SWATCH, 'colour': ALL}, 'n_clicks'),
                 prevent_initial_call=True)(self.pick_swatch)

        callback(Output({'type': SWATCH, 'colour': ALL}, 'style'),
                 Input(colour, 'value'),
                 prevent_initial_call=True)(presenter.swatch_styles)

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

    @staticmethod
    def pick_swatch(n_clicks):
        """
        Gets the colour of the swatch that was clicked.
        :param n_clicks: the number of clicks of each swatch
        :returns: the colour
        :raises PreventUpdate: if no swatch was clicked (the
        swatches were just created)
        """
        if not ctx.triggered_id or not ctx.triggered[0]['value']:
            raise PreventUpdate
        return ctx.triggered_id['colour']
