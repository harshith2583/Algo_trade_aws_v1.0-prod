#trade_logic.py

from datetime import datetime
from decimal import Decimal
from db_utils import (
    fetch_open_buy_transactions,
    save_buy_transaction,
    log_transaction_to_all_demo,
    delete_buy_transaction,
    get_sellable_price_from_db,  # Fetch sellable price from DB
    update_sellable_price_in_db,  # Update sellable price in DB
    store_first_buy_price,
    update_buy_price,
    fetch_buy_order_id
)
from trailing_stop_loss import TrailingStopLoss
from buy_logic import place_buy
from sell_logic import place_sell# Import your trailing stop loss class



# Initialize global variables
first_buy_price = None
trailing_stop_loss = {}  # Dictionary to hold trailing stop loss per buy_id

def execute_trade_logic(current_price, drop_percentage, profit_percentage, first_buy_percentage, max_purchases):
    global first_buy_price, trailing_stop_loss
    current_price = Decimal(current_price)

    print(f"Current price fetched: {current_price}")

    if current_price <= 0:
        print("Invalid current price. Skipping trade logic execution.")
        return

    fetched_transactions = fetch_open_buy_transactions() or []

    # Sell logic
    for transaction in fetched_transactions:
        buy_id, buy_price, buy_time = transaction[:3]
        sellable_price = get_sellable_price_from_db(buy_id)  # Retrieve the sellable price


        # Check if the current price is below the sellable price
        #if current_price < sellable_price:
            #execute_sell_logic(buy_id, buy_price, buy_time, current_price)

        buy_order_id = fetch_buy_order_id(buy_id)
        # Trailing Stop Loss Logic
        if buy_id not in trailing_stop_loss:
            # Initialize trailing stop loss for this transaction
            trailing_stop_loss[buy_id] = TrailingStopLoss(sellable_price, profit_percentage, buy_id, buy_price)

        # Update trailing stop loss and adjust sellable price
        trailing_stop_loss[buy_id].update_trailing_stop_loss(current_price)

        # Update the new sellable price in the database
        new_sellable_price = trailing_stop_loss[buy_id].sellable_price
        update_sellable_price_in_db(buy_id, new_sellable_price, buy_price)

        # Check if the current price falls below the trailing stop loss price
        if trailing_stop_loss[buy_id].check_trigger_sell(current_price):
            print(f"Sell triggered by trailing stop loss at price {current_price} for buy_id {buy_id}.")
            execute_sell_logic(buy_id, buy_price, buy_time, current_price, buy_order_id)

    # Buy logic
    open_buy_transactions = fetch_open_buy_transactions() or []
    print(f"Open buy transactions: {open_buy_transactions}")
    # First Buy Logic
    if first_buy_price is None and len(open_buy_transactions) == 0:
        first_buy_price = current_price * (Decimal(1) - Decimal(first_buy_percentage))
        print(f"First buy price set to: {first_buy_price}")
        store_first_buy_price(first_buy_price)
        #delete_buy_price()

    # Execute first buy if conditions are met
    if first_buy_price is not None and current_price <= first_buy_price:
        execute_first_buy_logic(current_price, profit_percentage)
        first_buy_price = None  # Reset to avoid multiple buys

    # Subsequent Buys Logic
    elif len(open_buy_transactions) > 0 and len(open_buy_transactions) < max_purchases:
        last_buy_price = open_buy_transactions[-1][1]
        next_buy_price = last_buy_price * (Decimal(1) - Decimal(drop_percentage))
        next_buy_price = round(next_buy_price, 2)
        update_buy_price(next_buy_price)
        print(f"Next Buy price: {next_buy_price}")
        if current_price <= next_buy_price:
            execute_buy_logic(current_price, profit_percentage)

    elif len(open_buy_transactions) >= max_purchases:
        print("Maximum number of purchases reached. No further buys will be executed.")




def execute_buy_logic(current_price, profit_percentage):
    # Fetch current time for the transaction
    buy_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Save the buy transaction, which also calculates sellable price and expected profit/loss
    #save_buy_transaction(current_price, buy_time, profit_percentage)
    print(f"Subsequent buy executed at {current_price}")
    place_buy(current_price, profit_percentage)
    return True  # Assuming success



def execute_first_buy_logic(current_price, profit_percentage):
    buy_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    #save_buy_transaction_demo(current_price, buy_time, profit_percentage)
    place_buy(current_price, profit_percentage)
    print(f"First buy executed at price {current_price}")


def execute_sell_logic(buy_id, buy_price, buy_time, current_price,buy_order_id):
    sell_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    profit_loss = current_price - buy_price
    current_price = round(current_price, 2)
    place_sell(buy_price, current_price, buy_time, buy_order_id)
    # Log transaction in all transactions table demo
    log_transaction_to_all_demo(buy_price, buy_time, current_price, sell_time, profit_loss)

    # Delete the buy transaction from the active transactions
    delete_buy_transaction(buy_id)
    print(f"Sell executed at {current_price} for the buy at {buy_price}")


