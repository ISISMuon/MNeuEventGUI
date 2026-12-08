"""
Batches (filter sets) share one set of filter widgets. The widgets
show the active batch, which is the value of the ACTIVE dropdown
(the index of the batch in the data). Callbacks that change a batch
take State(ACTIVE, 'value') to know which batch to change. When the
active batch changes, or a batch is added or removed (which changes
NUM_BATCHES), the widgets are refilled from the data.

Each batch has a name, which is its label in the data, and a colour,
which is kept by the BatchPresenter. Both stay with
the batch when other batches are added or removed. Batches without a
label (e.g. from a newly loaded file) are given a default name; the
sweep wizard labels its batches with a description of their filters.
When the names or colours change without the number of batches
changing (a batch is edited, or a new file is loaded), EDITED changes
so the dropdown and the plot are redrawn.
"""
import os
from itertools import count

from dash import no_update
from plotly.colors import qualitative

from MNeuEventGUI.batch.view import BatchView
from MNeuEventGUI.batch.wizard.model import CombineTypes
from MNeuEventGUI.batch.wizard.presenter import (
    SweepWizardPresenter,
    viridis_colours,
)
from MNeuEventGUI.presenter_template import PresenterTemplate
from MNeuEventGUI.utils.errors import GUIError

# the prefix for the IDs of the batch bar's components
BATCH_ID = 'batch-'
# the ID of the dropdown for choosing the active batch.
# Its value is the index of the active batch.
ACTIVE = BATCH_ID + 'select'
# the ID of the store for the number of batches
NUM_BATCHES = BATCH_ID + 'count'
# the ID of the store that changes when the batches' names or
# colours change
EDITED = BATCH_ID + 'edited'

# the number of batches (filter sets) the GUI starts with
INITIAL_BATCHES = 1

# the default colours for the batches, these are reused if there
# are more batches than colours. They are in lower case, like the
# colour picker's, so that colours can be compared directly.
BATCH_COLOURS = [colour.lower() for colour in qualitative.Plotly]

# the default name of a batch, numbered by a counter that only goes
# up (so names are not reused when a batch is removed)
DEFAULT_NAME = 'Subrun {}'


def default_colour(number):
    """
    Gets the default colour for a new batch.
    :param number: the batch's number from the counter
    (see DEFAULT_NAME)
    :returns: the colour
    """
    return BATCH_COLOURS[number % len(BATCH_COLOURS)]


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
    adding, removing and editing batches. This follows the
    MVP pattern.
    """
    ID = BATCH_ID
    # the colours of the swatches in the pop up for editing a batch
    SWATCH_COLOURS = BATCH_COLOURS

    def __init__(self, filters, num_batches=INITIAL_BATCHES,
                 replace_data=None):
        """
        This creates the presenter object for the
        widget.
        :param filters: the FilterPresenter, which keeps
        the GUI state of each batch
        :param num_batches: the number of batches to start with
        :param replace_data: a function that gives the GUI a new
        BatchData object (e.g. one made by the sweep wizard)
        """
        self._data = None
        self._filters = filters
        self.num_batches = num_batches
        self._replace_data = replace_data
        # the colour of each batch (none until there is data)
        self._colours = []
        # the counter for the names and colours of new batches
        self._next_number = 0
        # the values for the EDITED store
        self._edits = count(1)
        # the sweep wizard makes the batches from sweeps over
        # time and sample logs, replacing the existing filters
        self.wizard = SweepWizardPresenter(filters.has_filters,
                                           lambda: self._data)
        self._view = BatchView(self)

    def set_data(self, data):
        """
        Set the underlying model data. This is new data, so
        the batches are given new colours, and those without
        a label are given a default name.
        :param data: the BatchData object
        """
        self._data = data
        self.num_batches = len(self._data)
        self._colours = []
        self._next_number = 0
        for index, label in enumerate(data.labels):
            self._add_name(index, label)

    def clear(self):
        """
        Clears the stored data when a bad file is
        loaded.
        """
        self._data = None
        self.num_batches = INITIAL_BATCHES
        self._colours = []
        self.wizard.reset()

    def edited(self):
        """
        :returns: a new value for the EDITED store, so that
        the dropdown and the plot are redrawn
        """
        return next(self._edits)

    def _name_taken(self, name, ignore=None):
        """
        :param name: a batch name
        :param ignore: the index of a batch to leave out
        (the one being renamed)
        :returns: if another batch has the name (ignoring case)
        """
        return any(label is not None and label.lower() == name.lower()
                   for index, label in enumerate(self._data.labels)
                   if index != ignore)

    def _add_name(self, index, label=None):
        """
        Gives a new batch the next default colour and, if it
        has no label, the next free default name.
        :param index: the index of the batch
        :param label: the batch's label in the data (if any)
        """
        if label is None:
            while self._name_taken(
                    label := DEFAULT_NAME.format(self._next_number)):
                self._next_number += 1
            self._data.set_label(index, label)
        self._colours.append(default_colour(self._next_number))
        self._next_number += 1

    def label(self, index):
        """
        :param index: the index of a batch
        :returns: the batch's name
        """
        return self._data.labels[index]

    def colour(self, index):
        """
        :param index: the index of a batch
        :returns: the batch's colour
        """
        return self._colours[index]

    def labels(self):
        """
        :returns: the name of each batch (none until
        there is data, as the names are kept in it)
        """
        # the data builds the list of labels each time it is asked
        return self._data.labels if self._data is not None else []

    def batch_options(self):
        """
        :returns: the options for the dropdown for
        choosing the batch (one for each batch). Until
        there is data, the batches have their default
        names and colours, so that the dropdown keeps
        its value (it clears a value with no option)
        """
        defaults = range(self.num_batches)
        names = self.labels() or map(DEFAULT_NAME.format, defaults)
        colours = self._colours or map(default_colour, defaults)
        # the labels are components, so the dropdown searches
        # the 'search' key instead of the label
        return [{'label': BatchView.batch_option(colour, name),
                 'value': index,
                 'search': name}
                for index, (name, colour) in enumerate(zip(names, colours))]

    def batch_controls(self, num_batches=None, edited=None):
        """
        Gets the state of the controls for choosing the batch.
        :param num_batches: the number of batches (only used
        so this is updated when a batch is added or removed)
        :param edited: the EDITED store (only used so this is
        updated when the batches' names change)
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
        and makes it the active one. It is given
        the next default name and colour.
        :param n_clicks: the number of clicks of the add button
        :returns: the index of the active batch and
        the number of batches
        """
        self._filters.add_batch()
        self.num_batches += 1
        if self._data is not None:
            self._data.add_batch()
            self._add_name(self.num_batches - 1)
        return self.num_batches - 1, self.num_batches

    def remove_batch(self, n_clicks, active):
        """
        Removes the active batch. The later batches move
        down by one, keeping their names and colours. The
        next batch (or the previous one, if it was the last)
        becomes active.
        :param n_clicks: the number of clicks of the remove button
        :param active: the index of the batch to remove
        :returns: the index of the active batch and
        the number of batches
        :raises GUIError: if it is the only batch
        """
        if self.num_batches == 1:
            raise GUIError('The only batch cannot be removed.')
        if self._data is not None:
            del self._colours[active]
            self._data.remove_batch(active)
        self._filters.remove_batch(active)
        self.num_batches -= 1
        return min(active, self.num_batches - 1), self.num_batches

    def open_editor(self, n_clicks, active):
        """
        Opens the pop up for editing the active batch,
        filled in with its name and colour.
        :param n_clicks: the number of clicks of the edit button
        :param active: the index of the active batch
        :returns: if the pop up is open, the name, the colour
        and the error message (none)
        """
        if self._data is None:
            raise GUIError('Please load a file before editing a batch.')
        return True, self.label(active), self.colour(active), ''

    def swatch_styles(self, colour):
        """
        :param colour: the colour in the colour picker
        :returns: the style of each swatch, with the
        one for the picked colour marked
        """
        return [BatchView.swatch_button_style(swatch, swatch == colour)
                for swatch in self.SWATCH_COLOURS]

    def save_edit(self, n_clicks, n_submit, active, name, colour):
        """
        Renames and recolours the active batch, from the pop
        up for editing it. If the name cannot be used, the pop
        up stays open, showing why.
        :param n_clicks: the number of clicks of the save button
        :param n_submit: the number of times enter has been
        pressed in the name box
        :param active: the index of the active batch
        :param name: the new name (spaces around it are removed)
        :param colour: the new colour
        :returns: if the pop up is open, the error message
        and the EDITED store (which is only changed if the
        batch is)
        """
        name = (name or '').strip()
        old_name = self.label(active)
        if name == old_name and colour == self._colours[active]:
            return False, '', no_update
        if not name:
            return True, 'The name cannot be empty.', no_update
        if self._name_taken(name, ignore=active):
            return (True, f'There is already a batch called {name}.',
                    no_update)
        try:
            self._data.set_label(active, name)
        except Exception as error:
            # e.g. a name that the data reserves
            return True, str(error), no_update
        self._colours[active] = colour
        return False, '', self.edited()

    def set_sweeps(self, apply, combine, active):
        """
        Replaces the batches with the ones made by the sweep
        wizard. Each new batch keeps the amplitude filter and
        histogram settings of the active batch, and has an
        include time filter type. The new batches are coloured
        from evenly spaced points along the Viridis colour scale,
        in order (see viridis_colours).
        :param apply: the store that asks for the sweeps to be
        applied (unused)
        :param combine: how the wizard's axes are combined
        :param active: the index of the active batch
        :returns: the index of the active batch (the first), the
        number of batches, and that the wizard is closed
        :raises GUIError: if there is no data, or the sweeps
        cannot be made
        """
        if self._data is None:
            raise GUIError('Please load a file before setting sweeps.')
        sweeps = self.wizard.get_sweep_batch_data(CombineTypes(combine))

        # the sweeps have no dataset, so they are combined with
        # a single batch of the loaded data, which has had its
        # filters removed (but keeps the rest of its settings)
        template = self._data
        for index in reversed(range(len(template))):
            if index != active:
                template.remove_batch(index)
        filters = template._dict(0)
        for name in filters['time_filters']:
            template.remove_time_filter(0, name)
        for name in filters['sample_log_filters']:
            template.remove_log_filter(0, name)
        template.set_time_type(0, 'include')

        data = template.combinations(sweeps)
        # combining resets the histogram settings. The data
        # stores whole ns, the GUI uses microseconds
        hist = filters['hist_settings']
        data.set_histogram_settings('all', hist['min_time'] / 1e3,
                                    hist['max_time'] / 1e3,
                                    hist['n_bins'])
        self.wizard.label_batches(data)

        self._replace_data(data)
        self._colours = viridis_colours(len(data))
        return 0, self.num_batches, False, False
