# gui/dialogs/trading_symbol_dialog.py
import tkinter as tk
from tkinter import ttk, messagebox
from db_utils import get_trading_symbol, save_trading_symbol

class TradingSymbolDialog:
    def __init__(self, parent, app_instance):
        self.parent = parent
        self.app = app_instance

    def open_trading_symbol_window(self):
        """Open trading symbol configuration window"""
        symbol_window = tk.Toplevel(self.parent)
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
                self.app.add_log_message("SUCCESS", f"Trading symbol updated: {exchange} {symbol}")
                messagebox.showinfo("Success", "Trading symbol saved successfully!")
                symbol_window.destroy()

            except Exception as e:
                error_msg = f"Failed to save trading symbol: {str(e)}"
                self.app.add_log_message("ERROR", error_msg)
                messagebox.showerror("Error", error_msg)

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(anchor=tk.W)

        ttk.Button(button_frame, text="Save", command=save_symbol,
                   style='Blue.TButton').pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(button_frame, text="Cancel",
                   command=symbol_window.destroy).pack(side=tk.LEFT)