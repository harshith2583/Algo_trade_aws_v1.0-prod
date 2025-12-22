# gui/tabs/positions_tab.py - FULLY CORRECTED

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
from db_utils import fetch_open_buy_transactions, update_sellable_price_in_db, store_manual_action
from utils.gui_helpers import format_datetime_safely
import logging
from decimal import Decimal
from websocket_utils import get_current_price

class PositionsTab:
    def __init__(self, notebook, app_instance):
        self.notebook = notebook
        self.app = app_instance
        self.positions_tree = None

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
        columns = ('ID', 'Buy Price', 'Quantity', 'Expected P&L', 'Target Price', 'Buy Time')
        self.positions_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=10)

        # ✅ FIX #1: ADD ROW HEIGHT CONFIGURATION (was missing!)
        style = ttk.Style()
        style.configure("Treeview", rowheight=22, font=('Arial', 10))
        style.configure("Treeview.Heading", font=('Arial', 10, 'bold'))

        # ✅ FIX #2: CORRECTED COLUMN WIDTHS (was too narrow and had wrong keys)
        col_widths = {
            'ID': 80,
            'Buy Price': 140,
            'Quantity': 100,
            'Expected P&L': 150,
            'Target Price': 140,
            'Buy Time': 180
        }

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
            positions = fetch_open_buy_transactions()
            current_price = self.app.price_history[-1] if self.app.price_history else 0

            # Configure tags once
            self.positions_tree.tag_configure("green", foreground="green")
            self.positions_tree.tag_configure("red", foreground="red")
            self.positions_tree.tag_configure("black", foreground="black")

            for pos in positions:
                buy_id, buy_price, buy_time, sellable_price, expected_pnl, quantity = pos[0], pos[1], pos[2], pos[3], pos[4], pos[5]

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
        total_trades = len(rows)

        for row_id in rows:
            row = self.positions_tree.item(row_id)['values']
            buy_price_str = str(row[1]).replace('', '').replace(',', '').strip()
            qty_str = str(row[2]).replace(',', '').strip()

            try:
                buy_price = float(buy_price_str)
                qty = int(qty_str)
            except ValueError:
                continue

            total_qty += qty
            total_cost += buy_price * qty

        avg_price = total_cost / total_qty if total_qty > 0 else 0
        self.total_quantity_var.set(total_qty)
        self.avg_buy_price_var.set(round(avg_price, 2))
        self.total_trades_var.set(total_trades)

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
            positions = fetch_open_buy_transactions()
            for pos in positions:
                if pos[0] == buy_id:
                    break

            if buy_id:
                store_manual_action(f"SELL_ONE:{buy_id}")
                self.app.add_log_message("SUCCESS", f"Sold position #{buy_id} at {current_price:.2f}")
            else:
                messagebox.showerror("Error", "Could not find order ID for position")

        except Exception as e:
            error_msg = f"Failed to sell position: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def refresh_positions(self):
        """Force refresh positions display while keeping selection"""
        selection = self.positions_tree.selection()
        selected_values = None
        if selection:
            item = self.positions_tree.item(selection[0])
            selected_values = item["values"]

        self.update_positions_display()
        self.update_totals()
        self.app.add_log_message("INFO", "Positions refreshed")

    def view_position_details(self):
        """View detailed information about selected position"""
        selection = self.positions_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a position to view")
            return

        try:
            item = self.positions_tree.item(selection[0])
            values = item['values']
            details = f"""Position Details:
ID: {values[0]}
Buy Price: {values[1]}
Quantity: {values[2]}
Expected P&L: {values[3]}
Buy Time: {values[5]}
Target Price: {values[4]}"""
            messagebox.showinfo("Position Details", details)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to show position details: {str(e)}")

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

            # ✅ FIX #3: ADDED CLOSING PARENTHESIS (was missing!)
            new_target_price = simpledialog.askfloat(
                "Update Target Price",
                f"Enter new target price for position ID {buy_id}:",
                minvalue=0.01
            )

            if new_target_price is None:
                return

            new_target_price = Decimal(str(new_target_price))
            buy_price = Decimal(str(buy_price))

            # Update database
            update_sellable_price_in_db(buy_id, new_target_price, buy_price, quantity)

            # Refresh Treeview to reflect changes
            self.refresh_positions()

            messagebox.showinfo("Success", f"Target price updated to {new_target_price} for position ID {buy_id}")
            self.app.add_log_message("SUCCESS", f"Target Price Updated #{buy_id} at {new_target_price:.2f}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to update target price: {str(e)}")
