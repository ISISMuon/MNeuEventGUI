"""
The view component for the Tutorials modal and tutorial popovers.
"""
import dash_bootstrap_components as dbc
from dash import (
    ALL,
    Input,
    Output,
    State,
    callback,
    clientside_callback,
    ctx,
    dcc,
    html,
    no_update,
)

from MNeuEventGUI.table.view import ADD
from MNeuEventGUI.time.presenter import TIME_TABLE
from MNeuEventGUI.tutorials.data import all_tutorials
from MNeuEventGUI.view_template import ViewTemplate

# the IDs of the tutorial components
MODAL = 'tutorials_pop_up'
OPEN_BTN = 'tutorials'
ROW = 'tutorial_row'
WARNING = 'tutorial_warning'
STATE = 'tutorial_state'
PENDING = 'tutorial_pending'
POPOVER = 'tutorial_popover'
POPOVER_TEXT = 'tutorial_text'
POPOVER_STEP = 'tutorial_step'
BACK, NEXT, CLOSE = 'tutorial_back', 'tutorial_next', 'tutorial_close'

# the Add button is disabled until data is loaded, so it
# tells us if a tutorial can sensibly be run
DATA_LOADED = (TIME_TABLE + ADD, 'disabled')
NO_DATA = "Load a file before starting this tutorial."


class TutorialsView(ViewTemplate):
    """
    The tutorials view, including the modal.
    """

    def generate(self, presenter):
        return html.Div([
            dcc.Store(id=STATE, data=None),
            dcc.Store(id=PENDING, data=None),
            dbc.Modal(
                [dbc.ModalHeader(dbc.ModalTitle("Tutorials")),
                 dbc.ModalBody([
                     dbc.ListGroup(self.generate_tutorials()),
                     html.P("", id=WARNING, className='text-danger mt-2 mb-0')
                     ])],
                id=MODAL,
                is_open=False,
                ),
            # the popover is moved from step to step by changing its target
            dbc.Popover(
                [dbc.PopoverBody([
                    html.P(id=POPOVER_TEXT),
                    html.Div([
                        html.Small(id=POPOVER_STEP,
                                   className='text-muted me-auto'),
                        dbc.ButtonGroup([
                            dbc.Button("Back", id=BACK, size='sm',
                                       color='secondary', outline=True),
                            dbc.Button("Next", id=NEXT, size='sm',
                                       color='primary'),
                            dbc.Button("Close", id=CLOSE, size='sm',
                                       color='secondary', outline=True),
                            ])],
                             className='d-flex align-items-center gap-2'),
                    ])],
                id=POPOVER,
                target=OPEN_BTN,
                is_open=False,
                trigger=None,
                placement='auto',
                ),
            ])

    def generate_tutorials(self):
        """
        Generate the row for each tutorial.
        """
        return [dbc.ListGroupItem(
                    [html.H6(tutorial.name, className='mb-1'),
                     html.P(tutorial.blurb, className='mb-0 small')],
                    id={'type': ROW, 'index': i},
                    action=True)
                for i, tutorial in enumerate(all_tutorials())]

    def set_callbacks(self, presenter):
        tutorials = all_tutorials()

        # every component that can move a tutorial on
        triggers = []
        for tutorial in tutorials:
            for step in tutorial.steps:
                trigger = step.advance_on[:2] if step.advance_on else None
                if trigger and trigger not in triggers:
                    triggers.append(trigger)

        # starts a tutorial, and moves through the steps
        callback([Output(STATE, 'data'),
                  Output(MODAL, 'is_open', allow_duplicate=True),
                  Output(WARNING, 'children')],
                 [Input({'type': ROW, 'index': ALL}, 'n_clicks'),
                  Input(OPEN_BTN, 'n_clicks'),
                  Input(BACK, 'n_clicks'),
                  Input(NEXT, 'n_clicks'),
                  Input(CLOSE, 'n_clicks'),
                  *[Input(*trigger) for trigger in triggers]],
                 [State(STATE, 'data'),
                  State(*DATA_LOADED)],
                 prevent_initial_call=True)(
                     lambda *args: self.update(tutorials, triggers, *args))

        # works out what the popover should show for the current step
        callback(Output(PENDING, 'data'),
                 Input(STATE, 'data'))(
                     lambda state: self.show_step(tutorials, state))

        # Next is locked on a required step until its condition is true,
        # which it may already be
        callback(Output(NEXT, 'disabled'),
                 [Input(STATE, 'data'),
                  *[Input(*trigger) for trigger in triggers]])(
                     lambda state, *values: self.next_locked(
                         tutorials, triggers, state, values))

        # the popover doesn't move when its target changes while it is
        # open, so each step closes it, then changes it and opens it
        # again once it has faded out
        clientside_callback(
            '''function(step) {
                const set = dash_clientside.set_props;
                set('tutorial_popover', {is_open: false});
                setTimeout(() => {
                    set('tutorial_popover',
                        {target: step.target, is_open: step.open});
                    set('tutorial_text', {children: step.text});
                    set('tutorial_step', {children: step.counter});
                    set('tutorial_back', {disabled: step.first});
                    set('tutorial_next', {children: step.next});
                }, 500);
                return window.dash_clientside.no_update;
            }''',
            Output(PENDING, 'id'),
            Input(PENDING, 'data'),
            prevent_initial_call=True)

    @staticmethod
    def update(tutorials, triggers, rows, *args):
        """
        Responds to anything that starts, moves or ends a tutorial.
        :param tutorials: the registered tutorials
        :param triggers: the (component, property) of each step trigger
        :param rows: the n_clicks of each tutorial's row
        :param args: the n_clicks of the buttons, the values of
        the step triggers, then the tutorial's state, then whether the
        Add button is disabled (which means no data is loaded).
        :returns: the new state, if the modal is open and the
        warning to show.
        """
        state, no_data = args[-2], args[-1]
        values = args[4:-2]
        triggered = ctx.triggered[0]
        trigger = ctx.triggered_id
        # the modal and warning are only changed when a tutorial is chosen
        other = (no_update, no_update)

        # the modal is opened
        if trigger == OPEN_BTN:
            return state, True, ""

        # a tutorial is chosen
        if isinstance(trigger, dict):
            if not triggered['value']:
                # the rows were re-rendered, rather than clicked
                return no_update, no_update, no_update
            if no_data and tutorials[trigger['index']].needs_data:
                return state, True, NO_DATA
            return {'tutorial': trigger['index'], 'step': 0,
                    'furthest': 0}, False, ""

        if not state:
            return no_update, *other

        steps = tutorials[state['tutorial']].steps
        step = state['step']
        if trigger == CLOSE:
            return None, *other
        if trigger == BACK:
            return {**state, 'step': max(step - 1, 0)}, *other

        # the other triggers move on: Next, or the step's own trigger
        own = steps[step].advance_on
        advance = trigger == NEXT or (
            own is not None
            and triggered['prop_id'] == '.'.join(own[:2])
            and (triggered['value'] == own[2] if len(own) > 2
                 else triggered['value']))
        if trigger == NEXT and TutorialsView.locked(
                steps, triggers, state, values):
            return no_update, *other
        if not advance:
            return no_update, *other
        if step + 1 >= len(steps):
            return None, *other
        return {**state, 'step': step + 1,
                'furthest': max(state['furthest'], step + 1)}, *other

    @staticmethod
    def locked(steps, triggers, state, values):
        """
        :param steps: the steps of the running tutorial
        :param triggers: the (component, property) of each step trigger
        :param state: the tutorial that is running, and its step
        :param values: the current value of each trigger
        :returns: if Next is locked: the step is required, and its
        condition isn't true now and wasn't completed earlier (before
        going back to the step).
        """
        step = steps[state['step']]
        if not step.required or state['step'] < state['furthest']:
            return False
        own = step.advance_on
        if own is None:
            return False
        value = values[triggers.index(tuple(own[:2]))]
        return not (value == own[2] if len(own) > 2 else bool(value))

    @staticmethod
    def next_locked(tutorials, triggers, state, values):
        """
        :param tutorials: the registered tutorials
        :param triggers: the (component, property) of each step trigger
        :param state: the tutorial that is running, and its step
        :param values: the current value of each trigger
        :returns: if the Next button is disabled.
        """
        if not state:
            return False
        steps = tutorials[state['tutorial']].steps
        return TutorialsView.locked(steps, triggers, state, values)

    @staticmethod
    def show_step(tutorials, state):
        """
        :param tutorials: the registered tutorials
        :param state: the tutorial that is running, and its step
        :returns: what the popover shows for the step: whether it is
        open, its target, text, step counter, whether Back is
        disabled and the Next label.
        """
        if not state:
            return {'open': False, 'target': OPEN_BTN, 'text': "",
                    'counter': "", 'first': True, 'next': "Next"}
        steps = tutorials[state['tutorial']].steps
        step = state['step']
        last = step + 1 == len(steps)
        return {'open': True, 'target': steps[step].component,
                'text': steps[step].text,
                'counter': f"Step {step + 1}/{len(steps)}",
                'first': step == 0, 'next': "Finish" if last else "Next"}
