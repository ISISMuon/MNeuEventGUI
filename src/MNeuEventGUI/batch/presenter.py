"""
Batches (filter sets) share one set of filter widgets. The widgets
show the active batch, which is the value of the ACTIVE dropdown
(the index of the batch in the data). Callbacks that change a batch
take State(ACTIVE, 'value') to know which batch to change. When the
active batch changes, or a batch is added or removed (which changes
NUM_BATCHES), the widgets are refilled from the data.
Loading a filter file replaces every batch, so it also sets
NUM_BATCHES.
"""
import os

from dash import no_update
from plotly.colors import qualitative

from MNeuEventGUI.batch.view import BatchView
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.utils.errors import GUIError

# the prefix for the IDs of the batch bar's components
BATCH_ID = 'batch-'
# the ID of the dropdown for choosing the active batch.
# Its value is the index of the active batch.
ACTIVE = BATCH_ID + 'select'
# the ID of the store for the number of batches
NUM_BATCHES = BATCH_ID + 'count'

# the number of batches (filter sets) the GUI starts with
INITIAL_BATCHES = 1

# the colours for the batches, these are reused if
# there are more batches than colours
BATCH_COLOURS = qualitative.Plotly


def batch_colour(batch):
    """
    Gets the colour for a batch.
    :param batch: the index of the batch
    :returns: the colour
    """
    return BATCH_COLOURS[batch % len(BATCH_COLOURS)]


def batch_label(batch):
    """
    Gets the label for a batch.
    :param batch: the index of the batch
    :returns: the label
    """
    return f'Batch {batch}'


def batch_file_names(file, num_batches):
    """
    Gets the names of the files that are saved for
    each batch, which have the batch index added
    before the extension (e.g. out.nxs becomes
    out_001.nxs, out_002.nxs, ...).
    :param file: the name of the file to save to
    :param num_batches: the number of batches
    :returns: the name of the file for each batch
    """
    stem, ext = os.path.splitext(file)
    return [f'{stem}_{(index+1):03d}{ext}' for index in range(num_batches)]


class BatchPresenter(PresenterTemplate):
    """
    A class for the presenter of the bar for choosing,
    adding and removing batches. This follows the
    MVP pattern.
    """
    ID = BATCH_ID

    def __init__(self, filters, num_batches=INITIAL_BATCHES):
        """
        This creates the presenter object for the
        widget.
        :param filters: the FilterPresenter, which keeps
        the GUI state of each batch
        :param num_batches: the number of batches to start with
        """
        self._data = None
        self._filters = filters
        self.num_batches = num_batches
        self._view = BatchView(self)

    def set_data(self, data):
        """
        Set the underlying model data.
        :param data: the BatchData object
        """
        self._data = data

    def clear(self):
        """
        Clears the stored data when a bad file is
        loaded.
        """
        self._data = None

    def batch_options(self):
        """
        :returns: the options for the dropdown for
        choosing the batch (one for each batch)
        """
        # the labels are components, so the dropdown searches
        # the 'search' key instead of the label
        return [{'label': BatchView.batch_option(batch_colour(index),
                                                 batch_label(index)),
                 'value': index,
                 'search': batch_label(index)}
                for index in range(self.num_batches)]

    def batch_controls(self, num_batches=None):
        """
        Gets the state of the controls for choosing the batch.
        :param num_batches: the number of batches (only used
        so this is updated when a batch is added or removed)
        :returns: the dropdown options and if the previous, next
        and remove buttons are disabled. The previous and next
        buttons wrap around, so are only disabled if there is
        one batch.
        """
        single = self.num_batches == 1
        return self.batch_options(), single, single, single

    def previous_batch(self, n_clicks, active):
        """
        Moves to the previous batch, wrapping
        around to the last batch from the first.
        :param n_clicks: the number of clicks of the previous button
        :param active: the index of the active batch
        :returns: the index of the new active batch
        """
        return (active - 1) % self.num_batches

    def next_batch(self, n_clicks, active):
        """
        Moves to the next batch, wrapping
        around to the first batch from the last.
        :param n_clicks: the number of clicks of the next button
        :param active: the index of the active batch
        :returns: the index of the new active batch
        """
        return (active + 1) % self.num_batches

    def add_batch(self, n_clicks=None):
        """
        Adds a batch, after the existing batches,
        and makes it the active one.
        :param n_clicks: the number of clicks of the add button
        :returns: the index of the active batch and
        the number of batches
        """
        if self._data is not None:
            self._data.add_batch()
        self._filters.add_batch()
        self.num_batches += 1
        return self.num_batches - 1, self.num_batches

    def remove_batch(self, n_clicks, active):
        """
        Removes the active batch. The later batches move
        down by one. The next batch (or the previous one,
        if it was the last) becomes active.
        :param n_clicks: the number of clicks of the remove button
        :param active: the index of the batch to remove
        :returns: the index of the active batch and
        the number of batches
        :raises GUIError: if it is the only batch
        """
        if self.num_batches == 1:
            raise GUIError('The only batch cannot be removed.')
        if self._data is not None:
            self._data.remove_batch(active)
        self._filters.remove_batch(active)
        self.num_batches -= 1
        return min(active, self.num_batches - 1), self.num_batches

    def load_filter_file(self, name, active):
        """
        Loads the filters for every batch from a file,
        which replaces the existing batches. The active
        batch stays the same if it is still in the file,
        otherwise the first batch becomes active.
        :param name: the name of the json file
        :param active: the index of the active batch
        :returns: the index of the active batch and
        the number of batches
        :raises GUIError: if the filter file cannot be read
        """
        if not name or name == 'None':
            # the file browser was cancelled
            return no_update, no_update
        self.num_batches = self._filters.load_filter_file(name)
        if active is None or active >= self.num_batches:
            active = 0
        return active, self.num_batches
