from dash import Input, Output, State, callback, html

from MNeuEventGUI.batch.presenter import ACTIVE
from MNeuEventGUI.log.selector.view import MODAL, SELECTED
from MNeuEventGUI.table.view import ADD, TableView


class LogView(TableView):
    """
    A class for the view of the sample log filter
    widget. This follows the MVP pattern.
    """
    def generate(self, presenter):
        """
        Creates the filter widget's GUI, which is the
        table and the pop up for choosing a sample log.
        :returns: the layout of the widget's GUI.
        """
        return html.Div([presenter.selector.layout,
                         super().generate(presenter)])

    def set_callbacks(self, presenter):
        """
        Sets the callbacks for the GUI.
        Has an additional callback for adding or
        updating a filter when a sample log is chosen
        in the pop up.
        :param presenter: the presenter object
        """
        super().set_callbacks(presenter)

        table = presenter.component_id()
        callback(Output(table, 'rowData', allow_duplicate=True),
                 Input(presenter.selector.component_id(SELECTED), 'data'),
                 State(ACTIVE, 'value'),
                 prevent_initial_call=True)(presenter.log_selected)

    def set_add_callback(self, presenter):
        """
        This sets the add callback, it needs to be
        different to the TableView version as we want
        to have the pop up appear and not just add a row.
        :param presenter: the presenter object
        """
        callback(Output(presenter.selector.component_id(MODAL), 'is_open',
                        allow_duplicate=True),
                 Input(presenter.component_id(ADD), 'n_clicks'),
                 prevent_initial_call=True)(presenter.add)

    def set_btn_callback(self, presenter):
        """
        This sets the response of any button being pressed in the
        table. This needs to be different because we have 2 buttons
        in the sample log table (delete and to create the pop up)
        :param presenter: the presenter object
        """
        table = presenter.component_id()
        callback([Output(table, "rowData", allow_duplicate=True),
                  Output(presenter.selector.component_id(MODAL), 'is_open',
                         allow_duplicate=True)],
                 Input(table, "cellRendererData"),
                 [State(table, 'virtualRowData'),
                  State(ACTIVE, 'value')],
                 prevent_initial_call=True)(presenter.btn_pressed)
