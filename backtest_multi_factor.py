import pandas as pd
import numpy as np
from backtest.backtest_time_delay_utils import apply_price_delay, validate_delay_configuration
from backtest.backtest_timeframe_resampler import (resample_1h_to_timeframe, validate_timeframe, detect_current_timeframe, 
                                get_possible_offsets)

def load_multi_factor_data(endpoint, asset, timeframe, initial_start, initial_end, wf_start, wf_end, column,
                          enable_delay=False, delay_time=10, timeframe_offset=0, force_resample_24h=False):
    """Load and prepare multi-factor data."""
    
    # Validate timeframe
    is_valid_tf, error_msg_tf, hours_interval = validate_timeframe(timeframe)
    if not is_valid_tf:
        print(f"Multi-factor timeframe validation error: {error_msg_tf}")
        exit()
    
    # Validate delay configuration
    is_valid, error_msg = validate_delay_configuration(enable_delay, delay_time, timeframe)
    if not is_valid:
        print(f"Multi-factor delay configuration error: {error_msg}")
        enable_delay = False
    else:
        if enable_delay:
            print(f"Multi-factor time delay enabled: {delay_time} minutes delay for {timeframe} data")
    
    # Determine source data timeframe and filename for multi-factor
    # Same logic as main factor data
    use_resampling = False
    
    if timeframe == '1h':
        # Always use 1h data for 1h timeframe
        source_timeframe = '1h'
        multi_factor_filename = f"{endpoint.replace('/', '_')}_{asset}_1h.csv"
    elif timeframe == '24h' and not force_resample_24h:
        # Use original 24h data when available and not forced to resample
        source_timeframe = '24h'
        multi_factor_filename = f"{endpoint.replace('/', '_')}_{asset}_24h.csv"
        print(f"Using original 24h multi-factor data: {multi_factor_filename}")
        if timeframe_offset != 0:
            print(f"Note: Multi-factor offset {timeframe_offset}h ignored when using original 24h data. Set FORCE_RESAMPLE_24H=True to use offsets.")
    else:
        # Use 1h data for resampling (either non-1h/24h timeframes or forced 24h resampling)
        use_resampling = True
        source_timeframe = '1h'
        multi_factor_filename = f"{endpoint.replace('/', '_')}_{asset}_1h.csv"
        if timeframe == '24h' and force_resample_24h:
            print(f"Force resampling 24h multi-factor from 1h data (offset: {timeframe_offset}h)")
            print(f"24h multi-factor data will use {timeframe_offset:02d}:00 daily timestamps")
        else:
            print(f"Loading 1h multi-factor data for resampling to {timeframe} (offset: {timeframe_offset}h)")
    
    try:
        multi_factor_df = pd.read_csv(multi_factor_filename, index_col='timestamp', parse_dates=True)
        print(f"Loaded multi-factor {source_timeframe} data: {multi_factor_filename}")
        
        # Detect timeframe
        detected_tf = detect_current_timeframe(multi_factor_df)
        print(f"Detected multi-factor timeframe: {detected_tf}")
        
    except Exception as e:
        print(f"Error loading multi-factor data file {multi_factor_filename}: {e}")
        if use_resampling:
            print(f"Note: For {timeframe} multi-factor backtesting, you need 1h source data file: {multi_factor_filename}")
        exit()
    
    # Apply time delay BEFORE resampling if enabled and using 1h source data
    # This preserves timing semantics for delay simulation
    if enable_delay and delay_time > 0 and source_timeframe == '1h':
        print(f"\n🕐 Applying time delay to multi-factor 1h data before resampling...")
        multi_factor_df = apply_price_delay(
            factor_df=multi_factor_df,
            asset=asset,
            timeframe='1h',  # Apply delay at 1h level
            delay_time=delay_time,
            initial_start_date=initial_start,
            walk_forward_end_date=wf_end
        )

    # Resample multi-factor data if needed (after time delay processing for 1h source data)
    if use_resampling:
        print(f"\n📊 Resampling delayed multi-factor 1h data to {timeframe} with {timeframe_offset}h offset...")
        
        # Validate offset
        possible_offsets = get_possible_offsets(hours_interval)
        if timeframe_offset not in possible_offsets:
            print(f"Error: Invalid multi-factor offset {timeframe_offset} for {timeframe}. Valid offsets: {possible_offsets}")
            exit()
        
        # Perform resampling
        multi_factor_df = resample_1h_to_timeframe(multi_factor_df, timeframe, timeframe_offset)
        
        if len(multi_factor_df) == 0:
            print(f"Error: No multi-factor data after resampling to {timeframe} with offset {timeframe_offset}h")
            exit()
    
    # Apply time delay AFTER resampling if using original 24h data
    elif enable_delay and delay_time > 0 and source_timeframe == '24h':
        print(f"\n🕐 Applying time delay to multi-factor 24h data...")
        multi_factor_df = apply_price_delay(
            factor_df=multi_factor_df,
            asset=asset,
            timeframe=timeframe,
            delay_time=delay_time,
            initial_start_date=initial_start,
            walk_forward_end_date=wf_end
        )

    try:
        initial_multi_factor_df = multi_factor_df.loc[initial_start:initial_end][['price', column]].copy()
        initial_multi_factor_df['chg'] = initial_multi_factor_df['price'].pct_change().fillna(0)
        if initial_multi_factor_df.empty:
            raise ValueError("initial_multi_factor_df is empty")
    except Exception as e:
        print(f"Error preparing initial_multi_factor_df: {e}")
        exit()

    try:
        walk_forward_multi_factor_df = multi_factor_df.loc[wf_start:wf_end][['price', column]].copy()
        walk_forward_multi_factor_df['chg'] = walk_forward_multi_factor_df['price'].pct_change().fillna(0)
        if walk_forward_multi_factor_df.empty:
            raise ValueError("walk_forward_multi_factor_df is empty")
    except Exception as e:
        print(f"Error preparing walk_forward_multi_factor_df: {e}")
        exit()

    try:
        combined_multi_factor_df = multi_factor_df.loc[initial_start:wf_end][['price', column]].copy()
        combined_multi_factor_df['chg'] = combined_multi_factor_df['price'].pct_change().fillna(0)
        if combined_multi_factor_df.empty:
            raise ValueError("combined_multi_factor_df is empty")
    except Exception as e:
        print(f"Error preparing combined_multi_factor_df: {e}")
        exit()

    return initial_multi_factor_df, walk_forward_multi_factor_df, combined_multi_factor_df

def apply_multi_factor(temp_df, factor_column, multi_factor_df, multi_factor_column, calc_type):
    """Apply multi-factor calculation."""
    if multi_factor_df is None:
        return temp_df

    multi_factor_temp_df = multi_factor_df[['price', 'chg', multi_factor_column]].copy()
    multi_factor_temp_df = multi_factor_temp_df.reindex(temp_df.index, method='nearest').dropna()

    factor_a = temp_df[factor_column]
    factor_b = multi_factor_temp_df[multi_factor_column]

    if calc_type == 'A+B':
        temp_df[factor_column] = factor_a + factor_b
    elif calc_type == 'A-B':
        temp_df[factor_column] = factor_a - factor_b
    elif calc_type == 'A/B':
        temp_df[factor_column] = factor_a / factor_b.replace(0, np.nan)
    elif calc_type == 'A*B':
        temp_df[factor_column] = factor_a * factor_b
    else:
        raise ValueError("Invalid multi_factor_calc_type. Must be 'A+B', 'A-B', 'A/B', or 'A*B'.")

    return temp_df