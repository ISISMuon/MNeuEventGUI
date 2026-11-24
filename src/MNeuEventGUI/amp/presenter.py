import numpy as np

from MNeuEventGUI.amp.view import AmplitudeView
from MNeuEventGUI.plot_area.presenter import PlotAreaPresenter
from MNeuEventGUI.table.presenter import PresenterTemplate

BASELINE = 18446744073709551615

class AmpPresenter(PresenterTemplate):
    """
    A class for the presenter of the Amplitude
    filter widget. This follows the MVP
    pattern.
    """
    def __init__(self):
        """
        This creates the presenter object for the
        widget.
        """
        # create a plot area
        self._plot = PlotAreaPresenter('amp')
        self._view = AmplitudeView(self)
        self.data = None

    def load(self, data: dict):
        """
        Loads the amplitude data from
        a PeakProperty object.
        :param data: the PeakProperty object.
        :returns: the amplitude filter details
        """
        return data.get(str(BASELINE), 0)

    def set_data(self, data):
        """
        Set the muon data
        """
        self.data = data

    def edit_baseline(self, value, batch):
        """
        Set the amplitude baseline, if it is
        different to the batch's current one.
        :param value: the new amplitude baseline
        :param batch: the index of the active batch
        :returns: if the baseline was changed
        """
        if self.data is None or value is None or value == '':
            return False

        value = float(value)
        if value == self.load(self.data._dict(batch)['amplitudes']):
            return False
        self.data.set_amps_baseline(batch, value)
        return True

    def plot(self, data):
        """
        Creates a plot of the amplitude height and counts.
        :param data: the Data object, with an amlitude filter
        :returns: the graph object for histogram
        """
        hist, max_h = data.dataset.get_ampl_histogram()
        bins = np.linspace(0, max_h, len(hist)+1)
        return self._plot.plot(['Counts'],
                               [(bins[:-1] + bins[1:])/2.],
                               [hist],
                               'Amplitude')
