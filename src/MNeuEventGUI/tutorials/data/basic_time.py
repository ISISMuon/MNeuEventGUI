"""Tutorial: adding a time filter."""
from MNeuEventGUI.filters.view import FILTER_ACCORDION, TIME_ITEM
from MNeuEventGUI.table.view import ADD
from MNeuEventGUI.time.presenter import TIME_TABLE
from MNeuEventGUI.tutorials.model import Tutorial, TutorialStep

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
