import logging


class GUILogHandler(logging.Handler):
    """Custom logging handler for GUI display"""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def emit(self, record):
        try:
            msg = self.format(record)
            self.callback(record.levelname, msg)
        except Exception:
            pass

def setup_logging(self):
    """Setup logging to display in GUI"""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # Create custom handler for GUI
    self.gui_log_handler = GUILogHandler(self.add_log_message)
    logging.getLogger().addHandler(self.gui_log_handler)