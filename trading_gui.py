# modern_trading_gui_mvp.py - Complete MVP implementation of modern trading GUI
# This replaces your existing trading_gui.py with all modern improvements

import tkinter as tk
from tkinter import ttk, messagebox, PhotoImage, font, simpledialog
import sv_ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk

import matplotlib.dates as mdates
from decimal import Decimal
from datetime import datetime, timedelta
from tkcalendar import DateEntry
import threading
import time
from collections import deque
import logging
from threading import Event

# Import your existing modules

from db_utils import (
    fetch_open_buy_transactions, 
    fetch_all_transactions,
    fetch_user_settings, 
    save_user_settings, 
    get_profit,
    fetch_buy_price, 
    get_trading_symbol, 
    save_trading_symbol,
    store_manual_action
)
'''
from db_utils import (
    fetch_open_buy_transactions_demo,
    fetch_all_transactions_demo,
    fetch_user_settings,
    save_user_settings,
    get_profit,
    store_current_price,
    fetch_buy_price,
    get_trading_symbol,
    save_trading_symbol,
    store_manual_action,
    update_sellable_price_in_db
)'''

from websocket_utils import get_current_price
from trade_logic import execute_buy_logic, execute_sell_logic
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

        self.bot_started = False
        self.master.after(10000, self.auto_start_check)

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
        self.dynamic_mode_var = tk.BooleanVar(value=True)  # True = Dynamic ON, False = Static

        # Alert system variables
        self.alerts_history = []
        self.active_price_alerts = {}

        # Apply modern theme
        self.setup_modern_theme()

        # Create main layout
        self.create_layout()

        # Load initial data
        self.load_settings()

        # Start background tasks
        self.start_background_tasks()

        # Setup logging
        self.setup_logging()

    def setup_modern_theme(self):
        """Apply Sun Valley light theme with colorful accents"""
        self.style = ttk.Style()

        # Apply Sun Valley light theme
        try:
            sv_ttk.set_theme("light")
        except Exception:
            if "clam" in self.style.theme_names():
                self.style.theme_use("clam")

        def safe_configure(style_name, **kwargs):
            """Configure style and log font fallback if it occurs"""

            try:
                self.style.configure(style_name, **kwargs)
            except tk.TclError:
                pass

        # --- Label Styles ---
        safe_configure('Title.TLabel',
                       foreground='#1a1a1a',
                       background='#f8f9fa',
                       font=('Liberation Sans', 18))

        safe_configure('Subtitle.TLabel',
                       foreground='#4a4a4a',
                       background='#f8f9fa',
                       font=('Liberation Sans', 12, 'bold'))

        safe_configure('Sidebar.TLabel',
                       foreground='#1a1a1a',
                       background='#f8f9fa',
                       font='Liberation Sans')

        safe_configure('Status.TLabel',
                       foreground='#008000',
                       background='#f8f9fa',
                       font=('Liberation Sans', 10))

        safe_configure('Error.TLabel',
                       foreground='#d32f2f',
                       background='#f8f9fa',
                       font=('Liberation Sans', 10))

        safe_configure('Price.TLabel',
                       foreground='#1976d2',
                       background='#f8f9fa',
                       font=('Liberation Sans', 18, 'bold'))

        # --- Button Styles ---
        safe_configure('Success.TButton',
                       foreground='#257941',
                       background='#2e7d32',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Success.TButton',
                       background=[('active', '#388e3c')])

        safe_configure('Blue.TButton',
                       foreground='#3354bf',
                       background='#2e7d32',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Blue.TButton',
                       background=[('active', '#2e7d32')])

        safe_configure('Danger.TButton',
                       foreground='#990000',
                       background='#c62828',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Danger.TButton',
                       background=[('active', '#e53935')])

        safe_configure('Info.TButton',
                       foreground='black',
                       background='#1565c0',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Info.TButton',
                       background=[('active', '#1e88e5')])

        safe_configure('Dynamic.TButton',
                       foreground='white',
                       font=('Liberation Sans', 10, 'bold'),
                       borderwidth=1,
                       relief='flat')

        self.style.map('Dynamic.TButton',
                       background=[('!active', '#c62828'),
                                   ('active', '#e53935'),
                                   ('pressed', '#b71c1c')],
                       foreground=[('!active', 'white'),
                                   ('active', 'white'),
                                   ('pressed', 'white')])

        # --- Notebook Tabs ---
        safe_configure('TNotebook',
                       background='#f8f9fa',
                       borderwidth=0)

        safe_configure('TNotebook.Tab',
                       background='#e0e0e0',
                       foreground='#000000',
                       padding=[5, 5])

        self.style.map("TNotebook.Tab",
                       background=[("selected", "#ffffff")],
                       foreground=[("selected", "#1976d2")])

    def create_layout(self):
        """Create the main application layout"""
        # Main container
        main_container = ttk.Frame(self.master, padding="10")
        main_container.grid(row=0, column=0, sticky="nsew")
        main_container.rowconfigure(1, weight=1)
        main_container.columnconfigure(1, weight=1)

        # Create sections
        self.create_header(main_container)
        self.create_sidebar(main_container)
        self.create_main_content(main_container)
        self.create_status_bar(main_container)

    def create_header(self, parent):
        """Create header with title and status indicators"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)

        # Title section
        title_frame = ttk.Frame(header_frame)
        title_frame.grid(row=0, column=0, sticky=tk.W)

        ttk.Label(title_frame, text="Trading Bot",
                  style='Title.TLabel').pack(side=tk.LEFT)
        ttk.Label(title_frame, text="V2.0 TEST",
                  style='Subtitle.TLabel').pack(side=tk.LEFT, padx=(20, 0))

        # Status indicators
        status_frame = ttk.Frame(header_frame)
        status_frame.grid(row=0, column=1, sticky=tk.E)

        # Connection status
        conn_frame = ttk.LabelFrame(status_frame, text="Connection", padding="2")
        conn_frame.pack(side=tk.RIGHT, padx=(10, 0))
        self.conn_status_label = ttk.Label(conn_frame, textvariable=self.connection_status)
        self.conn_status_label.pack()

        # Bot status
        bot_frame = ttk.LabelFrame(status_frame, text="Bot Status", padding="2")
        bot_frame.pack(side=tk.RIGHT, padx=(10, 0))
        self.bot_status_label = ttk.Label(bot_frame, textvariable=self.bot_status)
        self.bot_status_label.pack()

        # Last update
        update_frame = ttk.LabelFrame(status_frame, text="Last Update", padding="2")
        update_frame.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(update_frame, textvariable=self.last_update).pack()

    def create_sidebar(self, parent):
        sidebar_container = ttk.Frame(parent)
        sidebar_container.grid(row=1, column=0, sticky="nsew")

        self.sidebar_canvas = tk.Canvas(sidebar_container, borderwidth=0, highlightthickness=0, width=230, height=550)
        self.sidebar_canvas.grid(row=0, column=0, sticky="nsew")

        v_scrollbar = ttk.Scrollbar(sidebar_container, orient="vertical", command=self.sidebar_canvas.yview)
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.sidebar_canvas.configure(yscrollcommand=v_scrollbar.set)

        sidebar = ttk.Frame(self.sidebar_canvas)
        self.sidebar_canvas.create_window((0, 0), window=sidebar, anchor="nw")

        def on_sidebar_configure(event):
            self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox("all"))

        sidebar.bind("<Configure>", on_sidebar_configure)

        # Scroll function
        def _on_mousewheel(event):
            self.sidebar_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        # Only bind mousewheel when cursor enters sidebar
        self.sidebar_canvas.bind("<Enter>", lambda e: self.sidebar_canvas.bind_all("<MouseWheel>", _on_mousewheel))
        self.sidebar_canvas.bind("<Leave>", lambda e: self.sidebar_canvas.unbind_all("<MouseWheel>"))

        # Current Price Display

        price_frame = ttk.LabelFrame(sidebar, text="Current Price", padding="10")
        price_frame.pack(fill=tk.X, pady=(0, 1))
        self.current_price_label = ttk.Label(price_frame, textvariable=self.current_price_var, style='Price.TLabel')
        self.current_price_label.pack()
        ttk.Label(price_frame, textvariable=self.next_buy_price_var, font=('Liberation Sans', 10)).pack(pady=(5, 0))

        # P&L Display
        pnl_frame = ttk.LabelFrame(sidebar, text="Profit & Loss", padding="10")
        pnl_frame.pack(fill=tk.X, pady=(0, 1))
        ttk.Label(pnl_frame, textvariable=self.today_profit_var, font=('Liberation Sans', 12, 'bold')).pack(pady=(5, 0))
        ttk.Label(pnl_frame, textvariable=self.total_profit_var, font=('Liberation Sans', 12, 'bold')).pack(pady=(5, 0))

        # Trading Settings
        settings_frame = ttk.LabelFrame(sidebar, text="Trading Settings", padding="5")
        settings_frame.pack(fill=tk.BOTH, pady=(0, 10))

        # --- Dynamic Mode Toggle inside settings_frame ---
        self.dynamic_mode_var = tk.BooleanVar(value=True)

        def toggle_dynamic():
            if self.dynamic_mode_var.get():
                self.dynamic_mode_var.set(False)
                dynamic_toggle.configure(text="Static Mode ON", bg="white", fg="#1976d2")
            else:
                self.dynamic_mode_var.set(True)
                dynamic_toggle.configure(text="Dynamic Mode ON", bg="#1976d2", fg="white")

        dynamic_toggle = tk.Button(
            settings_frame,
            text="Dynamic Mode ON" if self.dynamic_mode_var.get() else "Static Mode ON",
            command=toggle_dynamic,
            bg="#1976d2",  # Blue for ON
            fg="white",
            font=('Liberation Sans', 10, 'bold'),
            relief='solid',  # Solid border
            borderwidth=0.5,  # Thin border
            highlightthickness=1,  # Remove focus highlight if not needed
            highlightbackground="red",  # Grey border
            highlightcolor="red",
            activebackground="light grey",
            activeforeground="white",
            width=18,
            padx=5, pady=3  # Optional padding for nicer look
        )
        dynamic_toggle.grid(row=0, column=0, columnspan=2, sticky="", pady=(0, 5))

        # Settings grid starts from row 1 now
        settings_data = [
            ("Drop Percentage:", self.drop_percentage_var, ""),
            ("Profit Percentage:", self.profit_percentage_var, ""),
            ("First Buy Percentage:", self.first_buy_percentage_var, ""),
            ("Quantity:", self.quantity_var, ""),
            ("Max Purchases:", self.max_purchases_var, "",)
        ]
        for i, (label, var, suffix) in enumerate(settings_data, start=1):  # start=1 to leave row 0 for toggle
            # Apply Liberation Sans to the main label
            ttk.Label(settings_frame, text=label, font=('Liberation Sans', 10)).grid(row=i, column=0, sticky=tk.W,
                                                                                     pady=3)

            entry_frame = ttk.Frame(settings_frame)
            entry_frame.grid(row=i, column=1, padx=(10, 0), pady=1, sticky=tk.E)

            # Entry with Liberation Sans
            entry = ttk.Entry(entry_frame, textvariable=var, width=8, font=('Liberation Sans', 10))
            entry.pack(side=tk.LEFT)

            # Suffix label with Liberation Sans
            if suffix:
                ttk.Label(entry_frame, text=suffix, font=('Liberation Sans', 10)).pack(side=tk.LEFT, padx=(2, 10))

        # Control buttons
        control_frame = ttk.Frame(settings_frame)
        control_frame.grid(row=len(settings_data) + 1, column=0, columnspan=2, pady=10)

        ttk.Button(control_frame, text="Save Settings",
                   command=self.save_settings,
                   style='Blue.TButton').pack(side=tk.LEFT, padx=(0, 10))

        # Bot control buttons
        bot_control_frame = ttk.LabelFrame(sidebar, text="Bot Control", padding="5")
        bot_control_frame.pack(fill=tk.X, pady=(5, 5))

        self.start_button = ttk.Button(bot_control_frame, text="▶ Start Bot",
                                       command=self.start_bot,
                                       style='Success.TButton')
        self.start_button.pack(side=tk.LEFT, padx=(10, 5))

        self.stop_button = ttk.Button(bot_control_frame, text="■ Stop Bot",
                                      command=self.stop_bot,
                                      style='Danger.TButton')
        self.stop_button.pack(side=tk.LEFT)

        # Quick Actions
        actions_frame = ttk.LabelFrame(sidebar, text="Quick Actions", padding="5")
        actions_frame.pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Manual Buy",
                   command=self.manual_buy,
                   style='Success.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Sell All",
                   command=self.sell_all_positions,
                   style='Danger.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Trading Symbol",
                   command=self.open_trading_symbol_window,
                   style='Info.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Price Alerts",
                   command=self.open_alerts_window,
                   style='Info.TButton').pack(fill=tk.X)

        return sidebar

    def create_main_content(self, parent):
        """Create main content area with tabs"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=1, column=1, sticky="nsew", padx=(1, 0))

        # Create tabs
        self.create_chart_tab()
        self.create_positions_tab()
        self.create_history_tab()
        self.create_logs_tab()

    def create_chart_tab(self):
        """Create live price chart tab"""
        chart_frame = ttk.Frame(self.notebook)
        self.notebook.add(chart_frame, text="Live Chart")

        # Create matplotlib figure with dark theme
        plt.style.use('dark_background')
        self.fig = Figure(figsize=(12, 8), dpi=100, facecolor='#1e1e1e')
        self.ax = self.fig.add_subplot(111, facecolor='#1e1e1e')

        # Configure chart appearance
        self.ax.tick_params(colors='white', labelsize=9)
        self.ax.spines['bottom'].set_color('#444444')
        self.ax.spines['top'].set_color('#444444')
        self.ax.spines['right'].set_color('#444444')
        self.ax.spines['left'].set_color('#444444')

        self.times = []  # x-axis (timestamps)
        self.prices = []  # y-axis (price line)
        self.buy_points = []  # list of (time, price) for buys
        self.sell_points = []  # list of (time, price) for sells

        # Create price line
        self.price_line, = self.ax.plot([], [], color='#00ff88', linewidth=2, label='Price', alpha=0.8)

        # Add buy/sell markers (will be populated later)
        self.buy_markers = self.ax.scatter([], [], c='green', marker='^', s=100, label='Buy', alpha=0.7)
        self.sell_markers = self.ax.scatter([], [], c='red', marker='v', s=100, label='Sell', alpha=0.7)

        # Chart formatting
        self.ax.set_xlabel('Time', color='white', fontsize=10)
        self.ax.set_ylabel('Price ', color='white', fontsize=10)
        self.ax.set_title('Live Price Chart', color='white', fontsize=14, pad=10)
        self.ax.legend(loc='upper left')
        self.ax.grid(True, alpha=0.2, color='#444444')

        # Format x-axis for time
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))

        # Create canvas and toolbar
        canvas_frame = ttk.Frame(chart_frame)
        canvas_frame.grid(row=0, column=0, sticky="nsew")

        self.chart_canvas = FigureCanvasTkAgg(self.fig, canvas_frame)
        self.chart_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Chart controls
        controls_frame = ttk.Frame(chart_frame)
        controls_frame.grid(row=1, column=0, sticky="ew")

        # Allow chart to expand while controls stay visible
        chart_frame.rowconfigure(0, weight=1)
        chart_frame.rowconfigure(1, weight=0)
        chart_frame.columnconfigure(0, weight=1)

        ttk.Button(controls_frame, text="Refresh Chart",
                   command=self.refresh_chart, style='Info.TButton').pack(side=tk.LEFT, padx=(0, 1))

        ttk.Button(controls_frame, text="Export Data",
                   command=self.export_chart_data, style='Info.TButton').pack(side=tk.LEFT)
        self.toolbar = NavigationToolbar2Tk(self.chart_canvas, canvas_frame)
        self.toolbar.update()

    def create_positions_tab(self):
        """Create positions management tab"""
        positions_frame = ttk.Frame(self.notebook)
        self.notebook.add(positions_frame, text="Open Positions")

        # Positions header
        header_frame = ttk.Frame(positions_frame)
        header_frame.pack(fill=tk.X, padx=10, pady=5)

        summary_frame = ttk.Frame(positions_frame)
        summary_frame.pack(fill=tk.X, padx=10, pady=(0, 5))

        self.total_trades_var = tk.IntVar(value=0)
        self.total_quantity_var = tk.IntVar(value=0)
        self.avg_buy_price_var = tk.DoubleVar(value=0.0)

        ttk.Label(summary_frame, text="Total Active Positions:", font=('Liberation Serif', 12)).pack(side=tk.LEFT)
        ttk.Label(summary_frame, textvariable=self.total_trades_var,
                  font=('Liberation Sans', 12, 'bold')).pack(side=tk.LEFT, padx=(5, 20))

        ttk.Label(summary_frame, text="Total Quantity:", font=('Liberation Serif', 12)).pack(side=tk.LEFT)
        ttk.Label(summary_frame, textvariable=self.total_quantity_var,
                  font=('Liberation Sans', 12, 'bold')).pack(side=tk.LEFT, padx=(5, 20))

        ttk.Label(summary_frame, text="Avg Buy Price:", font=('Liberation Serif', 12)).pack(side=tk.LEFT)
        ttk.Label(summary_frame, textvariable=self.avg_buy_price_var,
                  font=('Liberation Sans', 12, 'bold')).pack(side=tk.LEFT, padx=(5, 20))

        ttk.Label(header_frame, text="Open Positions",
                  font=('Liberation Sans', 16, 'bold')).pack(side=tk.LEFT)

        ttk.Button(header_frame, text="Refresh",
                   command=self.refresh_positions, style='Info.TButton').pack(side=tk.RIGHT)

        # Create frame for treeview and scrollbar
        tree_frame = ttk.Frame(positions_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Create treeview with improved columns
        columns = ('ID', 'Buy Price', 'Quantity', 'Expected P&L', 'Target Price',
                   'Buy Time')
        self.positions_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=10)

        # Configure columns
        col_widths = {'ID': 60, 'Buy Price': 100, 'Current Price': 100,
                      'Expected P&L': 120, 'Buy Time': 150, 'Target Price': 100,
                      'Stop Loss': 100, 'Status': 100}

        for col in columns:
            self.positions_tree.heading(col, text=col)
            self.positions_tree.column(col, width=col_widths.get(col, 100), anchor='center')

        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL,
                                    command=self.positions_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL,
                                    command=self.positions_tree.xview)

        self.positions_tree.configure(yscrollcommand=v_scrollbar.set,
                                      xscrollcommand=h_scrollbar.set)

        # Pack widgets
        self.positions_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="we")

        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        # Position actions
        actions_frame = ttk.Frame(positions_frame)
        actions_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Button(actions_frame, text="Sell Selected",
                   command=self.sell_selected_position,
                   style='Danger.TButton').pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(actions_frame, text="View Details",
                   command=self.view_position_details, style='Info.TButton').pack(side=tk.LEFT)
        ttk.Button(actions_frame, text="Update Target Price",
                   command=self.update_target_price,
                   style='Blue.TButton').pack(side=tk.LEFT, padx=(10, 0))

    def create_history_tab(self):
        """Create trade history tab"""
        history_frame = ttk.Frame(self.notebook)
        self.notebook.add(history_frame, text="Trade History")

        # History header with filters
        header_frame = ttk.Frame(history_frame)
        header_frame.pack(fill=tk.X, padx=10, pady=10)

        self.start_date_var = tk.StringVar()
        self.end_date_var = tk.StringVar()

        ttk.Label(header_frame, text="Trade History",
                  font=('Liberation Sans', 16, 'bold')).pack(side=tk.LEFT)

        # Filter controls
        filter_frame = ttk.Frame(header_frame)
        filter_frame.pack(side=tk.RIGHT)

        self.start_date_entry = DateEntry(filter_frame, textvariable=self.start_date_var,
                                          date_pattern='yyyy-mm-dd', width=12)
        self.end_date_entry = DateEntry(filter_frame, textvariable=self.end_date_var,
                                        date_pattern='yyyy-mm-dd', width=12)

        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT, padx=(0, 5))

        self.history_filter = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.history_filter,
            values=["All", "Today", "This Week", "This Month", "Custom"],
            width=12, state="readonly"
        )
        filter_combo.pack(side=tk.LEFT, padx=(0, 10))
        filter_combo.bind('<<ComboboxSelected>>', self.filter_history)

        ttk.Label(filter_frame, text="From:").pack(side=tk.LEFT, padx=(5, 0))
        self.start_date_var = tk.StringVar()
        self.start_date = DateEntry(filter_frame, textvariable=self.start_date_var, date_pattern='yyyy-mm-dd')
        self.start_date.pack(side=tk.LEFT, padx=(0, 5))

        ttk.Label(filter_frame, text="To:").pack(side=tk.LEFT, padx=(5, 0))
        self.end_date_var = tk.StringVar()
        self.end_date = DateEntry(filter_frame, textvariable=self.end_date_var, date_pattern='yyyy-mm-dd')
        self.end_date.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(filter_frame, text="Refresh",
                   command=self.refresh_history, style='Info.TButton').pack(side=tk.LEFT)

        style = ttk.Style()
        style.configure("Treeview", rowheight=21)

        # History treeview
        tree_frame = ttk.Frame(history_frame)
        tree_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=(0, 10))

        columns = ('Date', 'Buy Price', 'Sell Price', 'Quantity', 'P&L',
                   'Duration', 'Type', 'Order IDs')
        self.history_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=12)

        col_widths = {'Date': 150, 'Buy Price': 100, 'Sell Price': 100,
                      'Quantity': 80, 'P&L': 100, 'Duration': 120,
                      'Type': 80, 'Order IDs': 150}

        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=col_widths.get(col, 100), anchor='center')

        # Scrollbars
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL,
                                    command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=h_scrollbar.set)

        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        h_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        summary_frame = ttk.LabelFrame(history_frame, text="Trading Statistics", padding="10")
        summary_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.stats_text = tk.Text(summary_frame, height=6, bg='black', fg='light green',
                                  font=('Consolas', 10, 'bold'))
        self.stats_text.pack(fill=tk.X)

        # Export controls
        export_frame = ttk.Frame(history_frame)
        export_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Button(export_frame, text="Export to CSV",
                   command=self.export_history, style='Info.TButton').pack(side=tk.LEFT)

    def create_logs_tab(self):
        """Create system logs tab"""
        logs_frame = ttk.Frame(self.notebook)
        self.notebook.add(logs_frame, text="System Logs")

        # Logs header
        header_frame = ttk.Frame(logs_frame)
        header_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(header_frame, text="System Logs",
                  font=('Arial', 16, 'bold')).pack(side=tk.LEFT)

        # Log controls
        controls_frame = ttk.Frame(header_frame)
        controls_frame.pack(side=tk.RIGHT)

        self.auto_scroll_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(controls_frame, text="Auto Scroll",
                        variable=self.auto_scroll_var).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(controls_frame, text="Clear Logs",
                   command=self.clear_logs, style='Danger.TButton').pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(controls_frame, text="Save Logs",
                   command=self.save_logs).pack(side=tk.LEFT)

        # Create text widget for logs
        text_frame = ttk.Frame(logs_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.logs_text = tk.Text(text_frame, bg='#0d1117', fg='#00ff88',
                                 font=('Consolas', 10), wrap=tk.WORD)

        logs_scrollbar = ttk.Scrollbar(text_frame, command=self.logs_text.yview)
        self.logs_text.configure(yscrollcommand=logs_scrollbar.set)

        self.logs_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        logs_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Configure text tags for different log levels
        self.logs_text.tag_configure("INFO", foreground="#00ff88")
        self.logs_text.tag_configure("WARNING", foreground="#ffaa00")
        self.logs_text.tag_configure("ERROR", foreground="#ff4444")
        self.logs_text.tag_configure("SUCCESS", foreground="#00aa00")

        set_app_instance(self)

    def create_status_bar(self, parent):
        """Create status bar at bottom"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=3, column=0, columnspan=2, sticky="we", pady=(0, 0))
        status_frame.columnconfigure(0, weight=1)

        # Status message
        self.status_var = tk.StringVar(value="Ready - Trading Bot Initialized")
        ttk.Label(status_frame, textvariable=self.status_var).grid(row=0, column=0, sticky=tk.W)

        # Version info
        ttk.Label(status_frame, text="v2.0.0 Test",
                  font=('Arial', 8)).grid(row=0, column=2, sticky=tk.E)

    def setup_logging(self):
        """Setup logging to display in GUI"""
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

        # Create custom handler for GUI
        self.gui_log_handler = GUILogHandler(self.add_log_message)
        logging.getLogger().addHandler(self.gui_log_handler)

    def add_log_message(self, level, message):
        """Add message to logs display"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}\n"

        # Add to logs text widget
        self.logs_text.insert(tk.END, log_entry, level)

        # Auto scroll if enabled
        if self.auto_scroll_var.get():
            self.logs_text.see(tk.END)

        # Limit log size
        lines = int(self.logs_text.index('end-1c').split('.')[0])
        if lines > 2000:
            self.logs_text.delete('1.0', f'{lines - 1500}.0')

    def start_background_tasks(self):
        """Start all background update tasks"""
        # Start price update thread
        self.price_update_thread = threading.Thread(target=self.price_update_loop, daemon=True)
        self.price_update_thread.start()

        # Start UI update loop
        self.update_ui()

    def auto_start_check(self):
        """Automatically start the bot if not started within 10 seconds"""
        if not self.bot_started:  # only start if user hasn’t clicked Start
            self.add_log_message("INFO", "No manual start detected, auto-starting bot...")
            self.start_bot()  # same function, so Start button gets disabled

    def price_update_loop(self):
        """Background thread to fetch price updates"""
        while True:
            try:
                current_price = get_current_price()
                if current_price and current_price > 0:
                    now = datetime.now()

                    current_price_float = float(current_price)

                    # Store data safely for UI thread
                    self.price_history.append(current_price_float)
                    self.time_history.append(now)

                    # Track last price change direction (no UI update here)
                    if hasattr(self, 'last_price') and self.last_price is not None:
                        if current_price_float > self.last_price:
                            self.last_price_direction = "up"
                        elif current_price_float < self.last_price:
                            self.last_price_direction = "down"
                        else:
                            self.last_price_direction = "same"
                    else:
                        self.last_price_direction = "init"

                    self.last_price = current_price_float
                    self.last_update_time = now
                    self.connection_ok = True

                    # Also check alerts here (safe, no UI)
                    self.check_price_alerts(current_price_float)

                else:
                    self.connection_ok = False

            except Exception as e:
                self.connection_ok = False
                logging.error(f"Price update error: {str(e)}")

            time.sleep(1)  # Update every 3 seconds

    def update_ui(self):
        """Update UI elements periodically (runs in main Tkinter loop)"""
        try:
            # --- Current price ---
            if self.price_history:
                latest_price = self.price_history[-1]
                self.current_price_var.set(f"{latest_price:.2f}")

                # Set color based on last direction
                if getattr(self, 'last_price_direction', None) == "up":
                    color = "#4caf50"
                elif getattr(self, 'last_price_direction', None) == "down":
                    color = "#d32f2f"
                elif getattr(self, 'last_price_direction', None) == "same":
                    color = "#636363"
                else:
                    color = "#1976d2"
                self.current_price_label.config(foreground=color)

            # --- Connection status ---
            if getattr(self, 'connection_ok', False):
                self.connection_status.set("Connected")
                if hasattr(self, 'last_update_time'):
                    if 0 <= self.last_update_time.hour < 9:  # Between 12 AM and 9 AM
                        self.last_update.set('Market Closed')
                    else:
                        self.last_update.set(self.last_update_time.strftime("%H:%M:%S"))
            else:
                self.connection_status.set("Disconnected")

            # --- Profit updates ---
            today_profit = get_profit("today")
            total_profit = get_profit("all")

            self.today_profit_var.set(f"Today: {today_profit:.2f}")
            self.total_profit_var.set(f"Total: {total_profit:.2f}")

            # --- Next buy price ---
            next_buy = fetch_buy_price()
            if next_buy:
                self.next_buy_price_var.set(f"Next Buy: {next_buy:.2f}")
            else:
                self.next_buy_price_var.set("Next Buy: N/A")

            # --- Update visuals ---
            self.update_chart()
            self.update_positions_display()
            self.update_totals()
            self.update_history_display()
            now = time.time()
            if not hasattr(self, "_last_settings_refresh"):
                self._last_settings_refresh = 0

            if now - self._last_settings_refresh >= 600:  # 10 seconds gap
                self.refresh_settings()
                self._last_settings_refresh = now

        except Exception as e:
            logging.error(f"UI update error: {str(e)}")

        # Schedule next UI refresh
        self.master.after(2000, self.update_ui)  # every 2s instead of 5s for smoother updates

    def update_chart(self):
        """Update the price chart"""
        if len(self.price_history) > 1:
            # Update price line
            self.price_line.set_data(list(self.time_history), list(self.price_history))

            # Adjust axes
            if self.time_history:
                self.ax.set_xlim(self.time_history[0], self.time_history[-1])
                price_min = min(self.price_history) * 0.998
                price_max = max(self.price_history) * 1.002
                self.ax.set_ylim(price_min, price_max)

            # Refresh chart
            self.fig.canvas.draw_idle()

    def update_positions_display(self):
        """Update positions display while keeping selection and profit/loss coloring"""
        try:
            # Save current selection values
            selection = self.positions_tree.selection()
            selected_values = None
            if selection:
                item = self.positions_tree.item(selection[0])
                selected_values = item["values"]

            # Clear existing items
            for item in self.positions_tree.get_children():
                self.positions_tree.delete(item)

            # Fetch and display positions
            positions = fetch_open_buy_transactions_demo()
            current_price = self.price_history[-1] if self.price_history else 0

            # Configure tags once
            self.positions_tree.tag_configure("green", foreground="green")
            self.positions_tree.tag_configure("red", foreground="red")
            self.positions_tree.tag_configure("black", foreground="black")

            for pos in positions:
                buy_id, buy_price, buy_time, sellable_price, expected_pnl, quantity = pos

                # Recalculate Unrealized P&L
                expected_pnl = (float(sellable_price) - float(buy_price)) * float(quantity)
                pnl_str = f"{expected_pnl:.2f}"

                # Profit or loss coloring
                if current_price >= float(sellable_price) >= float(buy_price):
                    tag = "green"  # profitable
                else:
                    tag = "black"  # loss

                # Insert row with tag
                self.positions_tree.insert(
                    '',
                    'end',
                    values=(
                        buy_id,
                        f"{float(buy_price):.2f}",
                        f"{quantity}",
                        pnl_str,
                        f"{float(sellable_price):.2f}",
                        buy_time
                    ),
                    tags=(tag,)
                )

            # Restore previous selection
            if selected_values:
                for iid in self.positions_tree.get_children():
                    item = self.positions_tree.item(iid)
                    if item["values"] == selected_values:
                        self.positions_tree.selection_set(iid)
                        self.positions_tree.focus(iid)
                        break

        except Exception as e:
            logging.error(f"Positions update error: {str(e)}")

    def update_totals(self):
        total_qty = 0
        total_cost = 0

        rows = self.positions_tree.get_children()
        total_trades = len(rows)  # Number of positions

        for row_id in rows:
            row = self.positions_tree.item(row_id)['values']
            # Clean Buy Price and Quantity
            buy_price_str = str(row[1]).replace('', '').replace(',', '').strip()
            qty_str = str(row[2]).replace(',', '').strip()

            try:
                buy_price = float(buy_price_str)
                qty = int(qty_str)
            except ValueError:
                continue  # Skip row if conversion fails

            total_qty += qty
            total_cost += buy_price * qty

        avg_price = total_cost / total_qty if total_qty > 0 else 0

        self.total_quantity_var.set(total_qty)
        self.avg_buy_price_var.set(round(avg_price, 2))
        self.total_trades_var.set(total_trades)

    def update_history_display(self):
        """Update trade history display"""
        try:
            # Clear existing items
            for item in self.history_tree.get_children():
                self.history_tree.delete(item)

            # Fetch history data
            history = fetch_all_transactions_demo()

            start_date_str = self.start_date_var.get()
            end_date_str = self.end_date_var.get()

            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None

            # Get filter value
            filter_value = self.history_filter.get()

            # Statistics tracking
            total_trades = 0
            total_profit = 0.0
            total_quantity = 0
            profits = []

            filtered_history = []
            now = datetime.now()

            for record in history:
                id, buy_price, buy_time, sell_price, sell_time, profit_loss, quantity = record

                # Convert buy_time
                if isinstance(buy_time, str):
                    buy_dt = datetime.strptime(buy_time, "%Y-%m-%d %H:%M:%S")
                else:
                    buy_dt = buy_time

                # Convert sell_time
                if sell_time:
                    if isinstance(sell_time, str):
                        sell_dt = datetime.strptime(sell_time, "%Y-%m-%d %H:%M:%S")
                    else:
                        sell_dt = sell_time
                else:
                    sell_dt = None

                # Apply filter
                include = True
                if filter_value == "Today":
                    include = sell_dt.date() == now.date()

                elif filter_value == "This Week":
                    week_start = now - timedelta(days=now.weekday())  # Monday
                    include = sell_dt.date() >= week_start.date()

                elif filter_value == "This Month":
                    # First day of this month
                    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

                    # First day of next month
                    if now.month == 12:
                        next_month_start = now.replace(year=now.year + 1, month=1, day=1,
                                                       hour=0, minute=0, second=0, microsecond=0)
                    else:
                        next_month_start = now.replace(month=now.month + 1, day=1,
                                                       hour=0, minute=0, second=0, microsecond=0)
                    # Filter between 1st and last day of current month
                    include = month_start <= sell_dt < next_month_start

                elif filter_value == "Custom":
                    include = start_date <= sell_dt.date() <= end_date

                if include:
                    filtered_history.append(record)

            # --- Sorting by buy_time ---
            if filtered_history:
                filtered_history.sort(
                    key=lambda r: int(r[0]),  # r[0] = tx_id (order_id)
                    reverse=True  # newest (highest ID) first
                )

            # Show last 50 (latest trades at top)
            for record in filtered_history:
                tx_id, buy_price, buy_time, sell_price, sell_time, profit_loss, quantity = record

                # Duration
                duration = "N/A"
                if buy_time and sell_time:
                    buy_dt = datetime.strptime(buy_time, "%Y-%m-%d %H:%M:%S") if isinstance(buy_time, str) else buy_time
                    sell_dt = datetime.strptime(sell_time, "%Y-%m-%d %H:%M:%S") if isinstance(sell_time,
                                                                                              str) else sell_time
                    duration = str(sell_dt - buy_dt)

                pnl_str = f"{profit_loss:.2f}" if profit_loss else "0.00"

                total_quantity += quantity
                total_trades += 1
                profit_loss_value = float(profit_loss or 0)
                total_profit += profit_loss_value
                profits.append(profit_loss_value)

                self.history_tree.insert("", 0, values=(
                    sell_time or buy_time,
                    f"{buy_price:.2f}" if buy_price else "N/A",
                    f"{sell_price:.2f}" if sell_price else "N/A",
                    f"{quantity}",  # Quantity
                    pnl_str,
                    duration,
                    "Auto",
                    f"#{tx_id}"
                ))

            # Update stats
            max_profit = max(profits) if profits else 0.0
            min_profit = min(profits) if profits else 0.0
            self.update_trading_statistics(total_trades, total_profit,
                                           max_profit, min_profit, total_quantity)

        except Exception as e:
            logging.error(f"History update error: {str(e)}")
            self.add_log_message(f"History update error: {str(e)}", "ERROR")

            # Update statistics

    def update_trading_statistics(self, total_trades, total_profit, max_profit, min_profit, total_quantity):
        """Update trading statistics display"""
        try:

            avg_profit = total_profit / total_trades if total_trades > 0 else 0
            quantity_avg = total_profit/total_quantity if total_quantity > 0 else 0

            stats_text = f"""Total Trades: {total_trades}
Total P&L: {total_profit:.2f}
Average P&L: {avg_profit:.2f} per trade
Total Quantity Traded: {total_quantity:}
Per Quantity Average: {quantity_avg:2f}
Max Profit Trade: {max_profit:.2f}
Min Profit Trade: {min_profit:.2f}
            """

            self.stats_text.delete('1.0', tk.END)
            self.stats_text.insert('1.0', stats_text)

        except Exception as e:
            self.add_log_message(f"Statistics update error: {str(e)}", "WARNING")
            print(str(e))

    # Settings and Configuration Methods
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

    def save_settings(self):
        """Save trading settings"""
        try:
            # Validate settings
            drop_pct = self.drop_percentage_var.get()
            profit_pct = self.profit_percentage_var.get()
            first_buy_pct = self.first_buy_percentage_var.get()
            quantity = self.quantity_var.get()
            max_purchases = self.max_purchases_var.get()

            if not (0 < drop_pct < 100 and 0 < profit_pct < 100 and 0 < first_buy_pct < 100):
                messagebox.showerror("Error", "Percentage values must be between 0 and 100")
                return

            if max_purchases <= 0:
                messagebox.showerror("Error", "Max purchases must be greater than 0")
                return

            # Save to database
            save_user_settings(drop_pct, profit_pct, first_buy_pct, max_purchases, quantity)
            self.status_var.set("Settings saved successfully")
            self.add_log_message("SUCCESS", "Trading settings updated")
            messagebox.showinfo("Success", "Settings saved successfully!")

        except Exception as e:
            error_msg = f"Failed to save settings: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    # Bot Control Methods
    def start_bot(self):
        """Start the trading bot"""
        try:
            self.bot_started = True  # mark as started
            self.bot_status.set("Running")
            self.trading_event.set()
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            self.status_var.set("Trading bot started")
            self.add_log_message("SUCCESS", "Trading bot started")
        except Exception as e:
            error_msg = f"Failed to start bot: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def stop_bot(self):
        """Stop the trading bot"""
        try:
            self.bot_status.set("Stopped")
            self.trading_event.clear()
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.status_var.set("Trading bot stopped")
            self.add_log_message("INFO", "Trading bot stopped")
        except Exception as e:
            error_msg = f"Failed to stop bot: {str(e)}"
            self.add_log_message("ERROR", error_msg)

    # Trading Action Methods
    def manual_buy(self):
        """Execute manual buy order"""
        try:
            current_price = get_current_price()
            if not current_price or current_price <= 0:
                messagebox.showerror("Error", "Cannot get current price")
                return

            # Confirm manual buy
            result = messagebox.askyesno("Confirm Manual Buy",
                                         f"Execute manual buy at {current_price:.2f}?")
            if not result:
                return

            settings = fetch_user_settings()
            if not settings:
                messagebox.showerror("Error", "Please save settings first")
                return

            store_manual_action("BUY")  # Use profit_percentage
            self.status_var.set(f"Manual buy executed at {current_price:.2f}")
            self.add_log_message("SUCCESS", f"Manual buy executed at {current_price:.2f}")

        except Exception as e:
            error_msg = f"Manual buy failed: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def sell_all_positions(self):
        """Sell all open positions"""
        try:
            positions = fetch_open_buy_transactions_demo()
            if not positions:
                messagebox.showinfo("Info", "No open positions to sell")
                return

            result = messagebox.askyesno("Confirm Sell All",
                                         f"Are you sure you want to sell all {len(positions)} positions?")
            if not result:
                return

            current_price = get_current_price()
            if not current_price or current_price <= 0:
                messagebox.showerror("Error", "Cannot get current price")
                return

            sold_count = 0
            for pos in positions:
                try:
                    buy_id, buy_price, buy_time, quantity = pos[:4]
                    buy_id = pos[0]
                    store_manual_action(f"SELL_ALL")
                    sold_count += 1
                except Exception as e:
                    self.add_log_message("ERROR", f"Failed to sell position {buy_id}: {str(e)}")

            self.status_var.set(f"Sold {sold_count}/{len(positions)} positions")
            self.add_log_message("SUCCESS", f"Sold {sold_count} positions")

        except Exception as e:
            error_msg = f"Failed to sell positions: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def sell_selected_position(self):
        """Sell selected position"""
        selection = self.positions_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a position to sell")
            return

        try:
            item = self.positions_tree.item(selection[0])
            values = item['values']
            buy_id = values[0]

            current_price = get_current_price()
            if not current_price or current_price <= 0:
                messagebox.showerror("Error", "Cannot get current price")
                return

            result = messagebox.askyesno("Confirm Sell",
                                         f"Sell position #{buy_id} at {current_price:.2f}?")
            if not result:
                return

            # Get order_id from database
            positions = fetch_open_buy_transactions_demo()
            for pos in positions:
                if pos[0] == buy_id:
                    # order_id = pos[5]
                    break

            if buy_id:
                store_manual_action(f"SELL_ONE:{buy_id}")
                self.add_log_message("SUCCESS", f"Sold position #{buy_id} at {current_price:.2f}")
            else:
                messagebox.showerror("Error", "Could not find order ID for position")

        except Exception as e:
            error_msg = f"Failed to sell position: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def update_target_price(self):
        selection = self.positions_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a position to update Target Price")
            return

        try:
            item = self.positions_tree.item(selection[0])
            values = item['values']
            buy_id = values[0]
            buy_price = float(values[1])
            quantity = values[2]

            # Prompt user for new target price

            new_target_price = simpledialog.askfloat(
                "Update Target Price",
                f"Enter new target price for position ID {buy_id}:",
                minvalue=0.01
            )
            if new_target_price is None:
                return  # User cancelled

            new_target_price = Decimal(str(new_target_price))
            buy_price = Decimal(str(buy_price))
            # Update database
            update_sellable_price_in_db(buy_id, new_target_price, buy_price, quantity)

            # Refresh Treeview to reflect changes
            self.refresh_positions()
            messagebox.showinfo("Success", f"Target price updated to {new_target_price} for position ID "
                                           f"{buy_id}")
            self.add_log_message("SUCCESS", f"Target Price Updated #{buy_id} at {new_target_price:.2f}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update target price: {str(e)}")

    def view_position_details(self):
        """View detailed information about selected position"""
        selection = self.positions_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a position to view")
            return

        try:
            item = self.positions_tree.item(selection[0])
            values = item['values']

            details = f"""
Position Details:
ID: {values[0]}
Buy Price: {values[1]}
Quantity: {values[2]}
Expected P&L: {values[3]}
Buy Time: {values[5]}
Target Price: {values[4]}
            """

            messagebox.showinfo("Position Details", details)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to show position details: {str(e)}")

    # Alert System Methods
    def check_price_alerts(self, current_price):
        """Check if any price alerts should trigger"""
        triggered_alerts = []

        for alert_id, alert_data in list(self.active_price_alerts.items()):
            alert_type = alert_data['type']
            threshold = alert_data['threshold']
            should_trigger = False

            if alert_type == "above" and current_price >= threshold:
                should_trigger = True
            elif alert_type == "below" and current_price <= threshold:
                should_trigger = True

            if should_trigger:
                message = f"Price Alert: Current price {current_price:.2f} is {alert_type} threshold {threshold:.2f}"
                self.add_log_message("WARNING", message)
                self.show_nonblocking_alert("Price Alert", message)

                # Remove triggered alert
                del self.active_price_alerts[alert_id]
                triggered_alerts.append(alert_id)

        return triggered_alerts

    def show_nonblocking_alert(self, title, message):
        alert = tk.Toplevel(self.master)
        alert.title(title)
        alert.geometry("300x150")
        alert.configure(bg="white")

        tk.Label(alert, text=message, fg="black", bg="white", wraplength=280).pack(pady=20)
        tk.Button(alert, text="OK", command=alert.destroy).pack(pady=10)

        # keep it on top but don’t block the mainloop
        alert.transient(self.master)
        alert.lift()

    def open_alerts_window(self):
        """Open price alerts configuration window"""
        alert_window = tk.Toplevel(self.master)
        alert_window.title("Price Alerts")
        alert_window.geometry("500x400")
        alert_window.configure()

        # Alert creation frame
        create_frame = ttk.LabelFrame(alert_window, text="Create New Alert", padding="10")
        create_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(create_frame, text="Alert Type:").grid(row=0, column=0, sticky=tk.W, pady=5)

        alert_type_var = tk.StringVar(value="above")
        ttk.Radiobutton(create_frame, text="Price Above",
                        variable=alert_type_var, value="above").grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(create_frame, text="Price Below",
                        variable=alert_type_var, value="below").grid(row=0, column=2, sticky=tk.W)

        ttk.Label(create_frame, text="Price Threshold:").grid(row=1, column=0, sticky=tk.W, pady=5)
        threshold_var = tk.DoubleVar()
        ttk.Entry(create_frame, textvariable=threshold_var).grid(row=1, column=1, columnspan=2,
                                                                 sticky="we", pady=5)

        def add_alert():
            try:
                alert_type = alert_type_var.get()
                threshold = threshold_var.get()

                if threshold <= 0:
                    messagebox.showerror("Error", "Threshold must be greater than 0")
                    return

                alert_id = f"{alert_type}_{threshold}_{len(self.active_price_alerts)}"
                self.active_price_alerts[alert_id] = {
                    'type': alert_type,
                    'threshold': threshold
                }

                self.add_log_message("INFO", f"Price alert created: {alert_type} {threshold:.2f}")
                threshold_var.set(0)
                update_active_alerts()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to create alert: {str(e)}")

        ttk.Button(create_frame, text="Add Alert", command=add_alert).grid(row=2, column=0,
                                                                           columnspan=3, pady=10)

        # Active alerts frame
        active_frame = ttk.LabelFrame(alert_window, text="Active Alerts", padding="10")
        active_frame.pack(fill=tk.X, expand=False, padx=10, pady=(0, 1))

        alerts_listbox = tk.Listbox(active_frame, bg='#2d2d2d', fg='white')
        alerts_listbox.pack(fill=tk.X, expand=False, pady=(0, 1))

        def delete_selected_alert():
            selection = alerts_listbox.curselection()
            if not selection:
                return

            selected_text = alerts_listbox.get(selection[0])

            # Find and remove the alert
            for alert_id, alert_data in list(self.active_price_alerts.items()):
                if f"{alert_data['type']} {alert_data['threshold']:.2f}" in selected_text:
                    del self.active_price_alerts[alert_id]
                    break

            update_active_alerts()

        def update_active_alerts():
            alerts_listbox.delete(0, tk.END)
            for alert_data in self.active_price_alerts.values():
                alert_text = f"Price {alert_data['type']} {alert_data['threshold']:.2f}"
                alerts_listbox.insert(tk.END, alert_text)

        ttk.Button(active_frame, text="Delete Selected",
                   command=delete_selected_alert).pack()

        update_active_alerts()

    # Window Management Methods
    def open_trading_symbol_window(self):
        """Open trading symbol configuration window"""
        symbol_window = tk.Toplevel(self.master)
        symbol_window.title("Trading Symbol Settings")
        symbol_window.geometry("400x300")
        symbol_window.configure(bg='#1e1e1e')

        # Get current settings
        current_exchange, current_symbol, current_code = get_trading_symbol()

        # Create form
        main_frame = ttk.Frame(symbol_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Exchange:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        exchange_var = tk.StringVar(value=current_exchange)
        exchange_combo = ttk.Combobox(main_frame, textvariable=exchange_var,
                                      values=["MCX", "NSE", "BSE"],
                                      state="readonly", width=30)
        exchange_combo.pack(anchor=tk.W, pady=(0, 15))

        ttk.Label(main_frame, text="Symbol Name:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        symbol_var = tk.StringVar(value=current_symbol)
        symbol_entry = ttk.Entry(main_frame, textvariable=symbol_var, width=32, font=('Arial', 10))
        symbol_entry.pack(anchor=tk.W, pady=(0, 15))

        ttk.Label(main_frame, text="Instrument Code:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        code_var = tk.StringVar(value=current_code)
        code_entry = ttk.Entry(main_frame, textvariable=code_var, width=32, font=('Arial', 10))
        code_entry.pack(anchor=tk.W, pady=(0, 20))

        def save_symbol():
            try:
                exchange = exchange_var.get()
                symbol = symbol_var.get().strip()
                code = code_var.get().strip()

                if not all([exchange, symbol, code]):
                    messagebox.showerror("Error", "All fields are required")
                    return

                save_trading_symbol(exchange, symbol, code)
                self.add_log_message("SUCCESS", f"Trading symbol updated: {exchange} {symbol}")
                messagebox.showinfo("Success", "Trading symbol saved successfully!")
                symbol_window.destroy()

            except Exception as e:
                error_msg = f"Failed to save trading symbol: {str(e)}"
                self.add_log_message("ERROR", error_msg)
                messagebox.showerror("Error", error_msg)

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(anchor=tk.W)

        ttk.Button(button_frame, text="Save", command=save_symbol,
                   style='Blue.TButton').pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(button_frame, text="Cancel",
                   command=symbol_window.destroy).pack(side=tk.LEFT)

    # Utility Methods
    def refresh_chart(self):
        """Force refresh the price chart"""
        self.update_chart()
        self.add_trade_marker()
        self.add_log_message("INFO", "Chart refreshed")

    def refresh_positions(self):
        """Force refresh positions display while keeping selection"""
        # Save current selection
        selection = self.positions_tree.selection()
        selected_values = None
        if selection:
            item = self.positions_tree.item(selection[0])
            selected_values = item["values"]

        # Refresh display
        self.update_positions_display()
        self.update_totals()
        self.add_log_message("INFO", "Positions refreshed")

        # Try to restore selection (by matching values instead of iid, since rows may be recreated)
        if selected_values:
            for iid in self.positions_tree.get_children():
                item = self.positions_tree.item(iid)
                if item["values"] == selected_values:
                    self.positions_tree.selection_set(iid)
                    self.positions_tree.focus(iid)
                    break

    def refresh_history(self):
        """Force refresh history display"""
        self.update_history_display()
        self.add_log_message("INFO", "History refreshed")

    def refresh_settings(self):
        self.load_settings()

    def filter_history(self, event=None):
        """Filter history based on selection"""
        # Implementation for history filtering
        filter_value = self.history_filter.get()
        self.add_log_message("INFO", f"History filtered by: {filter_value}")
        self.refresh_history()

    def export_chart_data(self):
        """Export chart data to CSV"""
        try:
            if not self.price_history:
                messagebox.showwarning("Warning", "No price data to export")
                return

            filename = f"price_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(filename, 'w', newline='') as file:
                file.write("Timestamp,Price\n")
                for i, price in enumerate(self.price_history):
                    timestamp = self.time_history[i].strftime('%Y-%m-%d %H:%M:%S')
                    file.write(f"{timestamp},{price}\n")

            self.add_log_message("SUCCESS", f"Chart data exported to {filename}")
            messagebox.showinfo("Success", f"Data exported to {filename}")

        except Exception as e:
            error_msg = f"Failed to export chart data: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def export_history(self):
        """Export trading history to CSV"""
        try:
            history = fetch_all_transactions_demo()
            if not history:
                messagebox.showwarning("Warning", "No trading history to export")
                return

            filename = f"trading_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(filename, 'w', newline='') as file:
                file.write("ID,Buy Price,Buy Time,Sell Price,Sell Time,Profit Loss,Quantity\n")
                for record in history:
                    line = ','.join([str(field) if field is not None else '' for field in record])
                    file.write(line + '\n')

            self.add_log_message("SUCCESS", f"Trading history exported to {filename}")
            messagebox.showinfo("Success", f"History exported to {filename}")

        except Exception as e:
            error_msg = f"Failed to export history: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def clear_logs(self):
        """Clear the logs display"""
        result = messagebox.askyesno("Confirm", "Clear all logs?")
        if result:
            self.logs_text.delete('1.0', tk.END)
            self.add_log_message("INFO", "Logs cleared")

    def save_logs(self):
        """Save logs to file"""
        try:
            filename = f"trading_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(filename, 'w') as file:
                log_content = self.logs_text.get('1.0', tk.END)
                file.write(log_content)

            self.add_log_message("SUCCESS", f"Logs saved to {filename}")
            messagebox.showinfo("Success", f"Logs saved to {filename}")

        except Exception as e:
            error_msg = f"Failed to save logs: {str(e)}"
            self.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)


class GUILogHandler(logging.Handler):
    """Custom logging handler for GUI display"""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def emit(self, record):
        try:
            msg = self.format(record)
            self.callback(record.levelname, msg)
        except Exception:
            pass


def format_datetime_safely(dt_obj):
    """Safely format datetime objects or strings"""
    if dt_obj is None:
        return "N/A"
    if hasattr(dt_obj, 'strftime'):
        return dt_obj.strftime('%Y-%m-%d %H:%M:%S')
    return str(dt_obj)


# Usage - Replace your existing main.py integration:
if __name__ == "__main__":
    root = tk.Tk()

    trading_event = Event()
    app = ModernTradingGUI(root, trading_event)

    # Your existing trading logic thread can remain the same
    # Just replace TradingGUI with ModernTradingGUI in main.py
    root.mainloop()

