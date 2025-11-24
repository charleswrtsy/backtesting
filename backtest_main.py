import sys
import os

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# PERFORMANCE OPTIMIZATION: Enable multi-threading for faster backtesting
import multiprocessing
cpu_count = multiprocessing.cpu_count()
thread_count = min(cpu_count, 8)  # Use up to 8 threads

os.environ['OMP_NUM_THREADS'] = str(thread_count)
os.environ['MKL_NUM_THREADS'] = str(thread_count)
os.environ['NUMEXPR_MAX_THREADS'] = str(thread_count)
os.environ['OPENBLAS_NUM_THREADS'] = str(thread_count)

print(f"🚀 Multi-threading enabled: {thread_count} threads (CPU cores: {cpu_count})")

import pandas as pd
import numpy as np
from backtest.backtest_data_loader import load_and_prepare_data
from backtest.backtest_data_quality import check_data_quality, print_quality_report
from backtest.backtest_metrics import calculate_bnh_metrics
from backtest.backtest_mode_selection import run_mode_selection
from backtest.backtest_multi_factor import load_multi_factor_data

# MEMORY OPTIMIZATION: Use pandas defaults for memory efficiency
pd.set_option('display.max_rows', 100)
pd.set_option('display.max_columns', 100)
pd.set_option('display.width', 1000)

# Using pandas calculations (reliable and fast)
print("📊 Using pandas calculations for backtesting")

# ================================
# QUICK START GUIDE
# ================================
# 
# SINGLE-ASSET MODE (Default):
# 1. Set MULTI_ASSET_MODE = False
# 2. Configure ASSET, FACTOR_ENDPOINT, MODE, etc.
# 3. Run: python backtest_main.py
# 
# MULTI-ASSET MODE (New):
# 1. Set MULTI_ASSET_MODE = True
# 2. Configure FACTOR_ENDPOINT, MODE, etc. (same strategy for all assets)
# 3. Optionally modify MULTI_ASSET_LIST to change which assets to test
# 4. Run: python backtest_main.py
# 5. Get: Individual backtest results + comparison charts + summary table
# 
# ================================


# --- Configurable Parameters ---
INITIAL_START_DATE = '2020-01-01'
INITIAL_END_DATE = '2023-12-31'
WALK_FORWARD_BASE_DATE = '2024-01-01'
WALK_FORWARD_WINDOW_DAYS = 60
WALK_FORWARD_END_DATE = '2025-08-11'

# Calculate WALK_FORWARD_START_DATE dynamically
WALK_FORWARD_START_DATE = (pd.to_datetime(WALK_FORWARD_BASE_DATE) -
                          pd.Timedelta(days=WALK_FORWARD_WINDOW_DAYS)).strftime('%Y-%m-%d')

ASSET = 'BTC'  # Signal asset (BNB price data)
TRADING_ASSET = 'BTC'  # Trading asset (BTC for P&L calculation)

# ================================
# MULTI-ASSET CONFIGURATION
# ================================
# Multi-asset functionality is available through Mode 6 in the menu:
# - Mode 6: Multi-asset full optimization with interactive selection and combined PnL curves
# Note: Mode 5 is Multi-Timeframe Sharpe Heatmap (different timeframes & offsets)

MULTI_ASSET_LIST = ['BNB', 'XRP', 'SOL', 'BTC', 'ETH', 'LINK', 'ADA', 'DOGE', 'TRX', 'HBAR','BCH', 'AVAX', 'LTC','DOT','XMR','PEPE','AAVE','NEAR'] # , 'ADA' # Available assets for multi-asset modes
# MULTI_ASSET_LIST = ['BNB', 'XRP', 'SOL', 'BTC', 'ETH', 'LINK', 'DOGE', 'TRX','SHIB','PEPE','CRO','AAVE','NEAR'] # 'ADA'] # , 'ADA' # Available assets for multi-asset modes

STRATEGY_TYPE = '01'  # '01' = Long-only, '02' = Short-only, '03' = Long-short, '04' = Long-Long
MODE = 'zscore'  #'zscore', 'robust', 'robust_2', 'percentile', 'percentile_centered', 'raw', 'rsi', 'macd', 'maDiff'

# Position Sizing Mode
POSITION_MODE = 'threshold'  # 'threshold' = binary (0,1,-1), 'dynamic' = proportional to signal strength

TRADE_STYLE = 'momentum'
# TRADE_STYLE = 'reversion'
TRANSFORMATION = ''  # 'roc', 'cumsum', 'fft', 'log', 'rolling_ma', 'inverse' or '' (none)
TRANSFORMATION_WINDOW = 1
TRANSFORMATION_WINDOW_LIST = [14]  # Used if TRANSFORMATION is enabled
TIMEFRAME = '24h'  # Supported: '1h', '2h', '3h', '4h', '6h', '8h', '12h', '24h'
TIMEFRAME_OFFSET = 0  # Starting hour offset (0=00:00, 1=01:00, etc.) - only for non-1h/24h timeframes
FORCE_RESAMPLE_24H = False  # If True, resample 24h from 1h data instead of using original 24h files
FACTOR_ENDPOINT = 'market/price_usd_close'
FACTOR_COLUMN = 'value'

# Set thresholds and trade style based on MODE
if MODE not in ['rsi', 'macd']:
    # PERFORMANCE OPTIMIZATION: Comprehensive window range with multi-threading
    # WINDOW_LIST = np.arange(50, 2000, 50)  # Full range with 50-step increments
    WINDOW_LIST = np.arange(5, 200, 5)  # For quick testing
    if MODE == 'percentile':
        # For percentile mode, thresholds are percentile-based (0 to 1 range)
        THRESHOLD_LIST = np.round(np.arange(0.1, 1.0, 0.05), decimals=2)
    elif MODE == 'percentile_centered':
        # For centered percentile mode, thresholds are (-1 to +1 range)
        THRESHOLD_LIST = np.round(np.arange(-0.9, 1.0, 0.1), decimals=1)
    elif MODE == 'raw':
        # For raw mode, use wider range since factor values are unbounded
        THRESHOLD_LIST = np.round(np.arange(-10, 11, 1), decimals=1)
        print(f"⚠️  WARNING: RAW mode uses factor values directly. Threshold range: {THRESHOLD_LIST[0]} to {THRESHOLD_LIST[-1]}")
        print("   Consider using zscore/robust modes for better threshold interpretation.")
    elif MODE == 'maDiff':
        # For maDiff mode, thresholds represent percentage deviations from moving average
        THRESHOLD_LIST = np.round(np.arange(0.01, 0.21, 0.01), decimals=3)  # 1% to 20% deviation
        print(f"ℹ️  INFO: maDiff mode uses percentage deviations. Threshold range: {THRESHOLD_LIST[0]*100:.1f}% to {THRESHOLD_LIST[-1]*100:.1f}%")
    else:
        # For zscore, robust, robust_2 modes (standard normalized ranges)
        THRESHOLD_LIST = np.round(np.arange(-1, 2.5, 0.1), decimals=1)
    # TRADE_STYLE = 'momentum'
elif MODE == 'rsi':
    WINDOW_LIST = np.arange(10, 50, 1)  # RSI typically uses 14-day window
    THRESHOLD_LIST = np.arange(10, 90, 2)  # RSI oversold/overbought levels: 20, 25, ..., 80
    # TRADE_STYLE = 'reversion'  # Reversion is better for RSI
elif MODE == 'macd':
    WINDOW_LIST1 = np.arange(5, 100, 5)  # Fast MA window
    WINDOW_LIST2 = np.arange(30, 200, 5)  # Slow MA window
    # For MACD, threshold represents the slow MA period, not a signal threshold
    # The actual MACD signal is the histogram (MACD line - Signal line)
    THRESHOLD_LIST = WINDOW_LIST2  # Slow MA periods
    WINDOW_LIST = WINDOW_LIST1     # Fast MA periods
    # TRADE_STYLE = 'momentum'  # Momentum aligns with MA crossover logic
else:
    raise ValueError("Invalid MODE. Must be 'zscore', 'robust', 'robust_2', 'percentile', 'percentile_centered', 'raw', 'rsi', 'macd', or 'maDiff'")

# Multi-Factor Parameters
MULTI_FACTOR = 'off'  # 'on' or 'off'
MULTI_FACTOR_ENDPOINT_B = 'market/price_usd_close'
MULTI_FACTOR_COLUMN_B = 'value'
MULTI_FACTOR_CALC_TYPE = 'A*B'  # 'A+B', 'A-B', 'A/B', 'A*B'

# Trading Parameters
MAKER_FEE = 0.0004
TAKER_FEE = 0.0004
TRADE_SIZE = 1

# Time Delay Parameters
ENABLE_DELAY = True   # Enable/disable delay mechanism (set to True to enable)
DELAY_TIME = 10       # Delay in minutes (must be multiple of 10)

# ================================
# PLATEAU DETECTION CONFIGURATION
# ================================
# Enable automated plateau detection for parameter optimization
ENABLE_PLATEAU_DETECTION = True  # Set to False to disable plateau detection

# Plateau detection sensitivity settings
PLATEAU_SHARPE_THRESHOLD = 1.6    # Minimum Sharpe ratio to consider (0.5 = more sensitive, 1.0 = stricter)
PLATEAU_STABILITY_THRESHOLD = 0.1  # Maximum local variance for stability (0.2 = more sensitive, 0.1 = stricter)
# Note: Lower variance values = more stable regions. This threshold sets the maximum allowed variance.

# Plateau coverage filter (prevents overly large plateaus that cover too much parameter space)
PLATEAU_MAX_COVERAGE = 0.3  # Maximum plateau coverage (0.3 = 30%, 0.5 = 50%, 0.8 = 80%)
# Note: Higher values = more permissive, lower values = more strict. 0.3 is recommended to avoid false positives.

# Plateau detection window sizes for stability calculation
PLATEAU_STABILITY_WINDOWS = [3, 5]  # Sliding window sizes for local variance calculation (optimized for precise detection)

# Plateau detection window weights (must sum to 1.0)
# Higher weights = more influence on final stability calculation
PLATEAU_WINDOW_WEIGHTS = {
    3: 0.6,  # 3×3 window gets 60% weight (high precision for dense grid)
    5: 0.4   # 5×5 window gets 40% weight (balanced coverage)
}

# No display settings - use pandas defaults (memory efficient)

if __name__ == '__main__' and __package__ is None:
    __package__ = 'backtest'

# ================================
# MULTI-ASSET CONFIGURATION
# ================================

def main():
    """Main function - runs backtest system with mode selection menu."""
    
    # Standard backtesting mode with menu selection (includes multi-asset mode 6)
    print(f"📊 BACKTESTING SYSTEM")
    print(f"🎯 Asset: {ASSET} | Factor: {FACTOR_ENDPOINT}")
    print(f"📈 Mode: {MODE} | Style: {TRADE_STYLE}")
    print("=" * 60)
    
    # Load and prepare data
    initial_df, walk_forward_df, combined_df_full = load_and_prepare_data(
        FACTOR_ENDPOINT, ASSET, TIMEFRAME, INITIAL_START_DATE, INITIAL_END_DATE,
        WALK_FORWARD_START_DATE, WALK_FORWARD_END_DATE, FACTOR_COLUMN,
        enable_delay=ENABLE_DELAY, delay_time=DELAY_TIME, timeframe_offset=TIMEFRAME_OFFSET,
        force_resample_24h=FORCE_RESAMPLE_24H, trading_asset=TRADING_ASSET
    )

    # Load multi-factor data if enabled
    if MULTI_FACTOR == 'on':
        initial_multi_factor_df, walk_forward_multi_factor_df, combined_multi_factor_df = load_multi_factor_data(
            MULTI_FACTOR_ENDPOINT_B, ASSET, TIMEFRAME, INITIAL_START_DATE, INITIAL_END_DATE,
            WALK_FORWARD_START_DATE, WALK_FORWARD_END_DATE, MULTI_FACTOR_COLUMN_B,
            enable_delay=ENABLE_DELAY, delay_time=DELAY_TIME, timeframe_offset=TIMEFRAME_OFFSET,
            force_resample_24h=FORCE_RESAMPLE_24H
        )
    else:
        initial_multi_factor_df = None
        walk_forward_multi_factor_df = None
        combined_multi_factor_df = None

    # Calculate BNH metrics
    initial_bnh_metrics = calculate_bnh_metrics(initial_df, TIMEFRAME)
    walk_forward_bnh_metrics = calculate_bnh_metrics(walk_forward_df, TIMEFRAME)

    # Run mode selection and backtesting (original behavior)
    run_mode_selection(
        initial_df, walk_forward_df, combined_df_full, initial_multi_factor_df, walk_forward_multi_factor_df,
        combined_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics, timeframe_offset=TIMEFRAME_OFFSET
    )

if __name__ == "__main__":
    main()