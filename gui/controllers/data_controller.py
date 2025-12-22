# gui/controllers/data_controller.py

import threading
import logging
import time
from datetime import datetime, timedelta
from websocket_utils import get_current_price
from db_utils import store_current_price, get_profit, fetch_buy_price
from gui.controllers.trading_controller import TradingController

class DataController:
    def __init__(self, app_instance):
        self.app = app_instance

        self.schedule_settings_refresh()

    def price_update_loop(self):
        """Background thread to fetch price updates"""
        while True:
            try:
                current_price = get_current_price()
                if current_price and current_price > 0:
                    now = datetime.now()
                    current_price_float = float(current_price)

                    # Put structured update in queue (UI thread will consume)
                    self.app.ui_queue.put({
                        "price": current_price_float,
                        "timestamp": now
                    })

                    # Alerts can still be checked here, since they are non-UI
                    if hasattr(self, 'check_price_alerts'):
                        self.check_price_alerts(current_price_float)

                    self.connection_ok = True
                else:
                    self.connection_ok = False

            except Exception as e:
                self.connection_ok = False
                # Use app logging instead of direct logging
                if hasattr(self.app, 'add_log_message'):
                    self.app.add_log_message("ERROR", f"Price update error: {str(e)}")
                else:
                    print(f"Price update error: {str(e)}")

            time.sleep(1)  # update every second

    def update_ui(self):
        """Update UI elements periodically (runs in main Tkinter loop)"""
        try:
            # Initialize variables
            latest_price = None
            now = None

            # --- Process items from queue ---
            while not self.app.ui_queue.empty():
                update_data = self.app.ui_queue.get_nowait()
                latest_price = update_data["price"]
                now = update_data["timestamp"]

                # Store current price and add to history
                store_current_price(latest_price)
                self.app.price_history.append(latest_price)
                self.app.time_history.append(now)

                # Update current price display
                self.app.current_price_var.set(f"{latest_price:.2f}")

                # Update connection status
                self.app.connection_status.set("Connected")
                self.app.last_update.set(now.strftime("%H:%M:%S"))

            # --- Update UI even if no new price ---
            if self.app.price_history:
                latest_price = self.app.price_history[-1]

                # Update chart tab
                if hasattr(self.app, 'chart_tab') and hasattr(self.app.chart_tab, 'update_chart'):
                    self.app.chart_tab.update_chart()

                # Update price color based on trend
                if len(self.app.price_history) >= 2:
                    prev_price = self.app.price_history[-2]
                    color = "#00ff00" if latest_price >= prev_price else "#ff0000"

                    # Update price label color if it exists
                    if hasattr(self.app, 'layout_manager') and hasattr(self.app.layout_manager, 'current_price_label'):
                        self.app.layout_manager.current_price_label.config(foreground=color)

            # Update profit display
            today_profit = get_profit("today")
            total_profit = get_profit("all")
            self.app.today_profit_var.set(f"Today: {today_profit:.2f}")
            self.app.total_profit_var.set(f"Total: {total_profit:.2f}")

            # Update next buy price
            try:
                next_buy = fetch_buy_price()
                if next_buy:
                    self.app.next_buy_price_var.set(f"Next Buy: {next_buy:.2f}")
                else:
                    self.app.next_buy_price_var.set("Next Buy: N/A")
            except:
                self.app.next_buy_price_var.set("Next Buy: N/A")

            # Update positions display
            if hasattr(self.app, 'positions_tab') and hasattr(self.app.positions_tab, 'update_positions_display'):
                self.app.positions_tab.update_positions_display()

            if hasattr(self.app, 'positions_tab') and hasattr(self.app.positions_tab, 'update_totals'):
                self.app.positions_tab.update_totals()

            if hasattr(self.app, 'history_tab') and hasattr(self.app.history_tab, 'update_history_display'):
                self.app.history_tab.update_history_display()

        except Exception as e:
            # Use app logging instead of direct logging
            if hasattr(self.app, 'add_log_message'):
                self.app.add_log_message("ERROR", f"UI update error: {str(e)}")
            else:
                print(f"UI update error: {str(e)}")

        # Schedule next update (2 seconds)
        self.app.master.after(1000, self.update_ui)

    def schedule_settings_refresh(self):
        """Schedule periodic settings refresh every 15 seconds"""
        try:
            # Call the refresh_settings method
            self.app.trading_controller.refresh_settings()
        except Exception as e:
            # Handle any errors during settings refresh
            if hasattr(self.app, 'add_log_message'):
                self.app.add_log_message("ERROR", f"Settings refresh error: {str(e)}")
            else:
                print(f"Settings refresh error: {str(e)}")
        finally:
            # Schedule next refresh in 15 seconds (15000 ms)
            self.app.master.after(15000, self.schedule_settings_refresh)

    def check_price_alerts(self, current_price):
        """Check if any price alerts should be triggered"""
        # Placeholder for price alerts functionality
        pass
