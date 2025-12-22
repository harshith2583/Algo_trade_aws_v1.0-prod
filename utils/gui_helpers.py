# utils/gui_helpers.py - ZERO imports needed
def format_datetime_safely(dt_obj):
    """Safely format datetime objects or strings"""
    if dt_obj is None:
        return "N/A"
    if hasattr(dt_obj, 'strftime'):
        return dt_obj.strftime('%Y-%m-%d %H:%M:%S')
    return str(dt_obj)
