# main.py
import tkinter as tk
from threading import Event

from gui.trading_app import ModernTradingGUI  # Fixed import

if __name__ == "__main__":
    root = tk.Tk()
    trading_event = Event()
    app = ModernTradingGUI(root, trading_event)
    root.mainloop()
