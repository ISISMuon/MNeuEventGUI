import dash_bootstrap_components as dbc
import dash_daq as daq
from dash import Input, Output, callback, dcc, html

from MNeuEventGUI.view_template import ViewTemplate

# the ID of the element naming the loaded file
FILE_NAME = 'file_name'


class LoadBarView(ViewTemplate):
    """
    A class for the load bar's view.
    This follows the MVP pattern.
    """
    def generate(self, presenter):
        """
        Creates the view for the
        load bar widget
        :param presenter: the presenter for the widget
        :returns: the layout for the
        load bar widget.
        """
        return html.Div([
            dcc.ConfirmDialog(id='load_confirm',
                              message='Loading new data will clear all '
                                      'of the filters.'
                                      'If you want to keep them, you '
                                      'should save the '
                                      'filters first. Are you sure you '
                                      'wish to continue?',
                              submit_n_clicks=0),
            dbc.Button('Load', id='Load',
                       color='primary',
                       className='me-md-2'),
            dbc.Button('Load filters', id='load_filters', color='primary',
                       n_clicks=0, className='me-md-2'),
            html.Div(id=FILE_NAME, className='me-md-2'),

            html.Div([
            dbc.Button(id='tutorials', color='primary',
                       n_clicks=0, className='bi-question-circle-fill'),
            dbc.Button(id='settings', color='primary',
                       n_clicks=0, className='bi-gear-fill'),
            ], className="d-grid gap-2 mb-2 d-md-flex flex-shrink-0 ms-auto"),
            # code for the settings pop-up
            dbc.Modal(
                      [dbc.ModalHeader(dbc.ModalTitle("Settings")),
                       dbc.ModalFooter(
                                       dbc.Row(daq.PowerButton(on=False,
                                                               id='debug',
                                                               label='Debug',
                                                               color='#FF5E5E',
                                                               ),
                                               )
                                       ),
                       ],
                      id="settings_pop_up",
                      is_open=False,
                     ),
            # code for the tutorials pop-up
            presenter.tutorials.layout
            ], className="d-grid gap-2 mb-2 d-md-flex "
                         "justify-content-md-start flex-shrink-0")

    def set_callbacks(self, presenter):
        """
        This sets up the links between an action on the GUI
        and the code that needs to run in response.
        Most of the callbacks are in main_GUI.py so they
        can connect to the qt file finder.
        """
        callback(
             Output('settings_pop_up', 'is_open'),
             Input('settings', 'n_clicks'),
             prevent_initial_call=True)(self.open_settings)

        callback(
            Output('tutorials_pop_up', 'is_open'),
            Input('tutorials', 'n_clicks'),
            prevent_initial_call=True)(lambda _: True)


    def open_settings(self, state):
        """
        Sinple method for getting
        if the settings menu is open.
        This method is only trigerred
        when the settings buttonn is pressec
        :param: (unused) if the pop uo window
        is open.
        :returns: True (if the pop up is open)
        """
        return True
