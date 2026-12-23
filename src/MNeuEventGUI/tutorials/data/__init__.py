"""
The registry of existing app tutorials.

Each tutorial lives in its own module in this package;
they are collected here, in the order they are listed in `__all__`.

To create a new tutorial, create a file
with a Tutorial object defining the tutorial.
Then import it into this file and add it to `__all__`.
"""
from MNeuEventGUI.tutorials.data.basic_time import basic_time
from MNeuEventGUI.tutorials.data.batch_processing import (
    batch_processing,
)
from MNeuEventGUI.tutorials.data.guided_tour import guided_tour

# we disable RUF022 (__all__ in alphabetical order)
# as the tutorials are presented in the GUI in the order
# they are listed here
__all__ = ["guided_tour",  # noqa: RUF022
           "basic_time",
           "batch_processing"]


def all_tutorials():
    """
    :returns: the list of registered tutorials, in registry order.
    """
    return [globals()[name] for name in __all__]
