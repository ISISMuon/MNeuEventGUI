"""Tutorial: a guided tour of MNeuEventGUI."""
from MNeuEventGUI.control_pane.view import CONTROLS, MAIN_PLOT
from MNeuEventGUI.filters.view import CALC_BUTTON
from MNeuEventGUI.load_bar.view import FILE_NAME
from MNeuEventGUI.tutorials.model import Tutorial, TutorialStep

guided_tour = Tutorial(
    name="A Guided Tour of MNeuEventGUI",
    blurb="New to MNeuEventGUI? Start here! We will take a tour of "
    "the components of the software.",
    needs_data=False,
    steps=[
        TutorialStep(
            component='tutorials',
            text="Welcome to MNeuEventGUI! This software will allow you "
            "to filter and histogram NeXus event data files. "
            "The main way to learn more about the software "
            "is via the tutorials, "
            "accessible via the Tutorials button."
            ),
        TutorialStep(
            component=FILE_NAME,
            text="To load in a NeXus event file, use the Load button.",
            advance_on=(FILE_NAME, 'children'),
            required=True
            ),
        TutorialStep(
            component=MAIN_PLOT,
            text="The main plot area shows the sample logs "
            "that are currently being filtered over, or just shows "
            "the temperature log if no sample logs are being filtered."
            ),
        TutorialStep(
            component=MAIN_PLOT,
            text="The areas of the plot which remain after filtering "
            "are highlighted."
            ),
        TutorialStep(
            component=CONTROLS,
            text="The control pane allows you to view "
            "and change the current filters."
            ),
        TutorialStep(
            component=CALC_BUTTON,
            text="The histograms can be calculated via the Calculate button. "
            "After a calculation, the number of events which "
            "remain after filtering are shown next to the button."
            ),
        TutorialStep(
            component='Save',
            text="The histograms can be saved to a NeXus file with 'Save'."
            ),
        TutorialStep(
            component='save_filters',
            text="And finally, your filters can be saved in JSON format "
            "with 'Save filters'."
            )
        ]
        )
