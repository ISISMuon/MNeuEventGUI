"""Tutorial: basic batch processing."""
from MNeuEventGUI.batch.view import ADD_SUBRUN, BATCH_DROPDOWN, NEXT_ARROW
from MNeuEventGUI.control_pane.view import MAIN_PLOT
from MNeuEventGUI.tutorials.model import Tutorial, TutorialStep

batch_processing = Tutorial(
    name="Basic batch processing",
    blurb="This tutorial will show you how to do basic batch processing. "
    "This will involve adding an additional subrun to your data "
    "and adding a filter to it.",
    steps=[
        TutorialStep(
            component=ADD_SUBRUN,
            text="Batch processing involves splitting data across multiple "
            "'subruns', which have their own filters. To add a subrun, click "
            "the 'add' button next to the batch dropdown.",
            advance_on=('add-subrun', 'n_clicks'),
            required=True
            ),
        TutorialStep(
            component=BATCH_DROPDOWN,
            text="You can view and search all subruns in the batch dropdown."
            ),
        TutorialStep(
            component=NEXT_ARROW,
            text="You can also move between batches via "
            "the Next and Previous arrows."
            ),
        TutorialStep(
            component=MAIN_PLOT,
            text="The different subruns are highlighted "
            "in different colours on the main plot. "
            "Try adding different filters and see how the different "
            "highlighted areas change."
            )
        ]
        )
