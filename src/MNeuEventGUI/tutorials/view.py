"""
The view component for the Tutorials modal and tutorial popovers.
"""
import dash_bootstrap_components as dbc

from MNeuEventGUI.view_template import ViewTemplate


class TutorialsView(ViewTemplate):
    """
    The tutorials view, including the modal.
    """

    def generate(self, presenter):
        return dbc.Modal(
            [dbc.ModalHeader(dbc.ModalTitle("Tutorials")),
             dbc.ModalFooter(
                 self.generate_tutorials()
                 )],
            id="tutorials_pop_up",
            is_open=False,
            )

    def generate_tutorials(self):
        """
        Generate the row for each tutorial.
        """
