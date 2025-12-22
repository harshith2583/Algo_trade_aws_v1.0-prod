import tkinter as tk
from tkinter import ttk
import threading
from threading import Event
from collections import deque
import logging
import queue

# Import your modules
from gui.theme_manager import ThemeManager
from gui.layout_manager import LayoutManager
from gui.tabs.chart_tab import ChartTab
from gui.tabs.positions_tab import PositionsTab
from gui.tabs.history_tab import HistoryTab
from gui.tabs.logs_tab import LogsTab
from gui.tabs.technical_analysis_tab import TechnicalAnalysisTab
from gui.controllers.trading_controller import TradingController
from gui.controllers.data_controller import DataController
from gui.controllers.alert_controller import AlertController
from gui.controllers.trading_symbol_dialog import TradingSymbolDialog
from utils.logging_utils import setup_logging
from db_utils import fetch_user_settings
#from ta_indicators import TechnicalIndicators
from trade_logic import set_app_instance


class ModernTradingGUI:
    def __init__(self, master, trading_event):
        self.master = master
        self.trading_event = trading_event

        # Configure main window
        self.master.title("Advanced MCX Trading Bot v2.0")
        self.master.geometry("1280x1024")
        self.master.configure(bg='#1e1e1e')

        # Make window resizable
        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)

        # ---- Core State ----
        self.bot_started = False
        self.master.after(10000, self.auto_start_check)
        self.ui_queue = queue.Queue()
        self.last_price = None
        self.current_price_var = tk.StringVar()

        # Price history for chart (keep last 200 points)
        self.price_history = deque(maxlen=200)
        self.time_history = deque(maxlen=200)

        # Status variables
        self.connection_status = tk.StringVar(value="Disconnected")
        self.last_update = tk.StringVar(value="Never")
        self.bot_status = tk.StringVar(value="Stopped")
        self.current_price_var = tk.StringVar(value="Loading...")
        self.today_profit_var = tk.StringVar(value="Today: ₹0.00")
        self.total_profit_var = tk.StringVar(value="Total: ₹0.00")
        self.next_buy_price_var = tk.StringVar(value="Next Buy: N/A")

        # Settings variables
        self.drop_percentage_var = tk.DoubleVar()
        self.profit_percentage_var = tk.DoubleVar()
        self.first_buy_percentage_var = tk.DoubleVar()
        self.quantity_var = tk.IntVar()
        self.max_purchases_var = tk.IntVar()
        self.dynamic_mode_var = tk.BooleanVar(value=True)

        # Alert system variables
        self.alerts_history = []
        self.active_price_alerts = {}

        # ---- Controllers ----
        self.data_controller = DataController(app_instance=self)
        self.trading_controller = TradingController(self)
        self.alert_controller = AlertController(self)
        self.trading_symbol_dialog = TradingSymbolDialog(self.master, self)

        self.open_trading_symbol_window = self.trading_symbol_dialog.open_trading_symbol_window
        self.open_alerts_window = self.alert_controller.open_alerts_window
        self.start_bot = self.trading_controller.start_bot
        self.stop_bot = self.trading_controller.stop_bot
        self.save_settings = self.trading_controller.save_settings
        self.manual_buy = self.trading_controller.manual_buy
        self.sell_all_positions = self.trading_controller.sell_all_positions

        # Layout Manager - this creates the notebook
        self.layout_manager = LayoutManager(self.master, self, self.trading_controller)

        # NOW create tabs after notebook exists
        self.create_tabs()

        # Theme Manager
        self.theme_manager = ThemeManager()

        # Set up logging after tabs are created
        self.add_log_message = self.logs_tab.add_log_message

        # Logging
        setup_logging(self)

        # Load settings from DB
        self.load_settings()
        # self.initialize_ta_module()

        # Start background tasks (delegates to DataController)
        self.start_background_tasks()

    def create_tabs(self):
        """Create all tabs after notebook is initialized"""
        try:
            # Create tab instances
            # self.chart_tab = ChartTab(self.notebook, self)
            self.positions_tab = PositionsTab(self.notebook, self)
            self.history_tab = HistoryTab(self.notebook, self)
            #self.ta_tab = TechnicalAnalysisTab(self.notebook, self)
            self.logs_tab = LogsTab(self.notebook, self)

            # IMPORTANT: Call their create methods to actually add content
            '''if hasattr(self.chart_tab, 'create_chart_tab'):
                self.chart_tab.create_chart_tab()'''

            if hasattr(self.positions_tab, 'create_positions_tab'):
                self.positions_tab.create_positions_tab()

            if hasattr(self.history_tab, 'create_history_tab'):
                self.history_tab.create_history_tab()

            if hasattr(self.logs_tab, 'create_logs_tab'):
                self.logs_tab.create_logs_tab()
            '''
            if hasattr(self.ta_tab, 'create_technical_analysis_tab'):
                self.ta_tab.create_technical_analysis_tab()'''

            print(f"DEBUG: Total tabs in notebook: {len(self.notebook.tabs())}")
            for i, tab_id in enumerate(self.notebook.tabs()):
                tab_text = self.notebook.tab(tab_id, "text")
                print(f"DEBUG: Tab {i}: {tab_text}")

        except Exception as e:
            print(f"DEBUG: ERROR in create_tabs(): {e}")
            import traceback
            traceback.print_exc()

    def start_background_tasks(self):
        """Start all background update tasks"""
        # Start price update thread from DataController
        self.price_update_thread = threading.Thread(
            target=self.data_controller.price_update_loop, daemon=True
        )
        self.price_update_thread.start()

        # Start UI update loop from DataController
        self.ui_update_thread = threading.Thread(
            target=self.data_controller.update_ui, daemon=True
        )
        self.ui_update_thread.start()

    def auto_start_check(self):
        """Automatically start the bot if not started within 10 seconds"""
        if not self.bot_started:  # only start if user hasn't clicked Start
            self.add_log_message("INFO", "No manual start detected, auto-starting bot...")
            self.start_bot()  # same function, so Start button gets disabled

    ''' 
    def initialize_ta_module(self):
        """Initialize the technical analysis module - ADD TO YOUR __init__"""
        try:
            self.ta_analyzer = TechnicalIndicators()
            self.add_log_message("INFO", "Technical Analysis module initialized")
        except Exception as e:
            self.add_log_message("ERROR", f"Failed to initialize TA module: {str(e)}")
    '''

    def load_settings(self):
        """Load settings from database"""
        try:
            settings = fetch_user_settings()
            if settings:
                self.drop_percentage_var.set(settings[0])
                self.profit_percentage_var.set(settings[1])
                self.first_buy_percentage_var.set(settings[2])
                self.quantity_var.set(settings[4])
                self.max_purchases_var.set(settings[3])
        except Exception as e:
            self.add_log_message("ERROR", f"Failed to load settings: {str(e)}")
