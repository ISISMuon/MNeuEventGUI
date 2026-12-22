"""
The registry of existing app tutorials.

The namespace of this file is used as a tutorial registry.

A tutorial is a list of `TutorialStep`s,
which are each a component and help text.
"""
from dataclasses import dataclass

from MNeuEventGUI.filters.view import TIME_ITEM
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
    """
    component: str
    text: str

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
            text="The time filters are located in the Time Filters tab."
            ),
        TutorialStep(
            component=TIME_TABLE + ADD,
            text="To add a time filter, press the Add button in the tab."
            ),
        TutorialStep(
            component=TIME_TABLE,
            text="You can then edit the parameters of your new filter "
            "in the table."
            ),
        TutorialStep(
            component='calc_btn',
            text="Finally, to see the number of events in your filtered data, "
            "hit Calculate."
            )
        ]
        )
