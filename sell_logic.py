import time
from decimal import Decimal
from kite_trade import KiteApp
from websocket_utils import enctoken
from db_utils import log_transaction_to_all,get_trading_symbol,get_sellable_price_from_db

kite = KiteApp(enctoken=enctoken)

def place_sell(buy_price,sell_price,buy_time,buy_order_id):
    sell_price=round(sell_price,2)
    """
    Place a buy order, wait until it's executed, and save it to buy_transactions.
    Blocks until order is complete or timeout reached.
    """
    exchange_name = get_trading_symbol("exchange")
    symbol = get_trading_symbol("symbol_name")
    # Step 1: Place actual order
    sell_order_id = kite.place_order(
        variety=kite.VARIETY_REGULAR,
        exchange=exchange_name,
        tradingsymbol=symbol,
        transaction_type=kite.TRANSACTION_TYPE_SELL,
        quantity=1,
        price=sell_price,
        order_type=kite.ORDER_TYPE_MARKET,
        product=kite.PRODUCT_NRML
    )
    print(f"✅ sell order placed. ID: {sell_order_id}")

    s_exec_price = None
    for _ in range(30):  # check up to 30 seconds
        orders = kite.orders()
        for order in orders:
            if order["order_id"] == sell_order_id:
                print(f"📢 Order Status: {order['status']}")
                if order["status"].upper() == "COMPLETE":
                    s_exec_price= Decimal(order.get("average_price", sell_price))
                    print(f"✅ Order executed at {s_exec_price}")
                    break
        if s_exec_price is not None:
            break
        time.sleep(1)

    if s_exec_price is None:
        print("⚠️ Order not completed within the check period. Aborting save.")
        return False

    from datetime import datetime
    sell_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    sellable_price = get_sellable_price_from_db(buy_id=buy_order_id)
    profit_loss = s_exec_price - buy_price
    log_transaction_to_all(buy_price=buy_price, buy_time=buy_time, sell_price=s_exec_price, sell_time=sell_time, profit_loss=profit_loss, buy_order_id=buy_order_id, sell_order_id=sell_order_id,sellable_price=sellable_price)

    print(f"💾 sell transaction saved for Order ID: {sell_order_id}")

    return True

#place_sell()