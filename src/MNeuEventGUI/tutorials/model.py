"""
Data structures for app tutorials.

The tutorials themselves are in `tutorial_data`.

A tutorial is a list of `TutorialStep`s,
which are each a component and help text.
"""
from dataclasses import dataclass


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
    needs_data: bool
        If True (the default), the tutorial can only be started
        once data has been loaded.
    """
    name: str
    blurb: str
    steps: list[TutorialStep]
    needs_data: bool = True
