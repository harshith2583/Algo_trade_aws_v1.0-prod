# main.py
# !/usr/bin/env python3
import time
import logging
import tkinter as tk
import threading
from websocket_utils import setup_websocket, set_ltp_mode, get_current_price, enctoken
from trading_gui import TradingGUI
from trade_logic import execute_trade_logic


def initialize_log():
    """Initialize logging configuration."""
    logging.basicConfig(
        filename='trading_log.log',
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
    )
    logging.info('Logging initialized.')


def main():    # Set up WebSocket
    kws = setup_websocket(enctoken)
    set_ltp_mode(kws)

    # Create an event to control when the trading logic starts
    trading_event = threading.Event()

    # Initialize the Tkinter GUI
    root = tk.Tk()
    app = TradingGUI(root, trading_event)

    def trading_logic():
        last_trade_time = 0
        trade_interval = 5
        while True:
            # Wait until the user saves the settings
            trading_event.wait()

            current_time = time.time()

            # Execute trading logic at set intervals
            if current_time - last_trade_time >= trade_interval:
                current_price = get_current_price()

                if current_price > 0:
                    drop_percentage = app.drop_percentage_var.get()
                    profit_percentage = app.profit_percentage_var.get()
                    first_buy_percentage = app.first_buy_percentage_var.get()
                    max_purchases = app.max_purchases_var.get()

                    # Execute trade logic with updated settings
                    execute_trade_logic(current_price, drop_percentage, profit_percentage, first_buy_percentage,
                                        max_purchases)
                    last_trade_time = current_time
                else:
                    print("Invalid current price. Skipping trade logic execution.")

            time.sleep(1)

            # Start the trading logic in a separate thread

    trading_thread = threading.Thread(target=trading_logic)
    trading_thread.daemon = True
    trading_thread.start()
    # Start the Tkinter main loop
    root.mainloop()


if __name__ == "__main__":
    initialize_log()
    main()