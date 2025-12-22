# gui/controllers/alert_controller.py
import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal

class AlertController:
    def __init__(self, app_instance):
        self.app = app_instance
        self.master = app_instance.master

        self.active_price_alerts = {}

    def check_price_alerts(self, current_price):
        """Check if any price alerts should trigger"""
        triggered_alerts = []

        for alert_id, alert_data in list(self.active_price_alerts.items()):
            alert_type = alert_data['type']
            threshold = alert_data['threshold']
            should_trigger = False

            if alert_type == "above" and current_price >= threshold:
                should_trigger = True
            elif alert_type == "below" and current_price <= threshold:
                should_trigger = True

            if should_trigger:
                message = f"Price Alert: Current price {current_price:.2f} is {alert_type} threshold {threshold:.2f}"
                self.app.add_log_message("WARNING", message)
                self.show_nonblocking_alert("Price Alert", message)

                # Remove triggered alert
                del self.active_price_alerts[alert_id]
                triggered_alerts.append(alert_id)

        return triggered_alerts

    def show_nonblocking_alert(self, title, message):
        alert = tk.Toplevel(self.master)
        alert.title(title)
        alert.geometry("300x150")
        alert.configure(bg="white")

        tk.Label(alert, text=message, fg="black", bg="white", wraplength=280).pack(pady=20)
        tk.Button(alert, text="OK", command=alert.destroy).pack(pady=10)

        # keep it on top but don’t block the mainloop
        alert.transient(self.master)
        alert.lift()

    def open_alerts_window(self):
        """Open price alerts configuration window"""
        alert_window = tk.Toplevel(self.master)
        alert_window.title("Price Alerts")
        alert_window.geometry("500x400")
        alert_window.configure()

        # Alert creation frame
        create_frame = ttk.LabelFrame(alert_window, text="Create New Alert", padding="10")
        create_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(create_frame, text="Alert Type:").grid(row=0, column=0, sticky=tk.W, pady=5)

        alert_type_var = tk.StringVar(value="above")
        ttk.Radiobutton(create_frame, text="Price Above",
                        variable=alert_type_var, value="above").grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(create_frame, text="Price Below",
                        variable=alert_type_var, value="below").grid(row=0, column=2, sticky=tk.W)

        ttk.Label(create_frame, text="Price Threshold:").grid(row=1, column=0, sticky=tk.W, pady=5)
        threshold_var = tk.DoubleVar()
        ttk.Entry(create_frame, textvariable=threshold_var).grid(row=1, column=1, columnspan=2,
                                                                 sticky="we", pady=5)

        def add_alert():
            try:
                alert_type = alert_type_var.get()
                threshold = threshold_var.get()

                if threshold <= 0:
                    messagebox.showerror("Error", "Threshold must be greater than 0")
                    return

                alert_id = f"{alert_type}_{threshold}_{len(self.active_price_alerts)}"
                self.active_price_alerts[alert_id] = {
                    'type': alert_type,
                    'threshold': threshold
                }

                self.app.add_log_message("INFO", f"Price alert created: {alert_type} {threshold:.2f}")
                threshold_var.set(0)
                update_active_alerts()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to create alert: {str(e)}")

        ttk.Button(create_frame, text="Add Alert", command=add_alert).grid(row=2, column=0,
                                                                           columnspan=3, pady=10)

        # Active alerts frame
        active_frame = ttk.LabelFrame(alert_window, text="Active Alerts", padding="10")
        active_frame.pack(fill=tk.X, expand=False, padx=10, pady=(0, 1))

        alerts_listbox = tk.Listbox(active_frame, bg='#2d2d2d', fg='white')
        alerts_listbox.pack(fill=tk.X, expand=False, pady=(0, 1))

        def delete_selected_alert():
            selection = alerts_listbox.curselection()
            if not selection:
                return

            selected_text = alerts_listbox.get(selection[0])

            # Find and remove the alert
            for alert_id, alert_data in list(self.active_price_alerts.items()):
                if f"{alert_data['type']} {alert_data['threshold']:.2f}" in selected_text:
                    del self.active_price_alerts[alert_id]
                    break

            update_active_alerts()

        def update_active_alerts():
            alerts_listbox.delete(0, tk.END)
            for alert_data in self.active_price_alerts.values():
                alert_text = f"Price {alert_data['type']} {alert_data['threshold']:.2f}"
                alerts_listbox.insert(tk.END, alert_text)

        ttk.Button(active_frame, text="Delete Selected",
                   command=delete_selected_alert).pack()

        update_active_alerts()