"""
The view for the sweep wizard. It is a button which opens
an offcanvas listing the axes being swept over. Editing an
axis opens a second, wider, offcanvas over the first, with
the axis's sweeps and a plot of the subruns they make.

Applying the sweeps to the data is done by the batch
widget, which listens to the APPLY store (see
batch/view.py).
"""
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html
from dash.exceptions import PreventUpdate

from MNeuEventGUI.batch.wizard.model import FIELDS, CombineTypes, SweepTypes
from MNeuEventGUI.load_bar.view import FILE_NAME
from MNeuEventGUI.log.selector.view import MODAL, SELECTED
from MNeuEventGUI.view_template import ViewTemplate

# suffixes for the IDs of the wizard's components
OPEN = 'open'
AXES_CANVAS = 'axes-canvas'
SWEEPS_CANVAS = 'sweeps-canvas'
ADD_TIME = 'add-time'
ADD_LOG = 'add-log'
AXES = 'axes'
COMBINE = 'combine'
COMBINE_GROUP = 'combine-group'
CALCULATE = 'calculate'
TOTAL = 'total'
SET = 'set'
CONFIRM = 'confirm'
# a store that is changed when the sweeps should be applied
APPLY = 'apply'
# stores that are changed when the axes or the sweeps of
# the axis being edited change, so they are redrawn
AXES_CHANGED = 'axes-changed'
SWEEPS_CHANGED = 'sweeps-changed'
# if any of the sweeps being edited has an invalid value
INVALID = 'invalid'
# the key of the axis being edited
EDITING = 'editing'
ADD_SWEEP = 'add-sweep'
SWEEPS = 'sweeps'
PLOT = 'plot'

# the names shown to the user for each type of sweep and combination
SWEEP_NAMES = {SweepTypes.LINSPACE: 'Linear spacing',
               SweepTypes.GEOMSPACE: 'Logarithmic spacing',
               SweepTypes.RANGE: 'Fixed step size'}
# the text for the total number of subruns
TOTAL_TEXT = 'Number of subruns: {}'
NOT_CALCULATED = TOTAL_TEXT.format('Not calculated')

COMBINE_NAMES = {CombineTypes.MATCH: 'Paired in order',
                 CombineTypes.COMBINATIONS: 'Every combination'}

# the types of the pattern-matching IDs
EDIT_AXIS = 'wizard-edit-axis'
DELETE_AXIS = 'wizard-delete-axis'
ADD_SWEEP_TYPE = 'wizard-add-sweep-type'
DELETE_SWEEP = 'wizard-delete-sweep'
# the inputs for each of a sweep's fields (see model.FIELDS)
# and the feedback shown when they are invalid
FIELD = 'wizard-sweep-{}'
FEEDBACK = 'wizard-sweep-{}-feedback'


def clicked(n_clicks):
    """
    Gets the pattern-matching ID of the button that
    was clicked. Buttons that are drawn trigger the
    callback too, with no clicks, so they are ignored.
    :param n_clicks: the clicks of the buttons (unused,
    the callback context is read instead)
    :returns: the ID of the button that was clicked
    """
    if not ctx.triggered or not ctx.triggered[0]['value']:
        raise PreventUpdate
    return ctx.triggered_id


class SweepWizardView(ViewTemplate):
    """
    A class for the view of the sweep wizard.
    This follows the MVP pattern.
    """

    def generate(self, presenter):
        """
        Creates the button for opening the wizard and the
        wizard's offcanvases.
        :param presenter: the presenter for the widget
        :returns: the layout of the widget
        """
        _id = presenter.component_id
        axes_canvas = dbc.Offcanvas([
            html.Div([
                dbc.Button('Add time', id=_id(ADD_TIME), n_clicks=0,
                           color='primary', size='sm',
                           class_name='me-2'),
                dbc.Button('Add sample log...', id=_id(ADD_LOG),
                           n_clicks=0, color='primary', size='sm'),
                ], className='mb-3'),
            dbc.ListGroup(id=_id(AXES), class_name='mb-3'),
            html.Div([
                dbc.Label('Combine sweeps', html_for=_id(COMBINE),
                          class_name='small mb-1'),
                dbc.Select(id=_id(COMBINE),
                           options=[{'label': label, 'value': value}
                                    for value, label
                                    in COMBINE_NAMES.items()],
                           value=CombineTypes.MATCH,
                           size='sm',
                           class_name='mb-2'),
                ], id=_id(COMBINE_GROUP), hidden=True),
            html.Div([
                dbc.Button('Calculate', id=_id(CALCULATE), n_clicks=0,
                           color='secondary', size='sm',
                           class_name='me-2', disabled=True),
                html.Span(NOT_CALCULATED, id=_id(TOTAL),
                          className='small'),
                ], className='d-flex align-items-center mb-4'),
            dbc.Button('Set sweeps', id=_id(SET), n_clicks=0,
                       color='success', disabled=True),
            dcc.ConfirmDialog(
                id=_id(CONFIRM),
                message='Setting the sweeps will replace the filters '
                        'of every batch. Continue?'),
            ],
                                    id=_id(AXES_CANVAS),
                                    title='Sweeps',
                                    placement='start',
                                    is_open=False)

        add_sweep = dbc.DropdownMenu(
            [dbc.DropdownMenuItem(label,
                                  id={'type': ADD_SWEEP_TYPE,
                                      'sweep_type': value},
                                  n_clicks=0)
             for value, label in SWEEP_NAMES.items()],
            id=_id(ADD_SWEEP),
            label='Add sweep...',
            size='sm',
            class_name='mb-3')

        sweeps_canvas = dbc.Offcanvas(
            dbc.Row([
                dbc.Col([add_sweep, html.Div(id=_id(SWEEPS))],
                        width=6,
                        class_name='overflow-auto mh-100'),
                dbc.Col(dcc.Graph(id=_id(PLOT),
                                  config={'displaylogo': False},
                                  style={'height': '100%'}),
                        width=6, class_name='mh-100'),
                ], class_name='h-100'),
            id=_id(SWEEPS_CANVAS),
            title='Edit sweeps',
            placement='start',
            is_open=False,
            style={'width': '85%'})

        return html.Div([
            dbc.Button('Create sweeps...', id=_id(OPEN), n_clicks=0,
                       color='primary', outline=True, disabled=True,
                       class_name='w-100 mt-2 flex-shrink-0'),
            dcc.Store(id=_id(AXES_CHANGED), data=0),
            dcc.Store(id=_id(SWEEPS_CHANGED), data=0),
            dcc.Store(id=_id(INVALID), data=False),
            dcc.Store(id=_id(EDITING)),
            dcc.Store(id=_id(APPLY), data=0),
            axes_canvas,
            sweeps_canvas,
            presenter.selector.layout,
            ])

    # ----------------------------------------------------- components

    @staticmethod
    def axis_row(axis, label, subruns):
        """
        :param axis: the key of the axis
        :param label: the name of the axis
        :param subruns: the number of subruns on the axis
        :returns: the row for the axis in the list of axes
        """
        count = (f'{subruns} subrun{"" if subruns == 1 else "s"}'
                 if subruns else 'No sweeps')
        return dbc.ListGroupItem(html.Div([
            html.Span(label, className='fw-semibold me-auto text-truncate'),
            dbc.Badge(count, color='light', text_color='dark',
                      class_name='me-2'),
            dbc.Button(html.I(className='bi-pencil'),
                       id={'type': EDIT_AXIS, 'axis': axis},
                       n_clicks=0, color='link', size='sm',
                       class_name='px-1', title=f'Edit the {label} sweeps'),
            dbc.Button(html.I(className='bi-trash'),
                       id={'type': DELETE_AXIS, 'axis': axis},
                       n_clicks=0, color='link', size='sm',
                       class_name='px-1 text-danger',
                       title=f'Remove the {label} axis'),
            ], className='d-flex align-items-center'))

    @staticmethod
    def _field(sweep_id, field, label, value, width, **input_props):
        """
        :param sweep_id: the ID of the sweep
        :param field: the field of the sweep
        :param label: the label for the field
        :param value: the value of the field
        :param width: the width of the column
        :param input_props: other properties of the input
        :returns: a labelled input for one field of a sweep
        """
        return dbc.Col([
            dbc.Label(label, class_name='small mb-0'),
            dbc.Input(id={'type': FIELD.format(field), 'sweep': sweep_id},
                      value=value, size='sm', debounce=True,
                      **input_props),
            dbc.FormFeedback(id={'type': FEEDBACK.format(field),
                                 'sweep': sweep_id},
                             type='invalid'),
            ], width=width)

    @staticmethod
    def sweep_row(sweep_id, sweep, colour):
        """
        :param sweep_id: the ID of the sweep
        :param sweep: the sweep
        :param colour: the colour of the sweep in the plot
        :returns: the card for editing the sweep
        """
        field = SweepWizardView._field
        if sweep.counts_subruns:
            spacing = field(sweep_id, 'spacing', 'Subruns', sweep.spacing,
                            2, type='number', min=1, step=1)
        else:
            spacing = field(sweep_id, 'spacing', 'Step', sweep.spacing,
                            2, type='number', step='any')
        return dbc.Card(dbc.CardBody([
            html.Div([
                html.Span(style={'backgroundColor': colour,
                                 'display': 'inline-block',
                                 'width': '0.75rem',
                                 'height': '0.75rem',
                                 'borderRadius': '50%',
                                 'marginRight': '0.5rem'}),
                dbc.Badge(SWEEP_NAMES[sweep.sweep_type], color='secondary',
                          class_name='me-auto'),
                dbc.Button(html.I(className='bi-trash'),
                           id={'type': DELETE_SWEEP, 'sweep': sweep_id},
                           n_clicks=0, color='link', size='sm',
                           class_name='p-0 text-danger',
                           title='Remove this sweep'),
                ], className='d-flex align-items-center mb-1'),
            dbc.Row([
                field(sweep_id, 'name', 'Name', sweep.name, 4,
                      type='text'),
                field(sweep_id, 'start', 'Start', sweep.start, 3,
                      type='number', step='any'),
                field(sweep_id, 'end', 'End', sweep.end, 3,
                      type='number', step='any'),
                spacing,
                ], class_name='g-2'),
            ], class_name='p-2'), class_name='mb-2')

    # ------------------------------------------------------ callbacks

    def set_callbacks(self, presenter):
        """
        Sets the callbacks for the wizard.
        :param presenter: the presenter for the widget
        """
        _id = presenter.component_id

        # the wizard can only be used once there is data
        callback(Output(_id(OPEN), 'disabled'),
                 Input(FILE_NAME, 'children'),
                 prevent_initial_call=True)(presenter.open_disabled)

        callback([Output(_id(AXES_CANVAS), 'is_open'),
                  Output(_id(AXES_CHANGED), 'data')],
                 Input(_id(OPEN), 'n_clicks'),
                 prevent_initial_call=True)(
                     lambda n_clicks: (True, presenter.changed()))

        callback([Output(_id(AXES), 'children'),
                  Output(_id(ADD_TIME), 'disabled'),
                  Output(_id(COMBINE_GROUP), 'hidden'),
                  Output(_id(TOTAL), 'children')],
                 Input(_id(AXES_CHANGED), 'data'),
                 prevent_initial_call=True)(presenter.render_axes)

        callback([Output(_id(CALCULATE), 'disabled'),
                  Output(_id(SET), 'disabled')],
                 [Input(_id(AXES_CHANGED), 'data'),
                  Input(_id(INVALID), 'data')],
                 prevent_initial_call=True)(presenter.buttons_disabled)

        def add_time(n_clicks):
            presenter.add_time_axis()
            return presenter.changed()

        callback(Output(_id(AXES_CHANGED), 'data', allow_duplicate=True),
                 Input(_id(ADD_TIME), 'n_clicks'),
                 prevent_initial_call=True)(add_time)

        callback(Output(presenter.selector.component_id(MODAL), 'is_open',
                        allow_duplicate=True),
                 Input(_id(ADD_LOG), 'n_clicks'),
                 prevent_initial_call=True)(
                     lambda n_clicks: presenter.selector.open())

        def add_log(log):
            if not log:
                raise PreventUpdate
            presenter.add_log_axis(log)
            return presenter.changed()

        callback(Output(_id(AXES_CHANGED), 'data', allow_duplicate=True),
                 Input(presenter.selector.component_id(SELECTED), 'data'),
                 prevent_initial_call=True)(add_log)

        def delete_axis(n_clicks):
            presenter.delete_axis(clicked(n_clicks)['axis'])
            return presenter.changed()

        callback(Output(_id(AXES_CHANGED), 'data', allow_duplicate=True),
                 Input({'type': DELETE_AXIS, 'axis': ALL}, 'n_clicks'),
                 prevent_initial_call=True)(delete_axis)

        callback([Output(_id(EDITING), 'data'),
                  Output(_id(SWEEPS_CANVAS), 'is_open')],
                 Input({'type': EDIT_AXIS, 'axis': ALL}, 'n_clicks'),
                 prevent_initial_call=True)(
                     lambda n_clicks: (clicked(n_clicks)['axis'], True))

        # the subrun counts are updated when the user
        # has finished editing an axis's sweeps
        def close_sweeps(is_open):
            if is_open:
                raise PreventUpdate
            return presenter.changed()

        callback(Output(_id(AXES_CHANGED), 'data', allow_duplicate=True),
                 Input(_id(SWEEPS_CANVAS), 'is_open'),
                 prevent_initial_call=True)(close_sweeps)

        callback([Output(_id(SWEEPS_CANVAS), 'title'),
                  Output(_id(SWEEPS), 'children'),
                  Output(_id(PLOT), 'figure'),
                  Output(_id(INVALID), 'data')],
                 [Input(_id(EDITING), 'data'),
                  Input(_id(SWEEPS_CHANGED), 'data')],
                 prevent_initial_call=True)(presenter.render_sweeps)

        def add_sweep(n_clicks, axis):
            sweep_type = clicked(n_clicks)['sweep_type']
            presenter.add_sweep(axis, SweepTypes(sweep_type))
            return presenter.changed()

        callback(Output(_id(SWEEPS_CHANGED), 'data'),
                 Input({'type': ADD_SWEEP_TYPE, 'sweep_type': ALL},
                       'n_clicks'),
                 State(_id(EDITING), 'data'),
                 prevent_initial_call=True)(add_sweep)

        def delete_sweep(n_clicks, axis):
            presenter.delete_sweep(axis, clicked(n_clicks)['sweep'])
            return presenter.changed()

        callback(Output(_id(SWEEPS_CHANGED), 'data', allow_duplicate=True),
                 Input({'type': DELETE_SWEEP, 'sweep': ALL}, 'n_clicks'),
                 State(_id(EDITING), 'data'),
                 prevent_initial_call=True)(delete_sweep)

        # every field of every sweep is checked together, as
        # some checks (e.g. start < end, unique names) depend
        # on more than one field
        callback([Output({'type': FIELD.format(name), 'sweep': ALL},
                         'invalid') for name in FIELDS]
                 + [Output({'type': FEEDBACK.format(name), 'sweep': ALL},
                           'children') for name in FIELDS]
                 + [Output(_id(PLOT), 'figure', allow_duplicate=True),
                    Output(_id(INVALID), 'data', allow_duplicate=True)],
                 [Input({'type': FIELD.format(name), 'sweep': ALL}, 'value')
                  for name in FIELDS],
                 [State({'type': FIELD.format(FIELDS[0]), 'sweep': ALL},
                        'id'),
                  State(_id(EDITING), 'data')],
                 prevent_initial_call=True)(presenter.edit_sweeps)

        callback(Output(_id(TOTAL), 'children', allow_duplicate=True),
                 Input(_id(CALCULATE), 'n_clicks'),
                 State(_id(COMBINE), 'value'),
                 prevent_initial_call=True)(presenter.calculate)

        # a new way of combining the sweeps makes the total out of date
        callback(Output(_id(TOTAL), 'children', allow_duplicate=True),
                 Input(_id(COMBINE), 'value'),
                 prevent_initial_call=True)(lambda value: NOT_CALCULATED)

        callback([Output(_id(CONFIRM), 'displayed'),
                  Output(_id(APPLY), 'data', allow_duplicate=True)],
                 Input(_id(SET), 'n_clicks'),
                 State(_id(COMBINE), 'value'),
                 prevent_initial_call=True)(presenter.request_set)

        callback(Output(_id(APPLY), 'data', allow_duplicate=True),
                 Input(_id(CONFIRM), 'submit_n_clicks'),
                 prevent_initial_call=True)(
                     lambda n_clicks: presenter.changed())
