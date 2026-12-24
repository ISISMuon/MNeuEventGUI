from MNeuEventLib import BatchData

from MNeuEventGUI.load_bar.view import LoadBarView
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.tutorials.presenter import TutorialsPresenter


def file_loaded(name):
    """
    :param name: the name on the load bar
    :returns: if a file is loaded. There is none if the
    file browser was cancelled ('None') or if a load failed
    """
    return bool(name) and 'None' not in name


class LoadBarPresenter(PresenterTemplate):
    """
    Class for the load bar's presenter.
    This follows the MVP pattern.
    The model is MNeuEventLib's BatchData class.
    """
    def __init__(self):
        """
        Creates a load bar presenter
        """
        self.tutorials = TutorialsPresenter()
        self._view = LoadBarView(self)
        self._data = None
        self.name = ''
        self._load_btn_press = 0
        self._load_filter_press = 0

    @property
    def file(self):
        """
        Gets the name of the current file
        :returns: the value for current file
        """
        return self.name

    def set_file(self, name):
        """
        A method to update the name
        of the current file
        """
        self.name = name

    def load_nxs(self, name, num_batches):
        """
        Reads a muon event nexus file
        and creates a BatchData object
        :param name: the name of the file
        :param num_batches: the number of batches
        """
        self._data = BatchData(name, 64, num_batches)

    @property
    def get_data(self):
        """
        :returns: the loaded BatchData object.
        """
        return self._data
