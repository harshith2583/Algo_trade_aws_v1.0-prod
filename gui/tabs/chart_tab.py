# gui/tabs/chart_tab.py
import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
import matplotlib.dates as mdates
from datetime import datetime
from collections import deque


class ChartTab:
    def __init__(self, notebook, app_instance):
        self.notebook = notebook
        self.app = app_instance
    def create_chart_tab(self):
        """Create live price chart tab"""
        chart_frame = ttk.Frame(self.notebook)
        chart_frame.grid(row=0, column=0, sticky="nsew")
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

    def update_chart(self):
        """Update the price chart"""
        if len(self.app.price_history) > 1:
            # Update price line
            self.price_line.set_data(list(self.app.time_history), list(self.app.price_history))

            # Adjust axes
            if self.app.time_history:
                self.ax.set_xlim(self.app.time_history[0], self.app.time_history[-1])
                price_min = min(self.app.price_history) * 0.998
                price_max = max(self.app.price_history) * 1.002
                self.ax.set_ylim(price_min, price_max)

            # Refresh chart
            self.fig.canvas.draw_idle()

    def refresh_chart(self):
        """Force refresh the price chart"""
        self.app.update_chart()
        self.add_trade_marker()
        self.app.add_log_message("INFO", "Chart refreshed")

    def export_chart_data(self):
        """Export chart data to CSV"""
        try:
            if not self.app.price_history:
                messagebox.showwarning("Warning", "No price data to export")
                return

            filename = f"price_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(filename, 'w', newline='') as file:
                file.write("Timestamp,Price\n")
                for i, price in enumerate(self.price_history):
                    timestamp = self.app.time_history[i].strftime('%Y-%m-%d %H:%M:%S')
                    file.write(f"{timestamp},{price}\n")

            self.app.add_log_message("SUCCESS", f"Chart data exported to {filename}")
            messagebox.showinfo("Success", f"Data exported to {filename}")

        except Exception as e:
            error_msg = f"Failed to export chart data: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)