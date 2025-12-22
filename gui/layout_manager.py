# gui/layout_manager.py

import tkinter as tk
from tkinter import ttk
from collections import deque
import logging

class LayoutManager:
    def __init__(self, parent, app_instance, controller):
        self.master = parent
        self.app = app_instance
        self.controller = controller
        self.create_layout()

    def create_layout(self):
        """Create the main application layout"""
        # Main container
        main_container = ttk.Frame(self.master, padding="10")
        main_container.grid(row=0, column=0, sticky="nsew")  # <-- fixes pack/grid clash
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
        ttk.Label(title_frame, text="V2.0 PROD",
                 style='Subtitle.TLabel').pack(side=tk.LEFT, padx=(20, 0))

        # Status indicators
        status_frame = ttk.Frame(header_frame)
        status_frame.grid(row=0, column=1, sticky=tk.E)

        # Connection status
        conn_frame = ttk.LabelFrame(status_frame, text="Connection", padding="2")
        conn_frame.pack(side=tk.RIGHT, padx=(10, 0))
        self.conn_status_label = ttk.Label(conn_frame, textvariable=self.app.connection_status)
        self.conn_status_label.pack()

        # Bot status
        bot_frame = ttk.LabelFrame(status_frame, text="Bot Status", padding="2")
        bot_frame.pack(side=tk.RIGHT, padx=(10, 0))
        self.bot_status_label = ttk.Label(bot_frame, textvariable=self.app.bot_status)
        self.bot_status_label.pack()

        # Last update
        update_frame = ttk.LabelFrame(status_frame, text="Last Update", padding="2")
        update_frame.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(update_frame, textvariable=self.app.last_update).pack()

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

        self.current_price_label = ttk.Label(price_frame, textvariable=self.app.current_price_var, style='Price.TLabel')
        self.current_price_label.pack()
        ttk.Label(price_frame, textvariable=self.app.next_buy_price_var, font=('Liberation Sans', 10)).pack(pady=(5, 0))

        # P&L Display
        pnl_frame = ttk.LabelFrame(sidebar, text="Profit & Loss", padding="10")
        pnl_frame.pack(fill=tk.X, pady=(0, 1))
        ttk.Label(pnl_frame, textvariable=self.app.today_profit_var, font=('Liberation Sans', 12, 'bold')).pack(pady=(5, 0))
        ttk.Label(pnl_frame, textvariable=self.app.total_profit_var, font=('Liberation Sans', 12, 'bold')).pack(pady=(5, 0))

        # Trading Settings
        settings_frame = ttk.LabelFrame(sidebar, text="Trading Settings", padding="5")
        settings_frame.pack(fill=tk.BOTH, pady=(0, 10))

        # --- Dynamic Mode Toggle inside settings_frame ---
        def toggle_dynamic():
            if self.app.dynamic_mode_var.get():
                self.app.dynamic_mode_var.set(False)
                dynamic_toggle.configure(text="Static Mode ON", bg="white", fg="#1976d2")
            else:
                self.app.dynamic_mode_var.set(True)
                dynamic_toggle.configure(text="Dynamic Mode ON", bg="#1976d2", fg="white")

        dynamic_toggle = tk.Button(
            settings_frame,
            text="Dynamic Mode ON" if self.app.dynamic_mode_var.get() else "Static Mode ON",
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
            ("Drop Percentage:", self.app.drop_percentage_var, ""),
            ("Profit Percentage:", self.app.profit_percentage_var, ""),
            ("First Buy Percentage:", self.app.first_buy_percentage_var, ""),
            ("Quantity:", self.app.quantity_var, ""),
            ("Max Purchases:", self.app.max_purchases_var, "")
        ]

        for i, (label, var, suffix) in enumerate(settings_data, start=1):  # start=1 to leave row 0 for toggle
            # Apply Liberation Sans to the main label
            ttk.Label(settings_frame, text=label, font=('Liberation Sans', 10)).grid(row=i, column=0, sticky=tk.W, pady=3)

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
                  command=self.controller.save_settings,
                  style='Blue.TButton').pack(side=tk.LEFT, padx=(0, 10))

        # Bot control buttons
        bot_control_frame = ttk.LabelFrame(sidebar, text="Bot Control", padding="5")
        bot_control_frame.pack(fill=tk.X, pady=(5, 5))

        self.start_button = ttk.Button(bot_control_frame, text="▶ Start Bot",
                                      command=self.controller.start_bot,
                                      style='Success.TButton')
        self.start_button.pack(side=tk.LEFT, padx=(10, 5))

        self.stop_button = ttk.Button(bot_control_frame, text="■ Stop Bot",
                                     command=self.controller.stop_bot,
                                     style='Danger.TButton')
        self.stop_button.pack(side=tk.LEFT)

        # Quick Actions
        actions_frame = ttk.LabelFrame(sidebar, text="Quick Actions", padding="5")
        actions_frame.pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Manual Buy",
                  command=self.controller.manual_buy,
                  style='Success.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Sell All",
                  command=self.controller.sell_all_positions,
                  style='Danger.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Trading Symbol",
                  command=self.app.trading_symbol_dialog.open_trading_symbol_window,
                  style='Info.TButton').pack(fill=tk.X, pady=(0, 1))

        ttk.Button(actions_frame, text="Price Alerts",
                  command=self.app.open_alerts_window,
                  style='Info.TButton').pack(fill=tk.X)

        return sidebar

    def create_main_content(self, parent):
        """Create main content area with tabs"""
        # Create notebook inside main container
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=1, column=1, sticky="nsew", padx=(1, 0), pady=(0, 0))

        # Pass notebook as parent for each tab
        self.app.notebook = self.notebook

    def create_status_bar(self, parent):
        """Create status bar at bottom"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=3, column=0, columnspan=2, sticky="we", pady=(0, 0))
        status_frame.columnconfigure(0, weight=1)

        # Status message
        self.status_var = tk.StringVar(value="Ready - Trading Bot Initialized")
        ttk.Label(status_frame, textvariable=self.status_var).grid(row=0, column=0, sticky=tk.W)

        # Version info
        ttk.Label(status_frame, text="v2.0.0 Prod",
                 font=('Arial', 8)).grid(row=0, column=2, sticky=tk.E)
