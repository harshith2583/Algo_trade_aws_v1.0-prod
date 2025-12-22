# gui/tabs/history_tab.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from tkcalendar import DateEntry
from db_utils import fetch_all_transactions
from utils.gui_helpers import format_datetime_safely
import logging

class HistoryTab:
    def __init__(self, notebook, app_instance):
        self.notebook = notebook
        self.app = app_instance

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

        columns = ('Order IDs', 'Date', 'Buy Price', 'Sell Price', 'Quantity', 'P&L',
                   'Duration')
        self.history_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=12)

        col_widths = {'Order IDs': 150, 'Date': 150, 'Buy Price': 100, 'Sell Price': 100,
                      'Quantity': 80, 'P&L': 100, 'Duration': 120}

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

    def update_history_display(self):
        """Update trade history display"""
        try:
            # Clear existing items
            for item in self.history_tree.get_children():
                self.history_tree.delete(item)

            # Fetch history data
            history = fetch_all_transactions()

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
                    f"#{tx_id}",
                    sell_time or buy_time,
                    f"{buy_price:.2f}" if buy_price else "N/A",
                    f"{sell_price:.2f}" if sell_price else "N/A",
                    f"{quantity}",  # Quantity
                    pnl_str,
                    duration
                ))

            # Update stats
            max_profit = max(profits) if profits else 0.0
            min_profit = min(profits) if profits else 0.0
            self.update_trading_statistics(total_trades, total_profit,
                                           max_profit, min_profit, total_quantity)

        except Exception as e:
            logging.error(f"History update error: {str(e)}")
            self.app.add_log_message(f"History update error: {str(e)}", "ERROR")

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
Per Quantity Average: {quantity_avg:.2f}
Max Profit Trade: {max_profit:.2f}
Min Profit Trade: {min_profit:.2f}
            """

            self.stats_text.delete('1.0', tk.END)
            self.stats_text.insert('1.0', stats_text)

        except Exception as e:
            self.app.add_log_message(f"Statistics update error: {str(e)}", "WARNING")
            print(str(e))

    def refresh_history(self):
        """Force refresh history display"""
        self.update_history_display()
        self.app.add_log_message("INFO", "History refreshed")

    def filter_history(self, event=None):
        """Filter history based on selection"""
        # Implementation for history filtering
        filter_value = self.history_filter.get()
        self.app.add_log_message("INFO", f"History filtered by: {filter_value}")
        self.refresh_history()

    def export_history(self):
        """Export trading history to CSV"""
        try:
            history = fetch_all_transactions()
            if not history:
                messagebox.showwarning("Warning", "No trading history to export")
                return

            filename = f"trading_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(filename, 'w', newline='') as file:
                file.write("ID,Buy Price,Buy Time,Sell Price,Sell Time,Profit Loss,Quantity\n")
                for record in history:
                    line = ','.join([str(field) if field is not None else '' for field in record])
                    file.write(line + '\n')

            self.app.add_log_message("SUCCESS", f"Trading history exported to {filename}")
            messagebox.showinfo("Success", f"History exported to {filename}")

        except Exception as e:
            error_msg = f"Failed to export history: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)
