"""
The presenter for the sweep wizard.
"""
from MNeuEventGUI.batch.wizard.model import SweepWizardModel
from MNeuEventGUI.presenter_template import PresenterTemplate


class SweepWizardPresenter(PresenterTemplate):
    """
    Holds and modifies the data for the sweep wizard.
    """

    def __init__(self):
        self.model = SweepWizardModel

    def get_sweep_batch_data(self):
        """
        Get the filter data from the sweep wizard sweeps.
        """
        return self.model.to_batch_data()

    def get_time_sweeps(self):
        """
        Get the time sweep data.
        """
        return self.model.time_data

    def get_log_sweeps(self):
        """
        Get the log sweep data.
        """
        return self.model.log_data
