# updated_main.py - Updated main file to use the modern GUI
# Replace your existing main.py with this version

# !/usr/bin/env python3

import time
import logging
import tkinter as tk
import threading
from decimal import Decimal
from websocket_utils import setup_websocket, set_ltp_mode, get_current_price, enctoken
from gui.trading_app import ModernTradingGUI  # Import the new modern GUI
from trade_logic import execute_trade_logic
from db_utils import fetch_user_settings, store_current_price


def initialize_log():
    """Initialize logging configuration."""
    logging.basicConfig(
        filename='trading_log.log',
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Also log to console
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    console.setFormatter(formatter)
    logging.getLogger('').addHandler(console)

    logging.info('Advanced Trading Bot Started - Logging initialized.')


def main():
    """Main function to start the advanced trading bot"""

    # Initialize logging
    initialize_log()

    try:
        # Set up WebSocket connection
        logging.info("Setting up WebSocket connection...")
        kws = setup_websocket(enctoken)
        set_ltp_mode(kws)
        logging.info("WebSocket connection established successfully")

    except Exception as e:
        logging.error(f"Failed to setup WebSocket: {str(e)}")
        # Continue anyway, GUI can handle connection issues

    # Create trading event for bot control
    trading_event = threading.Event()

    # Initialize the Modern Tkinter GUI
    root = tk.Tk()

    # Set application icon (if you have one)
    try:
        root.iconbitmap('stock.ico')
        pass
    except:
        pass

    # Initialize the modern GUI
    logging.info("Initializing Modern Trading GUI...")
    app = ModernTradingGUI(root, trading_event)


    def enhanced_trading_logic():
        """Enhanced trading logic loop with better error handling"""
        last_trade_time = 0
        trade_interval = 5  # Check every 5 seconds
        error_count = 0
        max_errors = 10

        logging.info("Trading logic thread started")

        while True:
            try:
                # Wait until the user starts the bot
                trading_event.wait()

                current_time = time.time()

                # Execute trading logic at set intervals
                if current_time - last_trade_time >= trade_interval:
                    # Fetch current price safely
                    current_price_raw = get_current_price()  # e.g., from API or DB
                    if current_price_raw is None:
                        logging.warning("Failed to fetch current price")
                        time.sleep(1)
                        continue

                    current_price = Decimal(str(current_price_raw))
                    store_current_price(current_price)

                    if current_price > 0:

                        drop_percentage, profit_percentage, first_buy_percentage, max_purchases, quantity = \
                            fetch_user_settings()

                        # Convert them into Decimal/int types for calculations
                        drop_percentage = Decimal(str(drop_percentage))
                        profit_percentage = Decimal(str(profit_percentage))
                        first_buy_percentage = Decimal(str(first_buy_percentage))
                        max_purchases = int(max_purchases)
                        quantity = int(quantity)

                        # Validate settings
                        if all([drop_percentage > 0, profit_percentage > 0,
                                first_buy_percentage > 0, quantity > 0, max_purchases > 0]):

                            # Execute trading logic
                            execute_trade_logic(
                                current_price,
                                drop_percentage,
                                profit_percentage,
                                first_buy_percentage,
                                max_purchases,
                                quantity
                            )

                            last_trade_time = current_time
                            error_count = 0  # Reset error count on success

                        else:
                            logging.warning("Invalid trading settings - skipping trade logic")
                    else:
                        logging.warning("Invalid current price - skipping trade logic execution")

                # Small sleep to prevent excessive CPU usage
                time.sleep(1)

            except Exception as e:
                error_count += 1
                logging.error(f"Trading logic error ({error_count}/{max_errors}): {str(e)}")

                # If too many errors, pause for longer
                if error_count >= max_errors:
                    logging.critical("Too many trading logic errors - pausing for 60 seconds")
                    time.sleep(60)
                    error_count = 0
                else:
                    time.sleep(10)  # Short pause on error

    # Start the enhanced trading logic in a separate thread
    trading_thread = threading.Thread(target=enhanced_trading_logic, name="TradingLogic")
    trading_thread.daemon = True
    trading_thread.start()

    # Handle graceful shutdown
    def on_closing():
        """Handle application shutdown"""
        logging.info("Shutting down Trading Bot...")
        try:
            # Stop the trading bot
            trading_event.clear()

            # Close WebSocket connection if it exists
            if 'kws' in locals():
                kws.close()

            logging.info("Trading Bot shutdown complete")
        except Exception as e:
            logging.error(f"Error during shutdown: {str(e)}")
        finally:
            root.quit()
            root.destroy()

    # Set close handler
    root.protocol("WM_DELETE_WINDOW", on_closing)

    # Log startup completion
    logging.info("Advanced Trading Bot GUI started successfully")

    # Start the Tkinter main loop
    try:
        root.mainloop()
    except KeyboardInterrupt:
        logging.info("Keyboard interrupt received - shutting down...")
        on_closing()
    except Exception as e:
        logging.error(f"GUI error: {str(e)}")
        on_closing()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logging.critical(f"Fatal error: {str(e)}")
        print(f"Fatal error occurred: {str(e)}")
        input("Press Enter to exit...")  # Keep console open to see error
