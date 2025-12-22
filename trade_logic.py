# trade_logic.py

from datetime import datetime
from decimal import Decimal
from db_utils import (
    fetch_open_buy_transactions,
    delete_buy_transaction,
    log_transaction_to_all,
    save_buy_transaction,
    get_sellable_price_from_db,  # Fetch sellable price from DB
    update_sellable_price_in_db,  # Update sellable price in DB
    store_first_buy_price,
    update_buy_price,
    fetch_buy_order_id,
    get_active_positions,
    fetch_manual_action,
    clear_manual_action)
from trailing_stop_loss import TrailingStopLoss
from buy_logic import place_buy
from sell_logic import place_sell

'''
from db_utils import (
    fetch_open_buy_transactions,
    delete_buy_transaction,
    save_buy_transaction,
    log_transaction_to_all,
    get_sellable_price_from_db,  # Fetch sellable price from DB
    update_sellable_price_in_db,  # Update sellable price in DB
    store_first_buy_price,
    update_buy_price,
    fetch_buy_order_id,
    get_active_positions,
    fetch_manual_action,
    clear_manual_action)'''

# Initialize global variables
first_buy_price = None
last_first_buy_percentage = None
trailing_stop_loss = {}  # Dictionary to hold trailing stop loss per buy_id

app = None  # placeholder for GUI instance


def set_app_instance(gui_app):
    global app
    app = gui_app


def execute_trade_logic(current_price, drop_percentage, profit_percentage, first_buy_percentage,
                        max_purchases, quantity):
    global first_buy_price, trailing_stop_loss
    active_position = get_active_positions()
    current_price = Decimal(str(current_price))

    print(f"Current price fetched: {current_price}")

    if current_price <= 0:
        print("Invalid current price. Skipping trade logic execution.")
        return

    fetched_transactions = fetch_open_buy_transactions() or []

    # Sell logic
    for transaction in fetched_transactions:
        buy_id, buy_price, buy_time = transaction[:3]
        buy_quantity = transaction[5]

        # --- Always get current sellable price from DB ---
        sellable_price = Decimal(str(get_sellable_price_from_db(buy_id)))

        # --- Initialize or refresh TrailingStopLoss ---
        if buy_id not in trailing_stop_loss:
            trailing_stop_loss[buy_id] = TrailingStopLoss(sellable_price, profit_percentage, buy_id, buy_price)
        else:
            # 🔑 Sync in-memory object with DB (manual changes respected)
            trailing_stop_loss[buy_id].sellable_price = sellable_price

        # --- Update trailing stop loss ---
        old_sellable_price = sellable_price
        trailing_stop_loss[buy_id].update_trailing_stop_loss(current_price)
        new_sellable_price = trailing_stop_loss[buy_id].sellable_price

        # --- ✅ Only update DB if trailing actually changed the price ---
        if new_sellable_price != old_sellable_price:
            update_sellable_price_in_db(buy_id, new_sellable_price, buy_price, buy_quantity)

        # --- Check trigger condition for sell ---
        if trailing_stop_loss[buy_id].check_trigger_sell(current_price):
            print(f"Sell triggered by trailing stop loss at price {current_price} for buy_id {buy_id}.")
            execute_sell_logic(buy_id, buy_price, buy_time, current_price, buy_quantity)

    # After loop, log open transactions for debugging
    open_buy_transactions = fetch_open_buy_transactions() or []
    print(f"Open buy transactions: {open_buy_transactions}")

    # First Buy Logic
    if len(open_buy_transactions) == 0 and active_position == 0:
        if first_buy_price is None or last_first_buy_percentage != first_buy_percentage:
            recalc_first_buy_price(current_price, first_buy_percentage)

    # Execute first buy if conditions are met
    if first_buy_price is not None and current_price <= first_buy_price:
        # Determine quantity to buy (cannot exceed max_purchases)
        remaining_qty = max_purchases - active_position
        buy_qty = min(quantity, remaining_qty)

        if buy_qty > 0:
            execute_first_buy_logic(current_price, profit_percentage, buy_qty)
            first_buy_price = None  # Reset to avoid multiple buys
        else:
            print("Maximum quantity reached. No further buys will be executed.")
            if app is not None:
                app.add_log_message("INFO", "Maximum purchase quantity reached. No further buys will be executed")

    # Subsequent Buys Logic
    elif len(open_buy_transactions) > 0 and active_position < max_purchases:
        last_buy_price = open_buy_transactions[-1][1]
        next_buy_price = last_buy_price * (Decimal("1") - drop_percentage)
        next_buy_price = round(next_buy_price, 2)
        update_buy_price(next_buy_price)
        print(f"Next Buy price: {next_buy_price}")

        if current_price <= next_buy_price:
            # Calculate remaining quantity allowed
            remaining_qty = max_purchases - active_position
            buy_qty = min(quantity, remaining_qty)

            if buy_qty > 0:
                execute_buy_logic(current_price, profit_percentage, buy_qty)
            else:
                print("Maximum quantity reached. No further buys will be executed.")
                if app is not None:
                    app.add_log_message("INFO", "Maximum purchase quantity reached. No further buys will be executed")

    action = fetch_manual_action()

    if action == "BUY":
        execute_buy_logic(current_price, profit_percentage, quantity)
        clear_manual_action()

    elif action == "SELL_ALL":
        for pos in fetch_open_buy_transactions() or []:
            buy_id, buy_price, buy_time = pos[:3]
            qty = pos[5]
            execute_sell_logic(buy_id, buy_price, buy_time, current_price, qty)
        clear_manual_action()

    elif action and action.startswith("SELL_ONE:"):
        buy_id = int(action.split(":")[1])
        for pos in fetch_open_buy_transactions() or []:
            if pos[0] == buy_id:
                buy_price, buy_time, qty = pos[1], pos[2], pos[5]
                execute_sell_logic(buy_id, buy_price, buy_time, current_price, qty)
                break
        clear_manual_action()
    if active_position >= max_purchases:

        if app is not None:
            app.add_log_message("INFO", "Maximum purchase quantity reached. No further buys will be executed")

def recalc_first_buy_price(current_price, first_buy_percentage):
    """Recalculate and store the first buy price based on current market and settings."""
    global first_buy_price, last_first_buy_percentage

    first_buy_price = current_price * (Decimal("1") - first_buy_percentage)
    first_buy_price = round(first_buy_price, 2)
    last_first_buy_percentage = first_buy_percentage
    store_first_buy_price(first_buy_price)

    print(f"[REFRESH] First buy price recalculated: {first_buy_price}")
    return first_buy_price

def execute_buy_logic(current_price, profit_percentage, buy_quantity):
    # Fetch current time for the transaction
    buy_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Save the buy transaction, which also calculates sellable price and expected profit/loss
    # Comment line during prod version run
    print(f"Subsequent buy executed at {current_price}")

    if app is not None:
        app.add_log_message("SUCCESS", f"Subsequent buy executed at {current_price:.2f}")

    place_buy(current_price, profit_percentage, buy_quantity)
    return True  # Assuming success


def execute_first_buy_logic(current_price, profit_percentage, buy_quantity):
    buy_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Comment line during prod version run
    place_buy(current_price, profit_percentage, buy_quantity)
    print(f"First buy executed at price {current_price}")
    if app is not None:
        app.add_log_message("SUCCESS", f"First buy executed at {current_price:.2f}")


def execute_sell_logic(buy_id, buy_price, buy_time, current_price, quantity):

    buy_order_id = fetch_buy_order_id(buy_id)

    # Ensure all numbers are Decimal
    buy_price = Decimal(str(buy_price))
    current_price = Decimal(str(current_price))
    sell_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    place_sell(buy_price, current_price, buy_time, buy_order_id, quantity)

    if app is not None:
        app.add_log_message("SUCCESS", f"Sell executed at {current_price} for buy at {buy_price}")

    delete_buy_transaction(buy_id)
