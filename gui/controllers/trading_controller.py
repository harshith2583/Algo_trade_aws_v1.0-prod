# gui/controllers/trading_controller.py

import tkinter as tk
from tkinter import messagebox

from db_utils import (
    fetch_user_settings,
    save_user_settings,
    store_manual_action
)

from trade_logic import execute_buy_logic, execute_sell_logic
from db_utils import fetch_open_buy_transactions
from websocket_utils import get_current_price

class TradingController:
    def __init__(self, app_instance):
        self.app = app_instance

    def save_settings(self):
        """Save trading settings"""
        try:
            # Validate settings - Access variables from the app instance
            drop_pct = self.app.drop_percentage_var.get()
            profit_pct = self.app.profit_percentage_var.get()
            first_buy_pct = self.app.first_buy_percentage_var.get()
            quantity = self.app.quantity_var.get()
            max_purchases = self.app.max_purchases_var.get()

            if not (0 < drop_pct < 100 and 0 < profit_pct < 100 and 0 < first_buy_pct < 100):
                messagebox.showerror("Error", "Percentage values must be between 0 and 100")
                return

            if max_purchases <= 0:
                messagebox.showerror("Error", "Max purchases must be greater than 0")
                return

            # Save to database
            save_user_settings(drop_pct, profit_pct, first_buy_pct, max_purchases, quantity)

            # Update status - Access status_var from layout_manager
            self.app.layout_manager.status_var.set("Settings saved successfully")
            self.app.add_log_message("SUCCESS", "Trading settings updated")
            messagebox.showinfo("Success", "Settings saved successfully!")

        except Exception as e:
            error_msg = f"Failed to save settings: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def start_bot(self):
        """Start the trading bot"""
        try:
            self.app.bot_started = True  # mark as started
            self.app.bot_status.set("Running")
            self.app.trading_event.set()
            self.app.layout_manager.start_button.configure(state="disabled")
            self.app.layout_manager.stop_button.configure(state="normal")
            self.app.layout_manager.status_var.set("Trading bot started")
            self.app.add_log_message("SUCCESS", "Trading bot started")

        except Exception as e:
            error_msg = f"Failed to start bot: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def stop_bot(self):
        """Stop the trading bot"""
        try:
            self.app.bot_status.set("Stopped")
            self.app.trading_event.clear()
            self.app.layout_manager.start_button.configure(state="normal")
            self.app.layout_manager.stop_button.configure(state="disabled")
            self.app.layout_manager.status_var.set("Trading bot stopped")
            self.app.add_log_message("INFO", "Trading bot stopped")

        except Exception as e:
            error_msg = f"Failed to stop bot: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)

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

            # Update status
            self.app.layout_manager.status_var.set(f"Manual buy executed at {current_price:.2f}")
            self.app.add_log_message("SUCCESS", f"Manual buy executed at {current_price:.2f}")

        except Exception as e:
            error_msg = f"Manual buy failed: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def sell_all_positions(self):
        """Sell all open positions"""
        try:
            positions = fetch_open_buy_transactions()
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
                    self.app.add_log_message("ERROR", f"Failed to sell position {buy_id}: {str(e)}")

            # Update status
            self.app.layout_manager.status_var.set(f"Sold {sold_count}/{len(positions)} positions")
            self.app.add_log_message("SUCCESS", f"Sold {sold_count} positions")

        except Exception as e:
            error_msg = f"Failed to sell positions: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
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
                self.app.add_log_message("SUCCESS", f"Sold position #{buy_id} at {current_price:.2f}")
            else:
                messagebox.showerror("Error", "Could not find order ID for position")

        except Exception as e:
            error_msg = f"Failed to sell position: {str(e)}"
            self.app.add_log_message("ERROR", error_msg)
            messagebox.showerror("Error", error_msg)

    def refresh_settings(self):
        """Refresh settings from database"""
        self.app.load_settings()
