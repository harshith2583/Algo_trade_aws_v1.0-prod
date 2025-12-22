# gui/tabs/technical_analysis_tab.py

import tkinter as tk
from tkinter import ttk
#from ta_indicators import TechnicalIndicators
#from config.constants import MCX_INSTRUMENTS
from websocket_utils import kite
#from db_utils_demo import get_trading_symbol
import threading
from datetime import datetime

class TechnicalAnalysisTab:
    def __init__(self, notebook, app_instance):
        self.notebook = notebook
        self.app = app_instance

        # Variables
        self.ta_symbol_var = tk.StringVar()
        self.ta_timeframe_var = tk.StringVar(value="1day")  # Set default
        self.ta_auto_refresh_var = tk.BooleanVar(value=False)

        # TA analyzer instance
        self.ta_analyzer = TechnicalIndicators(kite)

        # Enhanced cache with timeframe support
        self.ta_data_cache = {}  # Key: (symbol, instrument_code, timeframe) -> DataFrame
        self.ta_indicators_cache = {}  # Key: (symbol, instrument_code, timeframe) -> indicators
        self.ta_last_update = {}  # Key: (symbol, instrument_code, timeframe) -> datetime

        # Prevent rapid API calls
        self.refresh_pending = False

    def create_technical_analysis_tab(self):
        """Create the new Technical Analysis tab with TA-Lib indicators"""
        ta_frame = ttk.Frame(self.notebook)
        self.notebook.add(ta_frame, text="Technical Analysis")

        # Create main layout
        ta_frame.rowconfigure(1, weight=1)
        ta_frame.columnconfigure(0, weight=1)

        # Controls frame
        controls_frame = ttk.LabelFrame(ta_frame, text="Analysis Settings", padding="10")
        controls_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        controls_frame.columnconfigure(3, weight=1)

        # Symbol selection
        tt_symbol = get_trading_symbol("symbol_name") # fetch only the symbol from DB
        tt_values = [tt_symbol] if tt_symbol else []

        ttk.Label(controls_frame, text="Symbol:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        symbol_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.ta_symbol_var,
            values=tt_values, # only DB symbol
            width=10,
            state="readonly"
        )
        symbol_combo.grid(row=0, column=1, padx=(0, 15))

        # Set default symbol
        if tt_values:
            self.ta_symbol_var.set(tt_values[0])

        # Timeframe selection
        ttk.Label(controls_frame, text="Timeframe:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        timeframe_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.ta_timeframe_var,
            values=["1min", "5min", "15min", "30min", "1hour", "1day"],
            width=8,
            state="readonly"
        )
        timeframe_combo.grid(row=0, column=3, padx=(0, 15))

        # Control buttons
        button_frame = ttk.Frame(controls_frame)
        button_frame.grid(row=0, column=4, sticky=tk.E)

        ttk.Button(button_frame, text="Refresh",
                  command=self.refresh_technical_analysis).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(button_frame, text="Clear Cache",
                  command=self.clear_cache).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Checkbutton(button_frame, text="Auto Refresh",
                       variable=self.ta_auto_refresh_var).pack(side=tk.LEFT, padx=(5, 0))

        # Cache status label
        self.cache_status_var = tk.StringVar(value="Cache: Empty")
        ttk.Label(controls_frame, textvariable=self.cache_status_var, 
                 font=('Arial', 8)).grid(row=1, column=0, columnspan=5, sticky=tk.W, pady=(5, 0))

        # Main content area
        content_frame = ttk.Frame(ta_frame)
        content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        content_frame.rowconfigure(0, weight=1)
        content_frame.columnconfigure(1, weight=1)

        # Left panel - Indicators display
        indicators_frame = ttk.LabelFrame(content_frame, text="Technical Indicators", padding="5")
        indicators_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        indicators_frame.rowconfigure(0, weight=1)

        # Create text widget with scrollbar for indicators
        text_frame = ttk.Frame(indicators_frame)
        text_frame.grid(row=0, column=0, sticky="nsew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        self.ta_indicators_text = tk.Text(
            text_frame,
            bg='#0d1117',
            fg='#58a6ff',
            font=('Consolas', 9),
            wrap=tk.WORD,
            width=50
        )

        ta_scrollbar = ttk.Scrollbar(text_frame, command=self.ta_indicators_text.yview)
        self.ta_indicators_text.configure(yscrollcommand=ta_scrollbar.set)
        self.ta_indicators_text.grid(row=0, column=0, sticky="nsew")
        ta_scrollbar.grid(row=0, column=1, sticky="ns")

        # Configure text tags for colored output
        self.ta_indicators_text.tag_configure("header", foreground="#7c3aed", font=('Consolas', 10, 'bold'))
        self.ta_indicators_text.tag_configure("signal_buy", foreground="#10b981", font=('Consolas', 10, 'bold'))
        self.ta_indicators_text.tag_configure("signal_sell", foreground="#ef4444", font=('Consolas', 10, 'bold'))
        self.ta_indicators_text.tag_configure("signal_neutral", foreground="#6b7280", font=('Consolas', 10))
        self.ta_indicators_text.tag_configure("value", foreground="#fbbf24")
        self.ta_indicators_text.tag_configure("label", foreground="#94a3b8")

        # Right panel - Signal summary and recommendations
        signals_frame = ttk.LabelFrame(content_frame, text="Trading Signals & Advice", padding="5")
        signals_frame.grid(row=0, column=1, sticky="nsew")
        signals_frame.rowconfigure(1, weight=1)

        # Signal summary cards
        summary_frame = ttk.Frame(signals_frame)
        summary_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        summary_frame.columnconfigure((0, 1, 2), weight=1)

        # Overall signal card
        self.overall_signal_frame = ttk.LabelFrame(summary_frame, text="Overall Signal", padding="10")
        self.overall_signal_frame.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.overall_signal_var = tk.StringVar(value="LOADING...")
        self.overall_signal_label = ttk.Label(
            self.overall_signal_frame,
            textvariable=self.overall_signal_var,
            font=('Segoe UI', 12, 'bold')
        )
        self.overall_signal_label.pack()

        # Trend signal card
        self.trend_signal_frame = ttk.LabelFrame(summary_frame, text="Trend", padding="10")
        self.trend_signal_frame.grid(row=0, column=1, sticky="ew", padx=2.5)
        self.trend_signal_var = tk.StringVar(value="NEUTRAL")
        ttk.Label(
            self.trend_signal_frame,
            textvariable=self.trend_signal_var,
            font=('Segoe UI', 10, 'bold')
        ).pack()

        # Risk level card
        self.risk_frame = ttk.LabelFrame(summary_frame, text="Risk Level", padding="10")
        self.risk_frame.grid(row=0, column=2, sticky="ew", padx=(5, 0))
        self.risk_var = tk.StringVar(value="UNKNOWN")
        ttk.Label(
            self.risk_frame,
            textvariable=self.risk_var,
            font=('Segoe UI', 10, 'bold')
        ).pack()

        # Detailed recommendations
        recommendations_frame = ttk.Frame(signals_frame)
        recommendations_frame.grid(row=1, column=0, sticky="nsew")
        recommendations_frame.rowconfigure(0, weight=1)
        recommendations_frame.columnconfigure(0, weight=1)

        self.ta_recommendations_text = tk.Text(
            recommendations_frame,
            bg='#1e293b',
            fg='#e2e8f0',
            font=('Segoe UI', 10),
            wrap=tk.WORD,
            height=15
        )

        rec_scrollbar = ttk.Scrollbar(recommendations_frame, command=self.ta_recommendations_text.yview)
        self.ta_recommendations_text.configure(yscrollcommand=rec_scrollbar.set)
        self.ta_recommendations_text.grid(row=0, column=0, sticky="nsew")
        rec_scrollbar.grid(row=0, column=1, sticky="ns")

        # Configure recommendation text tags
        self.ta_recommendations_text.tag_configure("title", foreground="#38bdf8", font=('Segoe UI', 12, 'bold'))
        self.ta_recommendations_text.tag_configure("bullish", foreground="#22c55e", font=('Segoe UI', 10, 'bold'))
        self.ta_recommendations_text.tag_configure("bearish", foreground="#ef4444", font=('Segoe UI', 10, 'bold'))
        self.ta_recommendations_text.tag_configure("neutral", foreground="#94a3b8", font=('Segoe UI', 10))
        self.ta_recommendations_text.tag_configure("warning", foreground="#f59e0b", font=('Segoe UI', 10, 'bold'))

        # Bind events
        symbol_combo.bind('<<ComboboxSelected>>', self.on_ta_settings_changed)
        timeframe_combo.bind('<<ComboboxSelected>>', self.on_ta_settings_changed)

        # Initial load
        self.notebook.after(1000, self.refresh_technical_analysis)

    def get_cache_key(self, symbol, instrument_code, timeframe):
        """Generate cache key for given parameters"""
        return (symbol, str(instrument_code), timeframe)

    def is_cache_valid(self, cache_key, max_age_minutes=5):
        """Check if cached data is still valid"""
        if cache_key not in self.ta_last_update:
            return False

        last_update = self.ta_last_update[cache_key]
        age_minutes = (datetime.now() - last_update).total_seconds() / 60
        return age_minutes < max_age_minutes

    def update_cache_status(self):
        """Update cache status display"""
        cache_count = len(self.ta_data_cache)
        if cache_count == 0:
            self.cache_status_var.set("Cache: Empty")
        else:
            timeframes = set(key[2] for key in self.ta_data_cache.keys())
            self.cache_status_var.set(f"Cache: {cache_count} datasets ({', '.join(timeframes)})")

    def clear_cache(self):
        """Clear all cached data"""
        self.ta_data_cache.clear()
        self.ta_indicators_cache.clear()
        self.ta_last_update.clear()
        self.update_cache_status()
        self.app.add_log_message("INFO", "Technical analysis cache cleared")

    def display_ta_results(self, indicators, signals, from_cache=False):
        """Display technical analysis results in the GUI"""
        try:
            # Clear and update indicators display
            self.ta_indicators_text.delete('1.0', tk.END)

            # Format and display indicators
            formatted_dict = self.ta_analyzer.format_indicators_for_display(indicators)
            for key, value in formatted_dict.items():
                line = f"{key}: {value}"
                if 'BUY' in line:
                    self.ta_indicators_text.insert(tk.END, line + '\n', 'signal_buy')
                elif 'SELL' in line:
                    self.ta_indicators_text.insert(tk.END, line + '\n', 'signal_sell')
                elif 'NEUTRAL' in line:
                    self.ta_indicators_text.insert(tk.END, line + '\n', 'signal_neutral')
                else:
                    self.ta_indicators_text.insert(tk.END, line + '\n')

            # Update signal summary cards
            self.update_signal_cards(signals, indicators)

            # Update recommendations
            self.update_recommendations(indicators, signals)

            # Update cache status
            self.update_cache_status()

            cache_msg = " (from cache)" if from_cache else " (fresh data)"
            timeframe = indicators.get('timeframe', 'N/A')
            self.app.add_log_message("INFO", f"TA updated for {indicators.get('symbol', 'N/A')} [{timeframe}]{cache_msg}")

        except Exception as e:
            self.display_ta_error(str(e))

    def update_signal_cards(self, signals, indicators):
        """Update the signal summary cards"""
        try:
            # Overall signal
            overall = signals.get('overall', 'NEUTRAL')
            self.overall_signal_var.set(overall)

            # Color code the overall signal
            if 'BUY' in overall:
                self.overall_signal_label.configure(foreground='#10b981')
            elif 'SELL' in overall:
                self.overall_signal_label.configure(foreground='#ef4444')
            else:
                self.overall_signal_label.configure(foreground='#6b7280')

            # Trend signal
            trend = signals.get('trend', 'NEUTRAL')
            self.trend_signal_var.set(trend)

            # Risk level
            risk = indicators.get('Risk_Level', 'UNKNOWN')
            self.risk_var.set(risk)

        except Exception as e:
            self.app.add_log_message("ERROR", f"Error updating signal cards: {str(e)}")

    def update_recommendations(self, indicators, signals):
        """Update the recommendations panel"""
        try:
            self.ta_recommendations_text.delete('1.0', tk.END)

            # Generate recommendations based on signals
            recs = self.generate_trading_recommendations(indicators, signals)
            self.ta_recommendations_text.insert('1.0', recs)

        except Exception as e:
            self.ta_recommendations_text.delete('1.0', tk.END)
            self.ta_recommendations_text.insert('1.0', f"Error generating recommendations: {str(e)}")

    def generate_trading_recommendations(self, indicators, signals):
        """Generate detailed trading recommendations"""
        try:
            symbol = indicators.get('symbol', 'N/A')
            current_price = indicators.get('Current_Price', 0)
            overall_signal = signals.get('overall', 'NEUTRAL')
            trend = signals.get('trend', 'NEUTRAL')
            score = signals.get('score', 0)
            rsi = indicators.get('RSI_14', 50)
            sma_21 = indicators.get('SMA_21', 0)
            support_1 = indicators.get('Support_1', 0)
            resistance_1 = indicators.get('Resistance_1', 0)
            volatility = indicators.get('Volatility', 0)
            risk_level = indicators.get('Risk_Level', 'UNKNOWN')
            timeframe = indicators.get('timeframe', 'N/A')
            timestamp = datetime.now().strftime('%H:%M:%S on %Y-%m-%d')

            rec_text = f"""TRADING ANALYSIS REPORT

Generated at {timestamp}
Timeframe: {timeframe}

OVERALL ASSESSMENT:
Signal: {overall_signal} (Score: {score}/100)
Trend Direction: {trend}
Market Volatility: {volatility:.1f}% ({risk_level} Risk)

"""

            # Entry recommendations
            if 'BUY' in overall_signal:
                rec_text += f"""BULLISH SIGNALS DETECTED:

ENTRY STRATEGY:
• Consider LONG positions near Rs.{support_1:.2f} (Support 1)
• Current Price: Rs.{current_price:.2f}
• Stop Loss: Below Rs.{support_1 * 0.995:.2f}
• Target 1: Rs.{resistance_1:.2f}
• Target 2: Rs.{resistance_1 * 1.01:.2f}

RISK MANAGEMENT:
• Position Size: Conservative (2-3% of capital)
• Risk Level: {risk_level}
• Volatility: {volatility:.1f}%

"""
            elif 'SELL' in overall_signal:
                rec_text += f"""BEARISH SIGNALS DETECTED:

ENTRY STRATEGY:
• Consider SHORT positions near Rs.{resistance_1:.2f} (Resistance 1)
• Current Price: Rs.{current_price:.2f}
• Stop Loss: Above Rs.{resistance_1 * 1.005:.2f}
• Target 1: Rs.{support_1:.2f}
• Target 2: Rs.{support_1 * 0.99:.2f}

RISK MANAGEMENT:
• Position Size: Conservative (2-3% of capital)
• Risk Level: {risk_level}
• Volatility: {volatility:.1f}%

"""
            else:
                rec_text += f"""NEUTRAL MARKET CONDITIONS:

RECOMMENDED STRATEGY:
• Wait for clearer signals
• Current Price: Rs.{current_price:.2f}
• Watch for breakout above Rs.{resistance_1:.2f}
• Or breakdown below Rs.{support_1:.2f}

KEY LEVELS TO MONITOR:
• Resistance: Rs.{resistance_1:.2f}
• Support: Rs.{support_1:.2f}
• SMA 21: Rs.{sma_21:.2f}

"""

            # RSI analysis
            if rsi > 70:
                rec_text += f"\nOVERBOUGHT WARNING:\nRSI: {rsi:.1f} - Consider taking profits or waiting for pullback\n"
            elif rsi < 30:
                rec_text += f"\nOVERSOLD OPPORTUNITY:\nRSI: {rsi:.1f} - Potential buying opportunity on bounce\n"

            # Additional advice based on volatility
            if volatility > 30:
                rec_text += f"\nHIGH VOLATILITY ALERT:\nVolatility: {volatility:.1f}% - Use smaller position sizes and wider stops\n"

            return rec_text

        except Exception as e:
            return f"Error generating recommendations: {str(e)}"

    def display_ta_error(self, error_msg):
        """Display error in TA panel"""
        self.ta_indicators_text.delete('1.0', tk.END)
        self.ta_indicators_text.insert('1.0', f"Error loading technical analysis:\n\n{error_msg}")
        self.overall_signal_var.set("ERROR")
        self.app.add_log_message("ERROR", f"TA Error: {error_msg}")

    def on_ta_settings_changed(self, event=None):
        """Handle TA settings changes"""
        if self.ta_auto_refresh_var.get() and not self.refresh_pending:
            # Delay refresh to avoid rapid updates
            self.after(500, self.refresh_technical_analysis)

    def refresh_technical_analysis(self):
        """Refresh technical analysis data and display"""
        if self.refresh_pending:
            return  # Prevent duplicate calls

        try:
            result = get_trading_symbol() # must return (exchange, symbol, instrument_code)
            if not result or len(result) != 3:
                self.display_ta_error("Symbol or instrument code not found in DB")
                return

            exchange, symbol, instrument_code = result
            instrument_code = int(instrument_code)
            timeframe = self.ta_timeframe_var.get()

            if not timeframe:
                timeframe = "1day"  # Default fallback
                self.ta_timeframe_var.set(timeframe)

            # Generate cache key
            cache_key = self.get_cache_key(symbol, instrument_code, timeframe)

            # Check cache first
            if self.is_cache_valid(cache_key) and cache_key in self.ta_indicators_cache:
                self.app.add_log_message("INFO", f"Using cached data for {symbol} [{timeframe}]")
                indicators = self.ta_indicators_cache[cache_key]
                signals = self.ta_analyzer.get_signal_summary(indicators)
                self.display_ta_results(indicators, signals, from_cache=True)
                return

            # Update status
            self.ta_indicators_text.delete('1.0', tk.END)
            self.ta_indicators_text.insert('1.0', f"Loading {timeframe} technical analysis...\n\n")
            self.refresh_pending = True

            def calculate_ta():
                try:
                    # Check if we have cached DataFrame for this timeframe
                    if cache_key in self.ta_data_cache and self.is_cache_valid(cache_key, max_age_minutes=10):
                        df = self.ta_data_cache[cache_key]
                        self.app.add_log_message("INFO", f"Using cached DataFrame for {symbol} [{timeframe}]")
                    else:
                        # Fetch fresh data
                        df = self.ta_analyzer.fetch_historical_data(
                            symbol,
                            instrument_code=instrument_code,
                            timeframe=timeframe,  # FIXED: Now uses actual timeframe variable
                            days_back=200
                        )

                        # Cache the DataFrame
                        if df is not None and not df.empty:
                            self.ta_data_cache[cache_key] = df

                    # Guard against None or empty DataFrame
                    if df is None or df.empty:
                        self.app.master.after(0, lambda: self.display_ta_error("No data available"))
                        return

                    # Calculate indicators
                    indicators = self.ta_analyzer.calculate_all_indicators(df, symbol)
                    indicators['symbol'] = symbol
                    indicators['instrument_code'] = instrument_code
                    indicators['timeframe'] = timeframe  # Add timeframe to indicators

                    # Generate signals
                    signals = self.ta_analyzer.get_signal_summary(indicators)

                    # Store in cache
                    self.ta_indicators_cache[cache_key] = indicators
                    self.ta_last_update[cache_key] = datetime.now()

                    # Update UI on main thread
                    self.app.master.after(0, lambda: self.display_ta_results(indicators, signals))

                except Exception as e:
                    error_msg = str(e) # Capture error message now
                    self.app.master.after(0, lambda: self.display_ta_error(error_msg))
                finally:
                    self.refresh_pending = False

            threading.Thread(target=calculate_ta, daemon=True).start()

        except Exception as e:
            self.display_ta_error(str(e))
            self.refresh_pending = False
