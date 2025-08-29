#trading_gui.pu

import tkinter as tk
from tkinter import messagebox, ttk
from db_utils import (
    fetch_open_buy_transactions,
    fetch_all_transactions  ,  # Add this to fetch all transactions
    fetch_user_settings,
    save_user_settings,
    fetch_buy_price,
    get_trading_symbol,
    save_trading_symbol,
    get_profit

)
from websocket_utils import get_current_price
from datetime import datetime
from decimal import Decimal
from trade_logic import execute_buy_logic, execute_sell_logic
from threading import Event

class TradingGUI:
    def __init__(self, master, trading_event):
        self.master = master
        self.master.title("Trading Application")

        # Pass an event object to signal trading start
        self.trading_event = trading_event

        # Current Price Label
        self.current_price_var = tk.StringVar()
        self.current_price_var.set("Fetching price...")
        self.price_label = tk.Label(master, textvariable=self.current_price_var)
        self.price_label.grid(row=0, column=0, padx=10, pady=10)

        self.today_profit_var = tk.StringVar()
        self.all_profit_var = tk.StringVar()

        tk.Label(master, textvariable=self.today_profit_var).grid(row=0, column=1, padx=1, pady=1)
        tk.Label(master, textvariable=self.all_profit_var).grid(row=1, column=1, padx=1, pady=1)

        self.update_profit_labels()

        # Settings Inputs
        self.drop_percentage_var = tk.DoubleVar()
        self.profit_percentage_var = tk.DoubleVar()
        self.first_buy_percentage_var = tk.DoubleVar()
        self.max_purchases_var = tk.IntVar()

        tk.Label(master, text="Drop Percentage:").grid(row=2, column=0)
        tk.Entry(master, textvariable=self.drop_percentage_var).grid(row=2, column=1)

        tk.Label(master, text="Profit Percentage:").grid(row=3, column=0)
        tk.Entry(master, textvariable=self.profit_percentage_var).grid(row=3, column=1)

        tk.Label(master, text="First Buy Percentage:").grid(row=4, column=0)
        tk.Entry(master, textvariable=self.first_buy_percentage_var).grid(row=4, column=1)

        tk.Label(master, text="Max Purchases:").grid(row=5, column=0)
        tk.Entry(master, textvariable=self.max_purchases_var).grid(row=5, column=1)

        # Save Settings Button
        self.save_button = tk.Button(master, text="Save Settings", command=self.save_settings)
        self.save_button.grid(row=6, column=0, columnspan=2, pady=10)

        # Buy Button
        self.buy_button = tk.Button(master, text="Buy Now", command=self.buy_transaction, bg='green', fg='white')
        self.buy_button.grid(row=7, column=1, columnspan=2, pady=10)

        # Transaction History Treeview
        self.transaction_frame = tk.Frame(master)
        self.transaction_frame.grid(row=8, column=0, columnspan=2, pady=10)

        # Create Treeview widget to display open buy transactions
        self.columns = ('Buy ID', 'Buy Price', 'Buy Time', 'sellable_price', 'expected_profit_loss')
        self.tree = ttk.Treeview(self.transaction_frame, columns=self.columns, show='headings')

        # Define column headings
        for col in self.columns:
            self.tree.heading(col, text=col)

        # Pack the treeview widget
        self.tree.pack(padx=10, pady=10)

        # Sell Transaction Button
        self.sell_button = tk.Button(master, text="Sell", command=self.sell_transaction, bg='red', fg='white')
        self.sell_button.grid(row=9, column=0, columnspan=2, pady=10)

        # Show All Transactions Button
        self.show_transactions_button = tk.Button(master, text="Show Transactions", command=self.show_all_transactions, bg='blue', fg='white')
        self.show_transactions_button.grid(row=10, column=0, columnspan=2, pady=10)

        # Load initial settings and transactions
        self.load_settings()
        self.load_transactions()

        # Start fetching and updating the current price
        self.update_current_price()

        # Automatically refresh transactions every 10 seconds
        self.schedule_transaction_refresh()

        self.buy_price_var = tk.StringVar()
        self.buy_price_var.set("Fetching buy price...")  # Initial state

        self.buy_price_label = tk.Label(master, textvariable=self.buy_price_var)
        self.buy_price_label.grid(row=1, column=0, padx=1, pady=1)

        self.update_buy_price()
        self.settings_saved = False

        self.master.after(10000, self.check_settings_and_start)  # 10000 ms = 10 seconds

        # Menu
        menu_bar = tk.Menu(self.master)
        settings_menu = tk.Menu(menu_bar, tearoff=0)
        settings_menu.add_command(label="Trading Symbol", command=self.open_trading_symbol_window)
        menu_bar.add_cascade(label="Settings", menu=settings_menu)
        self.master.config(menu=menu_bar)

    def update_buy_price(self):
        """Fetch and update the buy price label dynamically."""
        buy_price = fetch_buy_price()  # Fetch from database

        if buy_price is not None:
            self.buy_price_var.set(f"Next Buy Price: {buy_price}")
        else:
            self.buy_price_var.set("Buy price not available")  # If no buy price exists

        self.master.after(100, self.update_buy_price)

    def load_settings(self):
        settings = fetch_user_settings()
        self.drop_percentage_var.set(settings[0])
        self.profit_percentage_var.set(settings[1])
        self.first_buy_percentage_var.set(settings[2])
        self.max_purchases_var.set(settings[3])
        self.trading_event.set()
    def save_settings(self):
        drop_percentage = self.drop_percentage_var.get()
        profit_percentage = self.profit_percentage_var.get()
        first_buy_percentage = self.first_buy_percentage_var.get()
        max_purchases = self.max_purchases_var.get()

        current_price = get_current_price()

        if current_price is None:
            messagebox.showerror("Error", "Failed to fetch the current price.")
            return

        save_user_settings(drop_percentage, profit_percentage, first_buy_percentage, max_purchases)
        self.settings_saved = True
        messagebox.showinfo("Success", "Settings saved successfully!")

    def check_settings_and_start(self):
        if not self.settings_saved:
            # Settings were NOT saved within 10 seconds
            # You can start your trading logic here or trigger relevant function
            print("Settings not saved in 10 seconds, starting trading automatically.")
            self.trading_event.set()  # or call your start trading function
        else:
            print("Settings saved, no need to auto-start.")

    def load_transactions(self):
        """Load open buy transactions from the database and update the tree view."""
        transactions =  fetch_open_buy_transactions()
        # Clear the Treeview before loading new transactions
        for row in self.tree.get_children():
            self.tree.delete(row)

        # Populate the treeview with transactions
        for transaction in transactions:
            self.add_transaction_row(transaction)

    def add_transaction_row(self, transaction):
        buy_id = transaction[0]
        buy_price = Decimal(transaction[1])
        buy_time = transaction[2]
        sellable_price = transaction[3]
        expected_profit_loss = transaction[4]
        buy_order_id=transaction[5]


        # Insert the row into the Treeview
        self.tree.insert('', 'end', values=(buy_id, buy_price, buy_time, sellable_price, expected_profit_loss, buy_order_id))

    def buy_transaction(self):
        current_price = get_current_price()

        if current_price is None:
            messagebox.showerror("Error", "Failed to fetch the current price.")
            return

        buy_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Fetch user settings to get profit_percentage
        user_settings = fetch_user_settings()  # Fetching user settings from the database
        drop_percentage, profit_percentage, first_buy_percentage, max_purchases = user_settings
        execute_buy_logic(current_price,profit_percentage)

        # Reload transactions from the database and update the Treeview
        self.load_transactions()

        messagebox.showinfo("Success", f"Bought at price: {current_price}")
        self.update_buy_price()  # Update buy price after buying

    def sell_transaction(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a transaction to sell.")
            return

        # Get the selected item's values
        values = self.tree.item(selected_item, 'values')
        buy_id = values[0]
        buy_price = Decimal(values[1])
        buy_order_id = values[5]# Ensure this is a Decimal
        current_price = Decimal(get_current_price())  # Convert sell price to Decimal

        if current_price is None:
            messagebox.showerror("Error", "Failed to fetch the current price.")
            return

        # Call the execute_sell_logic
        execute_sell_logic(buy_id, buy_price, values[2], current_price , buy_order_id)

        # Update transaction display after selling
        self.load_transactions()
        current_price=round(current_price,2)
        # Show success message
        messagebox.showinfo("Success", f"Sold transaction {buy_id} at price: {current_price}")

    def show_all_transactions(self):
        """Create a new window to display all transactions (open and closed)."""
        all_transactions = fetch_all_transactions()  # Correct function call to fetch all transactions

        # Create a new window for showing all transactions
        new_window = tk.Toplevel(self.master)
        new_window.title("All Transactions")

        # Create a Treeview widget to display all transactions
        columns = ('Transaction ID', 'Buy Price', 'Buy Time', 'Sell Price', 'Sell Time', 'Profit/Loss')
        all_transactions_tree = ttk.Treeview(new_window, columns=columns, show='headings')

        # Define column headings
        for col in columns:
            all_transactions_tree.heading(col, text=col)

        # Populate the Treeview with all transactions
        for transaction in all_transactions:
            transaction_id = transaction[0]
            buy_price = transaction[1]
            buy_time = transaction[2]
            sell_price = transaction[3]
            sell_time = transaction[4]
            profit_loss = transaction[5]
            all_transactions_tree.insert('', 'end', values=(
            transaction_id, buy_price, buy_time, sell_price, sell_time, profit_loss))

        all_transactions_tree.pack(padx=10, pady=10)

    def update_current_price(self):
        """Fetch the current price and update the label."""
        current_price = get_current_price()
        current_price=round(current_price,2)

        if current_price is not None:
            self.current_price_var.set(f"Current Price: {current_price}")
        else:
            self.current_price_var.set("Failed to fetch price")

        # Re-run this method after 5 seconds
        self.master.after(1000, self.update_current_price)

    def schedule_transaction_refresh(self):
        """Schedule the transaction tree to refresh every 10 seconds."""
        self.load_transactions()  # Refresh transactions
        self.master.after(10000, self.schedule_transaction_refresh)  # Re-run after 10 seconds

    def open_trading_symbol_window(self):
            win = tk.Toplevel(self.master)
            win.title("Trading Symbol Settings")
            win.geometry("300x200")

            current_exchange, current_symbol, current_code = get_trading_symbol()

            tk.Label(win, text="Exchange:").pack(pady=5)
            exchange_var = tk.StringVar(value=current_exchange)
            exchange_menu = ttk.Combobox(win, textvariable=exchange_var, values=["MCX", "NSE", "BSE", "NCDEX"])
            exchange_menu.pack()

            tk.Label(win, text="Symbol Name:").pack(pady=5)
            symbol_var = tk.StringVar(value=current_symbol)
            tk.Entry(win, textvariable=symbol_var).pack()

            tk.Label(win, text="Instrument Code:").pack(pady=5)
            code_var = tk.StringVar(value=current_code)
            tk.Entry(win, textvariable=code_var).pack()

            tk.Button(
                win, text="Save",
                command=lambda: [save_trading_symbol(exchange_var.get(), symbol_var.get(), code_var.get()),
                                 messagebox.showinfo("Saved", "Trading symbol saved!"),
                                 win.destroy()]
            ).pack(pady=10)

    def update_profit_labels(self):
        today_profit = get_profit("today")
        all_profit = get_profit("all")

        self.today_profit_var.set(f"Today's Profit: {today_profit}")
        self.all_profit_var.set(f"All-Time Profit: {all_profit}")

        self.master.after(10000, self.update_profit_labels)  # refresh every 10s


# Main execution
if __name__ == "__main__":
    root = tk.Tk()
    trading_event = Event()  # threading.Event, not tkinter.Event
    app = TradingGUI(root, trading_event)
    root.mainloop()

