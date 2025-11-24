import pandas as pd
import numpy as np
import logging
from .backtest_timeframe_resampler import validate_timeframe

logger = logging.getLogger(__name__)

def apply_price_delay(factor_df, asset, timeframe, delay_time, initial_start_date, walk_forward_end_date):
    """
    Apply time delay to price data to simulate realistic market conditions.
    
    This function loads 10-minute price data and aligns it with factor data
    considering the delay_time (usually 10 minutes) between when factor data
    is labeled (XX:00) and when it becomes available (XX:10).
    
    IMPORTANT: This function requires 10-minute price data to work correctly.
    You cannot simulate proper delay without the appropriate granular data.
    
    Parameters:
    factor_df: DataFrame with factor data (index should be timestamps)
    asset: Asset symbol (e.g., 'BTC')
    timeframe: Target timeframe (e.g., '1h', '2h', '4h', '24h')
    delay_time: Delay in minutes (must be multiple of 10)
    initial_start_date: Start date for data
    walk_forward_end_date: End date for data
    
    Returns:
    DataFrame with delayed price data aligned to factor timestamps
    """
    
    if delay_time == 0:
        # No delay, return original price data
        print("Time delay disabled")
        return factor_df
        
    if delay_time % 10 != 0:
        raise ValueError(f"Delay time must be multiple of 10: {delay_time}")
    
    # Check if 10-minute price data exists - STRICT REQUIREMENT
    price_10m_filename = f"market_price_usd_close_{asset}_10m.csv"
    
    try:
        # Attempt to load 10-minute price data
        price_10m_df = pd.read_csv(price_10m_filename, index_col='timestamp', parse_dates=True)
        print(f"✅ Found and loaded 10m price data: {price_10m_filename}")
        print(f"   10m price data shape: {price_10m_df.shape}")
        print(f"   10m price data date range: {price_10m_df.index.min()} to {price_10m_df.index.max()}")
        
    except FileNotFoundError:
        error_msg = f"""
❌ CRITICAL ERROR: 10-minute price data not found!

Required file: {price_10m_filename}

🚨 DELAY FUNCTIONALITY CANNOT WORK WITHOUT 10-MINUTE DATA 🚨

The delay mechanism requires granular 10-minute price data to accurately simulate 
the {delay_time}-minute delay between factor data availability and trading execution.

Please ensure you have downloaded the 10-minute price data before enabling delay.

Available options:
1. Disable delay (set ENABLE_DELAY = False in main.py)
2. Download 10-minute price data using your data fetching script
3. Contact your data provider to get 10-minute price data

The backtest will NOT continue with delay enabled without proper 10-minute data.
        """
        print(error_msg)
        raise FileNotFoundError(f"Required 10-minute price data not found: {price_10m_filename}")
    
    except Exception as e:
        error_msg = f"""
❌ ERROR: Failed to load 10-minute price data

File: {price_10m_filename}
Error: {e}

Please check:
1. File exists and is readable
2. File has correct format (CSV with timestamp column)
3. File is not corrupted
        """
        print(error_msg)
        raise Exception(f"Failed to load 10-minute price data: {e}")
    
    try:
        print(f"🕐 Applying {delay_time}-minute delay using 10-minute price data")
        
        # Filter to required date range
        extended_start = pd.to_datetime(initial_start_date) - pd.Timedelta(days=1)  # Get extra day for safety
        extended_end = pd.to_datetime(walk_forward_end_date) + pd.Timedelta(days=1)
        
        price_10m_df = price_10m_df.loc[extended_start:extended_end]
        
        if len(price_10m_df) == 0:
            raise ValueError(f"No 10-minute price data found in date range {extended_start} to {extended_end}")
        
        print(f"   Filtered 10m data to date range: {len(price_10m_df)} records")
        print(f"   Date range: {price_10m_df.index.min()} to {price_10m_df.index.max()}")
        
        # Apply delay processing
        delayed_price_df = group_by_delay_period(
            df=price_10m_df.copy(),
            mode="last",
            resolution=timeframe,
            delay_time=delay_time
        )
        
        print(f"   Processed delayed price data: {len(delayed_price_df)} records")
        print(f"   Delayed data date range: {delayed_price_df.index.min()} to {delayed_price_df.index.max()}")
        
        # Align with factor data timestamps
        result_df = factor_df.copy()
        
        # Create a mapping from factor timestamps to delayed prices
        delayed_price_df.set_index('timestamp', inplace=True)
        
        # Merge factor data with delayed prices
        result_df = result_df.join(delayed_price_df[['price']], rsuffix='_delayed', how='left')
        
        # Use delayed price if available, otherwise keep original
        if 'price_delayed' in result_df.columns:
            # Count how many prices were successfully updated
            updated_count = result_df['price_delayed'].notna().sum()
            total_count = len(result_df)
            
            result_df['price'] = result_df['price_delayed'].fillna(result_df['price'])
            result_df.drop('price_delayed', axis=1, inplace=True)
            
            print(f"   ✅ Applied delay to {updated_count}/{total_count} price points ({updated_count/total_count*100:.1f}%)")
            
        # Recalculate price changes with delayed prices
        result_df['chg'] = result_df['price'].pct_change().fillna(0)
        
        print(f"✅ Successfully applied {delay_time}-minute delay using 10-minute price data")
        return result_df
        
    except Exception as e:
        error_msg = f"""
❌ ERROR: Failed to apply price delay

Error details: {e}

This indicates a problem with processing the 10-minute data or applying the delay logic.
Please check:
1. 10-minute data format and quality
2. Date ranges are compatible
3. Timeframe and delay parameters are valid
        """
        print(error_msg)
        raise Exception(f"Failed to apply price delay: {e}")


def group_by_delay_period(df, mode="last", resolution="24h", delay_time=10):
    """
    Group 10-minute data by delay periods for realistic timing.
    
    This function processes 10-minute price data to simulate the delay between
    when factor data is labeled and when it becomes available for trading.
    
    Parameters:
    df: DataFrame with 10-minute price data (must have 'price' column and datetime index)
    mode: Aggregation mode ('last' to use the last price in each period)
    resolution: Target resolution (e.g., '1h', '2h', '4h', '24h')
    delay_time: Delay in minutes
    
    Returns:
    DataFrame with processed price data aligned to delayed timing
    """
    
    # Ensure we have a copy to avoid modifying original
    df = df.copy()
    
    # Reset index to make timestamp a column
    df = df.reset_index()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df.set_index('timestamp', inplace=True)
    
    # Validate timeframe and get hours interval
    is_valid, error_msg, hours_interval = validate_timeframe(resolution)
    if not is_valid:
        raise ValueError(f"Invalid timeframe {resolution}: {error_msg}")
    
    # Define time offsets and expected group sizes based on resolution
    offset = -pd.Timedelta(minutes=delay_time)  # Negative offset for delay
    
    if hours_interval == 24:
        # For daily data: 144 10-minute bars per day (24 * 6)
        expected_size = 24 * 6  # 144 10-minute periods per day
        freq = 'D'  # Daily frequency for grouping
    elif hours_interval == 1:
        # For hourly data: 6 10-minute bars per hour
        expected_size = 6  # 6 10-minute periods per hour
        freq = 'H'  # Hourly frequency for grouping
    else:
        # For other timeframes (2h, 3h, 4h, 6h, 8h, 12h): use hours_interval * 6 bars
        expected_size = hours_interval * 6  # hours_interval * 6 10-minute periods
        freq = f'{hours_interval}H'  # Custom hourly frequency for grouping
    
    try:
        # Apply time offset to simulate delay
        df['temp_timestamp'] = (df.index + offset).floor(freq)
        
        # Group by the temporary timestamp
        grouped = df.groupby('temp_timestamp')
        
        # Filter groups that have the expected number of 10-minute bars
        # and aggregate using the specified mode
        if mode == "last":
            result_df = (
                grouped
                .filter(lambda x: len(x) >= expected_size * 0.8)  # Allow some tolerance for missing bars
                .groupby('temp_timestamp')
                .agg({'price': 'last'})  # Use last price in each period
                .reset_index()
                .rename(columns={'temp_timestamp': 'timestamp'})
            )
        else:
            raise ValueError(f"Unsupported aggregation mode: {mode}")
        
        print(f"   Processed {len(result_df)} periods with delay of {delay_time} minutes for {resolution} timeframe")
        return result_df
        
    except Exception as e:
        logger.error(f"Error in group_by_delay_period: {e}")
        # Don't provide fallback - fail fast with clear error
        raise Exception(f"Failed to process 10-minute data for delay: {e}")


def validate_delay_configuration(enable_delay, delay_time, timeframe):
    """
    Validate delay configuration parameters and check data availability.
    
    Parameters:
    enable_delay: Boolean flag to enable/disable delay
    delay_time: Delay time in minutes
    timeframe: Target timeframe (any supported timeframe: '1h', '2h', '4h', '24h', etc.)
    
    Returns:
    tuple: (is_valid, error_message)
    """
    
    if not enable_delay:
        return True, "Delay disabled"
    
    if delay_time <= 0:
        return False, "Delay time must be positive"
    
    if delay_time % 10 != 0:
        return False, "Delay time must be multiple of 10 minutes"
    
    # Validate that timeframe is supported by the timeframe_resampler
    is_valid_tf, error_msg_tf, _ = validate_timeframe(timeframe)
    if not is_valid_tf:
        return False, f"Invalid timeframe for delay: {error_msg_tf}"
    
    if delay_time > 120:
        print(f"⚠️  Warning: Large delay time ({delay_time} minutes) may not be realistic")
    
    # CRITICAL: Check if 10-minute data exists
    import os
    price_10m_filename = "market_price_usd_close_BTC_10m.csv"  # Assume BTC for validation
    
    if not os.path.exists(price_10m_filename):
        return False, f"""
❌ DELAY VALIDATION FAILED: 10-minute price data not found!

Required file: {price_10m_filename}

🚨 Delay functionality requires 10-minute price data to work correctly.
Please download the 10-minute price data before enabling delay.

Options:
1. Set ENABLE_DELAY = False in main.py
2. Download 10-minute price data
3. Run without delay for now
        """
    
    return True, "✅ Delay configuration valid and 10-minute data found" 