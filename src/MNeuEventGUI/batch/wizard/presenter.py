"""
The presenter for the sweep wizard.
"""
from itertools import count

from MNeuEventGUI.batch.wizard.model import Sweep, SweepTypes, SweepWizardModel
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.utils.errors import GUIError

sweep_count = count()


class SweepWizardPresenter(PresenterTemplate):
    """
    Holds and modifies the data for the sweep wizard.
    """

    def __init__(self):
        self.data = None
        self.model = SweepWizardModel

    def set_data(self, data):
        """
        Set the underlying BatchData object.
        :param data: The BatchData object.
        """
        self.data = data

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

    def add_time_axis(self):
        """
        Add a time sweep dict to the model.
        """
        # the view uses `time_data is not None`
        # as 'the user wants to filter over time'
        self.model.time_data = {}

    def add_time_sweep(self, sweep_type: SweepTypes):
        """
        Add a time sweep to the model.
        :param sweep_type: The type of sweep (linspace, geomspace or range).
        """
        times = self.data.dataset.get_frame_times()
        min_time = times[0]
        max_time = times[-1]

        # create sensible default
        # ideally the default should show the user
        # intuitively how the sweep works
        if sweep_type is SweepTypes.RANGE:
            spacing = (max_time - min_time) // 5
        else:
            spacing = 5

        self.model.time_data[f"Sweep {next(sweep_count)}"] = (
            Sweep(
                sweep_type=sweep_type,
                start=min_time,
                end=max_time,
                spacing=spacing
                )
            )

    def rename_time_sweep(
        self,
        old_name: str,
        new_name: str
        ):
        """
        Rename an existing time sweep.
        :param old_name: The old name of the sweep.
        :param new_name: The new name of the sweep.
        """
        self.model.time_data[new_name] = self.model.time_data[old_name]
        del self.model.time_data[old_name]

    def edit_time_sweep(
        self,
        name: str,
        start: float,
        end: float,
        spacing: float
        ):
        """
        Edit an existing time sweep.
        :param name: The name of the time sweep to edit.
        :param start: The start of the time sweep.
        :param end: The end of the time sweep.
        :param spacing: The spacing of the time sweep (num or step)
        """
        sweep = self.model.time_data[name]
        sweep.start = start
        sweep.end = end
        sweep.spacing = spacing

    def get_log_sweeps(self):
        """
        Get the log sweep data.
        """
        return self.model.log_data

    def add_log_axis(self, sample_log: str):
        """
        Add a sample log sweep dict to the model.
        :param sample_log: The sample log to filter over.
        """
        if self.model.log_data is None:
            self.model.log_data = {}

        self.model.log_data[sample_log] = {}

    def add_log_sweep(self, sample_log: str, sweep_type: SweepTypes):
        """
        Add a sweep to a sample log.
        :param sample_log: The sample log to filter over.
        :param sweep_type: The type of sweep (linspace, geomspace or range).
        """
        try:
            log_data = self.data.dataset.get_sample_log(sample_log)
        except RuntimeError as err:
            # the user picks the sample log from the sample logs modal,
            # so this should never happen unless there is a developer error
            raise GUIError(f"Failed to load sample log {sample_log}.") from err

        values = log_data['value']
        min_value = values.min()
        max_value = values.max()

        # create sensible default
        # ideally the default should show the user
        # intuitively how the sweep works
        if sweep_type is SweepTypes.RANGE:
            spacing = (max_value - min_value) // 5
        else:
            spacing = 5

        self.model.log_data[sample_log][f"Sweep {next(sweep_count)}"] = (
            Sweep(
                sweep_type=sweep_type,
                start=min_value,
                end=max_value,
                spacing=spacing
                )
            )

    def rename_log_sweep(
        self,
        old_name: str,
        new_name: str
        ):
        """
        Rename an existing sample log sweep.
        :param old_name: The old name of the sweep.
        :param new_name: The new name of the sweep.
        """
        self.model.log_data[new_name] = self.model.log_data[old_name]
        del self.model.log_data[old_name]

    def edit_log_sweep(
        self,
        name: str,
        start: float,
        end: float,
        spacing: float
        ):
        """
        Edit an existing sample log sweep.
        :param name: The name of the sample log sweep to edit.
        :param start: The start of the sweep.
        :param end: The end of the sweep.
        :param spacing: The spacing of the sweep (num or step)
        """
        sweep = self.model.log_data[name]
        sweep.start = start
        sweep.end = end
        sweep.spacing = spacing

