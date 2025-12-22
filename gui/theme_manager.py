# gui/theme_manager.py
import tkinter as tk
from tkinter import ttk
import sv_ttk

class ThemeManager:
    def __init__(self):
        self.style = ttk.Style()
        self.setup_modern_theme()

    def setup_modern_theme(self):
        """Apply Sun Valley light theme with colorful accents"""
        self.style = ttk.Style()

        # Apply Sun Valley light theme
        try:
            sv_ttk.set_theme("light")
        except Exception:
            if "clam" in self.style.theme_names():
                self.style.theme_use("clam")

        def safe_configure(style_name, **kwargs):
            """Configure style and log font fallback if it occurs"""

            try:
                self.style.configure(style_name, **kwargs)
            except tk.TclError:
                pass

        # --- Label Styles ---
        safe_configure('Title.TLabel',
                       foreground='#1a1a1a',
                       background='#f8f9fa',
                       font=('Liberation Sans', 18))

        safe_configure('Subtitle.TLabel',
                       foreground='#4a4a4a',
                       background='#f8f9fa',
                       font=('Liberation Sans', 12, 'bold'))

        safe_configure('Sidebar.TLabel',
                       foreground='#1a1a1a',
                       background='#f8f9fa',
                       font='Liberation Sans')

        safe_configure('Status.TLabel',
                       foreground='#008000',
                       background='#f8f9fa',
                       font=('Liberation Sans', 10))

        safe_configure('Error.TLabel',
                       foreground='#d32f2f',
                       background='#f8f9fa',
                       font=('Liberation Sans', 10))

        safe_configure('Price.TLabel',
                       foreground='#1976d2',
                       background='#f8f9fa',
                       font=('Liberation Sans', 18, 'bold'))

        # --- Button Styles ---
        safe_configure('Success.TButton',
                       foreground='#257941',
                       background='#2e7d32',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Success.TButton',
                       background=[('active', '#388e3c')])

        safe_configure('Blue.TButton',
                       foreground='#3354bf',
                       background='#2e7d32',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Blue.TButton',
                       background=[('active', '#2e7d32')])

        safe_configure('Danger.TButton',
                       foreground='#990000',
                       background='#c62828',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Danger.TButton',
                       background=[('active', '#e53935')])

        safe_configure('Info.TButton',
                       foreground='black',
                       background='#1565c0',
                       font=('Liberation Sans', 10, 'bold'))

        self.style.map('Info.TButton',
                       background=[('active', '#1e88e5')])

        safe_configure('Dynamic.TButton',
                       foreground='white',
                       font=('Liberation Sans', 10, 'bold'),
                       borderwidth=1,
                       relief='flat')

        self.style.map('Dynamic.TButton',
                       background=[('!active', '#c62828'),
                                   ('active', '#e53935'),
                                   ('pressed', '#b71c1c')],
                       foreground=[('!active', 'white'),
                                   ('active', 'white'),
                                   ('pressed', 'white')])

        # --- Notebook Tabs ---
        safe_configure('TNotebook',
                       background='#f8f9fa',
                       borderwidth=0)

        safe_configure('TNotebook.Tab',
                       background='#e0e0e0',
                       foreground='#000000',
                       padding=[5, 5])

        self.style.map("TNotebook.Tab",
                       background=[("selected", "#ffffff")],
                       foreground=[("selected", "#1976d2")])

        # ✅ FIX: Configure Treeview AFTER theme is applied
        safe_configure("Treeview",
                       rowheight=21,  # Your desired height
                       font=('Liberation Sans', 12),
                       padding=[5, 2])

        safe_configure("Treeview.Heading",
                       font=('Liberation Sans', 12, 'bold'),
                       padding=[5, 5])

