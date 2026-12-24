from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.tutorials.view import TutorialsView


class TutorialsPresenter(PresenterTemplate):
    """
    The presenter class for the tutorials.
    """
    def __init__(self):
        """
        Create a tutorials presenter.
        """
        self._view = TutorialsView(self)
