#db_utils.py
import mysql.connector
from decimal import Decimal
from datetime import datetime
def get_db_connection():
    """Establish and return a connection to the database."""
    return mysql.connector.connect(
        host='localhost',
        user='ADMIN',
        password='ADMIN',
        database='trading_db'
    )

def initialize_db():
    """Create tables if they don't exist."""
    conn = get_db_connection()
    c = conn.cursor()
    # Define table creation statements if needed

    conn.commit()
    conn.close()
    print("Initialized tables in SQL database.")


def store_first_buy_price(first_buy_price):
    """Store the first buy price in the table (if not exists)."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM buy_prices")  # Ensure only one value exists
    cursor.execute("INSERT INTO buy_prices VALUES (%s)", (first_buy_price,))

    conn.commit()
    conn.close()

def update_buy_price(next_buy_price):
    """Update the existing buy price to the next buy price."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE buy_prices SET buy_price = %s", (next_buy_price,))

    conn.commit()
    conn.close()


def fetch_buy_price():
    """Fetch the latest buy price from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT buy_price FROM buy_prices LIMIT 1")
    row = cursor.fetchone()

    conn.close()

    return row[0] if row else None


'''def delete_buy_price():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE buy_prices SET next_buy_price = NULL")

    conn.commit()
    conn.close()'''

def save_buy_transaction(buy_price, buy_time, profit_percentage,buy_order_id):
    """Save a new buy transaction with sellable price and expected profit/loss."""
    # Convert buy_price and profit_percentage to Decimal for consistency
    buy_price_decimal = Decimal(str(buy_price))  # Convert float to Decimal
    profit_percentage_decimal = Decimal(profit_percentage)  # Ensure profit_percentage is Decimal

    # Calculate sellable price and expected profit/loss
    sellable_price = buy_price_decimal * (Decimal(1) + profit_percentage_decimal)
    expected_profit_loss = sellable_price - buy_price_decimal

    conn = get_db_connection()
    c = conn.cursor()
    c.execute(''' 
        INSERT INTO buy_transactions (buy_price, buy_time, sellable_price, expected_profit_loss, buy_order_id) 
        VALUES (%s, %s, %s, %s, %s) 
    ''', (buy_price_decimal, buy_time, sellable_price, expected_profit_loss, buy_order_id))
    conn.commit()
    conn.close()

def save_sell_transaction(buy_id, sell_price, sell_time):
    """Save a sell transaction linked to a buy transaction."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
    INSERT INTO sell_transactions (buy_id, sell_price, sell_time)
    VALUES (%s, %s, %s)
    ''', (buy_id, sell_price, sell_time))
    conn.commit()
    conn.close()

def log_transaction_to_all(buy_price, buy_time, sell_price, sell_time, profit_loss, buy_order_id, sell_order_id, sellable_price):
    """Log all transaction details into the all_transactions table."""

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
    INSERT INTO all_transactions (buy_price, buy_time, sell_price, sell_time, profit_loss ,buy_order_id, sell_order_id,sellable_price)
    VALUES (%s, %s, %s, %s, %s ,%s, %s,%s)
    ''', (buy_price, buy_time, sell_price, sell_time, profit_loss , buy_order_id, sell_order_id, sellable_price))
    conn.commit()
    conn.close()

def fetch_all_transactions():
    """Fetch all transactions from the all_transactions table."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
    SELECT id, buy_price, buy_time, sell_price, sell_time, profit_loss FROM all_transactions
    ''')
    all_transactions = c.fetchall()
    conn.close()
    return all_transactions


def fetch_open_buy_transactions():
    """Fetch all open buy transactions from the database."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''SELECT buy_id, buy_price, buy_time, sellable_price, expected_profit_loss, buy_order_id FROM buy_transactions WHERE status = %s''', ('open',))
    transactions = c.fetchall()
    conn.close()
    return transactions

def fetch_buy_order_id(buy_id):
    """Fetch all open buy transactions from the database."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''SELECT buy_order_id FROM buy_transactions WHERE buy_id = %s''', (buy_id,))
    result = c.fetchone()  # fetchone because buy_id should be unique
    conn.close()
    if result:
        return result[0]
    else:
        return None

def update_buy_transaction(buy_id):
    """Update a buy transaction to mark it as closed."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
    UPDATE buy_transactions 
    SET status = 'closed' 
    WHERE buy_id = %s
    ''', (buy_id,))
    conn.commit()
    conn.close()

def delete_buy_transaction(buy_id):
    """Delete a buy transaction from the database after it's sold."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
    DELETE FROM buy_transactions
    WHERE buy_id = %s
    ''', (buy_id,))
    conn.commit()
    conn.close()



def update_sellable_price_in_db(buy_id, new_sellable_price, buy_price):
    """Update the sellable price in the buy transactions table based on buy_id."""
    conn = get_db_connection()  # Make sure to get a valid DB connection
    cursor = conn.cursor()
    buy_price_decimal = Decimal(str(buy_price))
    expected_profit_loss = new_sellable_price - buy_price_decimal

    update_query = """
    UPDATE buy_transactions
    SET sellable_price = %s, expected_profit_loss = %s
    WHERE buy_id = %s
    """
    # Execute the query with correct parameters
    cursor.execute(update_query, (new_sellable_price, expected_profit_loss, buy_id))

    conn.commit()
    conn.close()

def get_sellable_price_from_db(buy_id: int) -> Decimal:
    """Retrieve the sellable price for the given buy transaction from the database.

    Parameters:
    - buy_id: ID of the buy transaction.

    Returns:
    - Decimal: Sellable price as a Decimal, or None if not found.
    """
    conn = get_db_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT sellable_price FROM buy_transactions WHERE buy_id = %s", (buy_id,))
        result = c.fetchone()
    finally:
        conn.close()

    if result is None:
        return None
    return Decimal(result[0])

def save_user_settings(drop_percentage, profit_percentage, first_buy_percentage, max_purchases):
    """Save user settings to the database, replacing any existing settings."""
    conn = get_db_connection()
    c = conn.cursor()

    # Clear any existing settings (you may want to customize this logic if you want multiple users, etc.)
    c.execute("DELETE FROM user_settings")

    # Insert new settings
    c.execute('''
    INSERT INTO user_settings (drop_percentage, profit_percentage, first_buy_percentage, max_purchases)
    VALUES (%s, %s, %s, %s)
    ''', (drop_percentage, profit_percentage, first_buy_percentage, max_purchases))

    conn.commit()
    conn.close()


def fetch_user_settings():
    """Fetch the user settings from the database."""
    conn = get_db_connection()
    c = conn.cursor()

    # Select the most recent settings
    c.execute('''
    SELECT drop_percentage, profit_percentage, first_buy_percentage, max_purchases
    FROM user_settings
    ORDER BY timestamp DESC LIMIT 1
    ''')

    settings = c.fetchone()
    conn.close()


    if settings:
        return settings
    else:
        return (0, 0, 0, 0)

def save_trading_symbol(exchange, symbol_name, instrument_code):
    """Save trading symbol details to the database, replacing any existing record."""
    conn = get_db_connection()
    c = conn.cursor()

    # Clear any existing symbol entry
    c.execute("DELETE FROM trading_symbol")

    # Insert new record
    c.execute('''
        INSERT INTO trading_symbol (exchange, symbol_name, instrument_code)
        VALUES (%s, %s, %s)
    ''', (exchange, symbol_name, instrument_code))

    conn.commit()
    conn.close()


def get_trading_symbol(field=None):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT exchange, symbol_name, instrument_code FROM trading_symbol LIMIT 1")
    result = c.fetchone()
    conn.close()

    if not result:
        # Empty defaults if nothing in DB
        result = ("", "", "")

    if field is None:
        # Return all three values as tuple
        return result
    elif field == "exchange":
        return result[0]
    elif field == "symbol_name":
        return result[1]
    elif field == "instrument_code":
        return result[2]
    else:
        raise ValueError(f"Invalid field name: {field}")





def get_profit(date_mode="today"):
    """
    Get total profit for today or all time.
    date_mode: "today" or "all"
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    today_str = datetime.now().strftime("%Y-%m-%d")

    if date_mode.lower() == "today":
        query = """
            SELECT SUM(profit_loss)
            FROM all_transactions
            WHERE DATE(sell_time) = %s
        """
        cursor.execute(query, (today_str,))
    elif date_mode.lower() == "all":
        query = """
            SELECT SUM(profit_loss)
            FROM all_transactions
        """
        cursor.execute(query)
    else:
        conn.close()
        raise ValueError("Invalid date_mode. Use 'today' or 'all'.")

    result = cursor.fetchone()[0] or 0
    conn.close()
    return round(result, 2)


