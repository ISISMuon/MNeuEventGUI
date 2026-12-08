import numpy as np
from dash.exceptions import PreventUpdate

from MNeuEventGUI.log.selector.presenter import SampleLogSelectorPresenter
from MNeuEventGUI.log.view import LogView
from MNeuEventGUI.table.column import (
    ButtonColumn,
    DropDownColumn,
    NumericColumn,
    TableColumns,
    TableGroup,
    TextColumn,
)
from MNeuEventGUI.table.presenter import TablePresenter

LOG_TABLE = 'log-table'


class LogPresenter(TablePresenter):
    """
    A class for the view of the sample log filter
    widget. This follows the MVP
    pattern.
    """
    FILTER_KEY = 'sample_log_filters'

    def __init__(self):
        """
        This creates the presenter object for the
        widget.
        """

        # the pop up for choosing a sample log (any sample
        # log can be chosen, even if it is already filtered on)
        self.selector = SampleLogSelectorPresenter(LOG_TABLE + '-selector')
        # a handle to the data object
        self.data = None
        # the name of the filter whose sample log is being
        # replaced, or None if a filter is being added
        self._replace = None

        # create table
        name = TextColumn('Name_' + LOG_TABLE, 'Name')

        log = ButtonColumn('change_btn_' + LOG_TABLE, '')
        log.set_icon(icon='bi bi-graph-up me-2', class_name='btn btn-primary')

        sample = TextColumn('sample_' + LOG_TABLE, 'selected')
        sample.set_uneditable()

        filter_selector = DropDownColumn('filter_' + LOG_TABLE, 'Filter type')
        """
        we need an extra magic col as we cannot get the value from the
        dropdown in conditional formatting
        """
        magic = TextColumn('magic', '')
        magic.hide()

        filter_start = NumericColumn('y0_' + LOG_TABLE, 'Keep data from')
        filter_end = NumericColumn('yN_' + LOG_TABLE, 'Keep data to')

        filter_start.set_condition({"styleConditions": [
            {"condition": "params.data.magic == 'below'",
             "style": {"backgroundColor": "black"}},
            ],
            "defaultStyle": {"backgroundColor": "white"}
                 })

        filter_end.set_condition({"styleConditions": [
            {"condition": "params.data.magic == 'above'",
             "style": {"backgroundColor": "black"}},
            ],
            "defaultStyle": {"backgroundColor": "white"}
                 })

        # want the min and max y values in the row data to make it easier.
        y_min = NumericColumn('y_min_' + LOG_TABLE, 'y min')
        y_min.hide()
        y_max = NumericColumn('y_max_' + LOG_TABLE, 'y max')
        y_max.hide()
        cols = TableColumns([TableGroup([name]),
                             TableGroup([log, sample], 'Sample logs'),
                             TableGroup([filter_selector,
                                         filter_start,
                                         filter_end,
                                         magic,
                                         y_min,
                                         y_max],
                                        'Filter Details')],
                            inc_delete_row=True,
                            btn_ID=LOG_TABLE)

        super().__init__(LOG_TABLE,
                         cols,
                         name.ID)

    def _set_view(self):
        """
        Overwrite the view to give a time table view
        :returns: the log table view
        """
        return LogView(self)

    @property
    def data(self):
        """
        :returns: the data object
        """
        return self._data

    @data.setter
    def data(self, data):
        """
        Sets the data object, for the table and the pop up.
        :param data: the data object
        """
        self._data = data
        self.selector.set_data(data)

    def set_data(self, data):
        """
        Set the data object.
        :param data: the data object
        """
        self.data = data

    def validate_row(self, change, data, batch):
        """
        This checks if the new row values are valid.
        It will also keep the 'magic' column in sync
        with the dropdown selection.
        :param change: a dict of information on the
        changed row
        :param data: the data from the sample log
        filter table.
        :param batch: the index of the active batch
        :returns: the updated sample log table
        :raises GUIError: if the new value is not valid
        """
        changed = change[0]
        col_name = changed['colId']
        row = changed['data']

        msg = ''
        new_value = row[col_name]

        f_type = row['magic']
        y_min = row['y_min_' + LOG_TABLE]
        y_max = row['y_max_' + LOG_TABLE]

        if col_name == 'y0_' + LOG_TABLE:
            if new_value < y_min:
                # check its within data range, above min
                msg = (f'The new filter value {new_value} '
                       f'is below the lowest y value '
                       f'{row["y_min_" + LOG_TABLE]} for the data.')
                new_value = changed['oldValue']
            elif new_value > y_max:
                # check its within data range, above max
                msg = (f'The new filter value {new_value} '
                       f'is above the max y value '
                       f'{y_max}')
                new_value = changed['oldValue']

            elif f_type == 'above':
                # check if need to update yN
                if new_value < y_max and new_value > row['yN_' + LOG_TABLE]:
                    # only update if it would cause start > end
                    data[changed['rowIndex']]['yN_' + LOG_TABLE] = y_max

            elif new_value > row['yN_' + LOG_TABLE] and f_type == 'between':
                # check its below the max filter value if between
                msg = (f'The new filter value {new_value} '
                       f'is above the upper filter value '
                       f'{row["yN_" + LOG_TABLE]}.')
                new_value = changed['oldValue']

            elif f_type == 'below' and new_value != y_min:
                # silently fix the value if not used
                new_value = changed['oldValue']

        elif col_name == 'yN_' + LOG_TABLE:
            if new_value > y_max:
                # check its within data range
                msg = (f'The new filter value {new_value} '
                       f'is above the largest y value '
                       f'{row["y_max_" + LOG_TABLE]} for the data.')
                new_value = changed['oldValue']

            elif f_type == 'below':
                if new_value > y_min and new_value < row['y0_' + LOG_TABLE]:
                    data[changed['rowIndex']]['y0_' + LOG_TABLE] = y_min
                elif new_value < y_min:
                    msg = (f'The new filter value {new_value} '
                           f'is below the minimum value '
                           f'{y_min}.')
                    new_value = changed['oldValue']

            elif new_value < row['y0_' + LOG_TABLE] and f_type == 'between':
                # check its above min filter value
                msg = (f'The new filter value {new_value} '
                       f'is below the lower filter value '
                       f'{row["y0_" + LOG_TABLE]}.')
                new_value = changed['oldValue']

            elif f_type == 'above' and new_value != y_max:
                new_value = changed['oldValue']

        elif col_name == 'filter_' + LOG_TABLE:
            # update the filter type (for conditional formatting)
            new_value = change[0]['data']['filter_' + LOG_TABLE]
            col_name = 'magic'

        data[changed['rowIndex']][col_name] = new_value

        if msg:
            self.reject(data, msg, batch)
        return data

    def btn_pressed(self, info, data, batch):
        """
        It is not possible to differentiate between
        different buttons in the same table. So
        we use this method to identify which one was pressed
        and to do the correct response. The options are:
        - Open sample log pop up
        - delete row
        :param info: the information on the button pressed
        :param data: the data from the table
        :param batch: the index of the active batch
        :returns: the updated data and if to open the sample log pop up
        """
        if 'change_btn_' + LOG_TABLE == info['colId']:
            row = data[info['rowIndex']]
            self._replace = row[self.name_col]
            return data, self.selector.open(row['sample_' + LOG_TABLE])
        else:
            return self.delete_row(info, data, batch), False

    def default_log(self):
        """
        :returns: the name of the sample log to use
        when none has been chosen
        """
        return self.selector.default_log()

    def log_selected(self, log, batch):
        """
        Adds or updates a filter when a sample log is chosen
        in the pop up. If the pop up was opened from a row's
        button, that row's filter is changed to the sample
        log, otherwise a new filter is added. Either way, the
        filter keeps all of the data in the sample log.
        :param log: the name of the chosen sample log
        :param batch: the index of the active batch
        :returns: the updated sample log table data
        """
        if not log:
            raise PreventUpdate

        log_data = self.data.dataset.get_sample_log(log)
        min_value = np.min(log_data['value'])
        max_value = np.max(log_data['value'])

        if self._replace is not None:
            # replace/update row (i.e. graph button pressed)
            self.data.edit_log_filter(batch,
                                      self._replace,
                                      log,
                                      min_value,
                                      max_value)
            self._replace = None
        else:
            # new row (i.e. from add button)
            self.data.add_log_filter(batch,
                                     self.new_filter_name(batch),
                                     log,
                                     min_value,
                                     max_value)
        return self.load(self.batch_filters(batch))

    def add(self, n):
        """
        Opens the pop up for choosing the sample log
        of a new filter.
        :param n: the number of clicks of the add button
        :returns: if the pop up should be opened (always yes)
        """
        self._replace = None
        return self.selector.open()

    def delete_row(self, info: dict, data: dict, batch):
        """
        Remove a row from the table.
        :param info: Dash information about the deleted row.
        :param data: The row data.
        :param batch: the index of the active batch
        """
        row = info["rowIndex"]
        name = data[row]['Name_' + LOG_TABLE]
        self.data.remove_log_filter(batch, name)
        return self.load(self.batch_filters(batch))

    def edit_row(self, info, data, batch):
        """
        Edit a row in the table.
        :param info: dict of information about deleted row
        :param data: the table data (list of rows)
        :param batch: the index of the active batch
        :returns: Updated table values
        """
        row = info[0]["rowIndex"]
        row_name = data[row]["Name_" + self.ID]

        # contrary to the Dash docs, the new value is "value" not "newValue"
        new_data = info[0]["data"]
        new_name = new_data["Name_" + self.ID]
        new_min, new_max = self.handle_range(
            new_data["y0_" + self.ID],
            new_data["yN_" + self.ID]
                )

        if new_name == row_name:
            self.data.edit_log_filter(batch, row_name,
                                      new_data["sample_" + self.ID],
                                      new_min,
                                      new_max)
        else:
            # filters cannot be renamed, so replace it
            self.data.remove_log_filter(batch, row_name)
            self.data.add_log_filter(batch, new_name,
                                     new_data["sample_" + self.ID],
                                     new_min,
                                     new_max)

        return self.load(self.batch_filters(batch))

    def load(self, filters: list[dict]):
        """
        A method to load filters from a json file
        If the filter values are outside of the data
        range, they will be updated to be within the
        range of possible y values.
        :param filters: the list of filters.
        :returns: a list of the row details
        for the log table (exluding the remove button),
        """
        data = []
        for name, values in filters.items():
            log = values["log"]
            predicate = values["predicate"]
            if "Range" not in predicate:
                raise ValueError(f"Log filter '{name}' has an unsupported "
                                 f"predicate {predicate}; only Range "
                                 "predicates are supported.")
            start = predicate["Range"]["lower"]
            end = predicate["Range"]["upper"]

            log_data = self.data.dataset.get_sample_log(log)
            y = log_data["value"]

            y_min = np.min(y)
            y_max = np.max(y)
            y_0 = y_min
            y_N = y_max
            if start is None:
                load_filter = 'below'
                if y_min < end < y_max:
                    y_N = end

            elif end is None:
                load_filter = 'above'
                if start > y_min:
                    y_0 = start

            else:
                load_filter = 'between'
                y_0 = start
                y_N = end
            data.append({self.name_col: name,
                         'sample_log-table': log,
                         'filter_' + LOG_TABLE: load_filter,
                         'y0_' + LOG_TABLE: y_0,
                         'yN_' + LOG_TABLE: y_N,
                         'magic': load_filter,
                         'y_min_' + LOG_TABLE: y_min,
                         'y_max_' + LOG_TABLE: y_max})

        return data
