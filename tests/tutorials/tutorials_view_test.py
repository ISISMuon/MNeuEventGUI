import unittest
from unittest.mock import patch

from dash import no_update

from MNeuEventGUI.tutorials.data import all_tutorials
from MNeuEventGUI.tutorials.model import Tutorial, TutorialStep
from MNeuEventGUI.tutorials.view import (
    BACK,
    CLOSE,
    NEXT,
    NO_DATA,
    OPEN_BTN,
    ROW,
    TutorialsView,
)

CLICK = ('a', 'n_clicks')
VALUE = ('b', 'value')

MOCK = Tutorial(
    name="mock", blurb="mock",
    steps=[
        TutorialStep('x', "first", advance_on=CLICK, required=True),
        TutorialStep('y', "second", advance_on=(*VALUE, 'go'), required=True),
        TutorialStep('z', "third"),
        ])
NO_DATA_TUTORIAL = Tutorial(name="open", blurb="", steps=MOCK.steps,
                            needs_data=False)
TUTORIALS = [MOCK, NO_DATA_TUTORIAL]
TRIGGERS = [CLICK, VALUE]


def state(step, furthest=None):
    return {'tutorial': 0, 'step': step,
            'furthest': step if furthest is None else furthest}


def update(trigger, value=True, current=None, no_data=False,
           prop_id=None):
    """
    Calls `TutorialsView.update` as Dash would.

    :param trigger: the triggered ID
    :param value: the new value of the triggered property
    :param current: the state of the running tutorial
    :param no_data: if no data is loaded
    :param prop_id: the triggered prop ID, if it isn't the ID's n_clicks
    """
    if prop_id is None:
        prop_id = f"{trigger}.n_clicks"
    with patch('MNeuEventGUI.tutorials.view.ctx') as ctx:
        ctx.triggered = [{'prop_id': prop_id, 'value': value}]
        ctx.triggered_id = trigger
        return TutorialsView.update(
            TUTORIALS, TRIGGERS, [None, None], 0, 0, 0, 0, 0, 0,
            current, no_data)


class TutorialRegistryTest(unittest.TestCase):
    def test_registered_tutorials_are_well_formed(self):
        for tutorial in all_tutorials():
            self.assertIsInstance(tutorial, Tutorial)
            self.assertTrue(tutorial.steps)
            for step in tutorial.steps:
                if step.required:
                    self.assertIsNotNone(step.advance_on)
                if step.advance_on:
                    self.assertIn(len(step.advance_on), (2, 3))


class TutorialUpdateTest(unittest.TestCase):
    """Test a tutorial starts when clicked."""
    def test_choosing_tutorial_starts_it(self):
        result = update({'type': ROW, 'index': 1}, value=1)
        self.assertEqual(result, (state(0) | {'tutorial': 1}, False, ""))

    """Test the needs_data bool correctly blocks a needs_data tutorial."""
    def test_no_data_blocks_tutorials_that_need_it(self):
        result = update({'type': ROW, 'index': 0}, value=1, no_data=True)
        self.assertEqual(result, (None, True, NO_DATA))

    """Test the needs_data bool correctly allows a not needs_data tutorial."""
    def test_no_data_allows_tutorials_that_dont_need_it(self):
        result = update({'type': ROW, 'index': 1}, value=1, no_data=True)
        self.assertEqual(result[0]['tutorial'], 1)

    """Test the state reverts when you hit Back."""
    def test_back_goes_back_but_not_before_start(self):
        self.assertEqual(update(BACK, current=state(1))[0],
                         {'tutorial': 0, 'step': 0, 'furthest': 1})
        self.assertEqual(update(BACK, current=state(0))[0]['step'], 0)

    """Test the state advances when you hit Next, and records user progress."""
    def test_next_advances_and_tracks_furthest(self):
        result = update(NEXT, current=state(2, 2) | {'step': 1})[0]
        self.assertEqual(result, {'tutorial': 0, 'step': 2, 'furthest': 2})

    """Test the tutorial ends after the last step."""
    def test_next_on_last_step_finishes(self):
        self.assertIsNone(update(NEXT, current=state(2))[0])

    """Test the Next button is blocked when on an incomplete required step."""
    def test_next_blocked_while_required_step_incomplete(self):
        self.assertEqual(update(NEXT, current=state(0))[0], no_update)

    """Test the state advances when the condition is satisfied."""
    def test_own_trigger_advances(self):
        result = update('a', current=state(0))
        self.assertEqual(result[0]['step'], 1)

    """Test the state does not advance when the condition is not satisfied."""
    def test_own_trigger_with_falsy_value_does_not_advance(self):
        self.assertEqual(update('a', value=0, current=state(0))[0],
                         no_update)

    """Test advances_on works for a specific value (3-tuple argument)"""
    def test_specific_value_trigger(self):
        current = state(1)
        right = update('b', value='go', current=current,
                       prop_id='b.value')
        wrong = update('b', value='stop', current=current,
                       prop_id='b.value')
        self.assertEqual(right[0]['step'], 2)
        self.assertEqual(wrong[0], no_update)


class TutorialShowStepTest(unittest.TestCase):
    """Test the popover data is all correct on the first step."""
    def test_first_step(self):
        step = TutorialsView.show_step(TUTORIALS, state(0))
        self.assertEqual(step, {'open': True, 'target': 'x',
                                'text': "first", 'counter': "Step 1/3",
                                'first': True, 'next': "Next"})

    """Test the last step says Finish instead of Next."""
    def test_last_step_says_finish(self):
        step = TutorialsView.show_step(TUTORIALS, state(2))
        self.assertEqual(step['next'], "Finish")
        self.assertFalse(step['first'])


class TutorialRowsTest(unittest.TestCase):
    """Test the number of tutorial rows is correct (all tutorials register)"""
    def test_row_for_each_tutorial(self):
        rows = TutorialsView.generate_tutorials(TutorialsView.__new__(
            TutorialsView))
        self.assertEqual(len(rows), len(all_tutorials()))
        self.assertEqual(rows[0].id, {'type': ROW, 'index': 0})


if __name__ == '__main__':
    unittest.main()
