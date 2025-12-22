import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

class LogsTab:
    def __init__(self, notebook, app_instance):
        self.notebook = notebook
        self.app = app_instance
    def create_logs_tab(self):
        """Create system logs tab"""
        self.tab_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_frame, text="System Logs")

        # Header
        header_frame = ttk.Frame(self.tab_frame)
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(header_frame, text="System Logs", font=('Arial', 16, 'bold')).pack(side=tk.LEFT)

        # Controls
        controls_frame = ttk.Frame(header_frame)
        controls_frame.pack(side=tk.RIGHT)
        self.auto_scroll_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(controls_frame, text="Auto Scroll", variable=self.auto_scroll_var).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Clear Logs", command=self.clear_logs, style='Danger.TButton').pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls_frame, text="Save Logs", command=self.save_logs).pack(side=tk.LEFT)

        # Logs text widget
        text_frame = ttk.Frame(self.tab_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.logs_text = tk.Text(text_frame, bg='#0d1117', fg='#00ff88', font=('Consolas', 10), wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(text_frame, command=self.logs_text.yview)
        self.logs_text.configure(yscrollcommand=scrollbar.set)
        self.logs_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Configure tags for log levels
        self.logs_text.tag_configure("INFO", foreground="#00ff88")
        self.logs_text.tag_configure("WARNING", foreground="#ffaa00")
        self.logs_text.tag_configure("ERROR", foreground="#ff4444")
        self.logs_text.tag_configure("SUCCESS", foreground="#00aa00")

    def add_log_message(self, level, message):
        """Add message to logs display"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}\n"

        # Insert into text widget
        self.logs_text.insert(tk.END, log_entry, level)

        if self.auto_scroll_var.get():
            self.logs_text.see(tk.END)

        # Limit log size
        lines = int(self.logs_text.index('end-1c').split('.')[0])
        if lines > 2000:
            self.logs_text.delete('1.0', f'{lines - 1500}.0')

    def clear_logs(self):
        """Clear the logs display"""
        result = messagebox.askyesno("Confirm", "Clear all logs?")
        if result:
            self.logs_text.delete('1.0', tk.END)
            self.app.add_log_message("INFO", "Logs cleared")

    def save_logs(self):
        """Save logs to file"""
        try:
            filename = f"trading_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(filename, 'w') as file:
                file.write(self.logs_text.get('1.0', tk.END))
            self.app.add_log_message("SUCCESS", f"Logs saved to {filename}")
            messagebox.showinfo("Success", f"Logs saved to {filename}")
        except Exception as e:
            self.app.add_log_message("ERROR", f"Failed to save logs: {str(e)}")
            messagebox.showerror("Error", f"Failed to save logs: {str(e)}")
