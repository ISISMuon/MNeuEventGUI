"""
The registry of existing app tutorials.

The namespace of this file is used as a tutorial registry.

A tutorial is a list of `TutorialStep`s,
which are each a component and help text.
"""
from dataclasses import dataclass

from MNeuEventGUI.filters.view import FILTER_ACCORDION, TIME_ITEM
from MNeuEventGUI.table.view import ADD
from MNeuEventGUI.time.presenter import TIME_TABLE

__all__ = ["basic_time"]

@dataclass
class TutorialStep:
    """
    A step of an in-app tutorial.

    Attributes
    ----------
    component: str
        The component at which the popover points.
    text: str
        The text displayed in the popover.
    advance_on: tuple[str, str] | tuple[str, str, object] | None
        The component ID and a property which moves the tutorial on
        to the next step when it becomes True or equivalent.
        An optional third item a more specific value it must change to.
    required: bool
        If True, Next is disabled until `advance_on` has happened.
    """
    component: str
    text: str
    advance_on: tuple[str, str] | tuple[str, str, object] | None = None
    required: bool = False

@dataclass
class Tutorial:
    """
    An in-app tutorial.

    Attributes
    ----------
    name: str
        The name of the tutorial.
    blurb: str
        A short blurb for the tutorial.
    steps: list[TutorialStep]
        The steps of the tutorial.
    """
    name: str
    blurb: str
    steps: list[TutorialStep]

basic_time = Tutorial(
    name="Add a time filter",
    blurb="This tutorial will show you how to add a time filter to your data.",
    steps=[
        TutorialStep(
            component=TIME_ITEM,
            text="The time filters are located in the Time Filters tab. "
            "Click it to open it.",
            advance_on=(FILTER_ACCORDION, 'active_item', TIME_ITEM),
            required=True
            ),
        TutorialStep(
            component=TIME_TABLE + ADD,
            text="To add a time filter, press the Add button in the tab.",
            advance_on=(TIME_TABLE + ADD, 'n_clicks'),
            required=True
            ),
        TutorialStep(
            component=TIME_TABLE,
            text="You can then edit the parameters of your new filter "
            "in the table."
            ),
        TutorialStep(
            component='calc_btn',
            text="Finally, to see the number of events in your filtered data, "
            "hit Calculate.",
            advance_on=('calc_btn', 'n_clicks')
            )
        ]
        )


def all_tutorials():
    """
    :returns: the list of registered tutorials, in registry order.
    """
    return [globals()[name] for name in __all__]
