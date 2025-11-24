import pandas as pd
import numpy as np
from .backtest_data_quality import check_data_quality, print_quality_report, track_forward_fill_changes, print_forward_fill_report
from .backtest_time_delay_utils import apply_price_delay, validate_delay_configuration
from .backtest_timeframe_resampler import (resample_1h_to_timeframe, validate_timeframe, detect_current_timeframe, 
                                preview_resampling_timestamps, get_possible_offsets)

def load_and_prepare_data(factor_endpoint, asset, timeframe, initial_start_date, initial_end_date,
                          walk_forward_start_date, walk_forward_end_date, factor_column,
                          enable_delay=False, delay_time=10, timeframe_offset=0, force_resample_24h=False,
                          trading_asset=None):
    """Load primary factor data and prepare DataFrames for backtesting."""
    
    # Use trading_asset for price data if provided, otherwise use asset
    price_asset = trading_asset if trading_asset else asset
    
    # Validate timeframe
    is_valid_tf, error_msg_tf, hours_interval = validate_timeframe(timeframe)
    if not is_valid_tf:
        print(f"Timeframe validation error: {error_msg_tf}")
        exit()
    
    # Validate delay configuration
    is_valid, error_msg = validate_delay_configuration(enable_delay, delay_time, timeframe)
    if not is_valid:
        print(f"Delay configuration error: {error_msg}")
        enable_delay = False
    else:
        if enable_delay:
            print(f"Time delay enabled: {delay_time} minutes delay for {timeframe} data")
        else:
            print("Time delay disabled")
    
    # Determine source data timeframe and filename
    # Logic for choosing data source:
    # 1. For 1h: always use 1h data
    # 2. For 24h: use 24h data unless force_resample_24h is True
    # 3. For other timeframes: always use 1h data for resampling
    use_resampling = False
    
    if timeframe == '1h':
        # Always use 1h data for 1h timeframe
        source_timeframe = '1h'
        factor_filename = f"{factor_endpoint.replace('/', '_')}_{asset}_1h.csv"
        price_filename = f"market_price_usd_close_{price_asset}_1h.csv"
    elif timeframe == '24h' and not force_resample_24h:
        # Use original 24h data when available and not forced to resample
        source_timeframe = '24h'
        factor_filename = f"{factor_endpoint.replace('/', '_')}_{asset}_24h.csv"
        price_filename = f"market_price_usd_close_{price_asset}_24h.csv"
        print(f"Using original 24h data: {factor_filename}")
        if timeframe_offset != 0:
            print(f"Note: Offset {timeframe_offset}h ignored when using original 24h data. Set FORCE_RESAMPLE_24H=True to use offsets.")
    else:
        # Use 1h data for resampling (either non-1h/24h timeframes or forced 24h resampling)
        use_resampling = True
        source_timeframe = '1h'
        factor_filename = f"{factor_endpoint.replace('/', '_')}_{asset}_1h.csv"
        price_filename = f"market_price_usd_close_{price_asset}_1h.csv"
        if timeframe == '24h' and force_resample_24h:
            print(f"Force resampling 24h from 1h data (offset: {timeframe_offset}h)")
            print(f"24h data will use {timeframe_offset:02d}:00 daily timestamps")
        else:
            print(f"Loading 1h data for resampling to {timeframe} (offset: {timeframe_offset}h)")
    
    # Load factor data (signal data)
    try:
        df = pd.read_csv(factor_filename, index_col='timestamp', parse_dates=True)
        print(f"Loaded {source_timeframe} factor data: {factor_filename}")
        print(f"Factor data shape: {df.shape}, Date range: {df.index.min()} to {df.index.max()}")
        
        # Detect and verify the loaded timeframe
        detected_tf = detect_current_timeframe(df)
        print(f"Detected timeframe: {detected_tf}")
        
        # Handle price data based on same vs cross-asset
        if asset == price_asset:
            # Same-asset: Use existing 'price' if present, else load separate
            if 'price' in df.columns:
                print("Same-asset: Using existing 'price' column from factor data")
            else:
                print("Same-asset: No 'price' in factor data - loading separate CSV")
                try:
                    price_df = pd.read_csv(price_filename, index_col='timestamp', parse_dates=True)
                    print(f"Loaded {source_timeframe} price data: {price_filename}")
                    print(f"Price data shape: {price_df.shape}, Date range: {price_df.index.min()} to {price_df.index.max()}")
                except Exception as e:
                    print(f"Error loading price data file {price_filename}: {e}")
                    exit()
                
                # Merge
                df = df.merge(price_df[['price']], left_index=True, right_index=True, how='left')
                print(f"Merged data shape: {df.shape}")
        else:
            # Cross-asset: Always load trading asset prices and override
            print(f"Cross-asset: Loading prices for {price_asset} and overriding any existing 'price'")
            try:
                price_df = pd.read_csv(price_filename, index_col='timestamp', parse_dates=True)
                print(f"Loaded {source_timeframe} price data: {price_filename}")
                print(f"Price data shape: {price_df.shape}, Date range: {price_df.index.min()} to {price_df.index.max()}")
            except Exception as e:
                print(f"Error loading price data file {price_filename}: {e}")
                exit()
            
            # Merge
            df = df.merge(price_df[['price']], left_index=True, right_index=True, how='left', suffixes=('', '_trading'))
            df['price'] = df['price_trading'].combine_first(df['price'])  # Prefer trading prices
            df.drop('price_trading', axis=1, inplace=True)
            print(f"Merged cross-asset prices; shape: {df.shape}")
    
    except Exception as e:
        print(f"Error loading factor data file {factor_filename}: {e}")
        if use_resampling:
            print(f"Note: For {timeframe} backtesting, you need {source_timeframe} source data file: {factor_filename}")
        exit()

    # Apply time delay BEFORE resampling if enabled and using 1h source data
    # This preserves timing semantics for delay simulation
    if enable_delay and delay_time > 0 and source_timeframe == '1h':
        print(f"\n🕐 Applying time delay of {delay_time} minutes to 1h data before resampling...")
        print(f"   This ensures correct timing semantics for {timeframe} data")
        df = apply_price_delay(
            factor_df=df,
            asset=price_asset,  # Use trading asset for price delays
            timeframe=source_timeframe,  # Use dynamic source instead of '1h'
            delay_time=delay_time,
            initial_start_date=initial_start_date,
            walk_forward_end_date=walk_forward_end_date
        )

    # Resample data if needed (after time delay processing for 1h source data)
    if use_resampling:
        print(f"\n📊 Resampling delayed 1h data to {timeframe} with {timeframe_offset}h offset...")
        
        # Preview resampling if it's a small dataset
        if len(df) <= 24 * 7:  # Less than a week of data
            preview_resampling_timestamps(df, timeframe, timeframe_offset, preview_days=2)
        
        # Validate offset
        possible_offsets = get_possible_offsets(hours_interval)
        if timeframe_offset not in possible_offsets:
            print(f"Error: Invalid offset {timeframe_offset} for {timeframe}. Valid offsets: {possible_offsets}")
            exit()
        
        # Perform resampling
        df = resample_1h_to_timeframe(df, timeframe, timeframe_offset)
        
        if len(df) == 0:
            print(f"Error: No data after resampling to {timeframe} with offset {timeframe_offset}h")
            exit()

    # Apply time delay AFTER resampling if using original 24h data
    # This handles the case where we loaded original 24h data directly
    elif enable_delay and delay_time > 0 and source_timeframe == '24h':
        print(f"\n🕐 Applying time delay of {delay_time} minutes to 24h data...")
        df = apply_price_delay(
            factor_df=df,
            asset=price_asset,  # Use trading asset for price delays
            timeframe=timeframe,
            delay_time=delay_time,
            initial_start_date=initial_start_date,
            walk_forward_end_date=walk_forward_end_date
        )

    # Perform data quality checks
    quality_results = check_data_quality(df, timeframe, initial_start_date, walk_forward_end_date)
    print_quality_report(quality_results)
    
    # Handle missing data if needed
    if quality_results['missing_data']['missing_count'] > 0 or quality_results['null_values']['counts'].get(factor_column, 0) > 0:
        print("\nHandling missing data with forward fill...")
        original_df = df.copy()
        df = df.ffill()
        # If any remaining nulls, backward fill
        df = df.bfill()
        
        # Track and report forward fill changes
        fill_stats = track_forward_fill_changes(original_df, df)
        print_forward_fill_report(fill_stats)

    # Verify data availability
    if df.index.max() < pd.to_datetime(walk_forward_end_date):
        print(f"Warning: Data does not cover walk-forward period ending {walk_forward_end_date}. Max date:", df.index.max())
    if df.index.min() > pd.to_datetime(initial_start_date):
        print(f"Warning: Data does not cover initial period starting {initial_start_date}. Min date:", df.index.min())

    # Log final data summary
    print(f"\n✅ Final processed data summary:")
    print(f"   Signal Asset: {asset}")
    print(f"   Trading Asset: {price_asset}")
    print(f"   Timeframe: {timeframe}")
    print(f"   Offset: {timeframe_offset}h")
    print(f"   Shape: {df.shape}")
    print(f"   Delay applied: {'Yes' if enable_delay else 'No'}")
    print(f"   Date range: {df.index.min()} to {df.index.max()}")

    # Prepare DataFrames - use 'price' column (now contains trading asset price)
    try:
        initial_df = df.loc[initial_start_date:initial_end_date][['price', factor_column]].copy()
        initial_df['chg'] = initial_df['price'].pct_change().fillna(0)
        if initial_df.empty:
            raise ValueError("initial_df is empty")
    except Exception as e:
        print(f"Error preparing initial_df: {e}")
        exit()

    try:
        walk_forward_df = df.loc[walk_forward_start_date:walk_forward_end_date][['price', factor_column]].copy()
        walk_forward_df['chg'] = walk_forward_df['price'].pct_change().fillna(0)
        if walk_forward_df.empty:
            raise ValueError("walk_forward_df is empty")
    except Exception as e:
        print(f"Error preparing walk_forward_df: {e}")
        exit()

    try:
        combined_df_full = df.loc[initial_start_date:walk_forward_end_date][['price', factor_column]].copy()
        combined_df_full['chg'] = combined_df_full['price'].pct_change().fillna(0)
        combined_df_full['btc_pnl'] = combined_df_full['chg'].cumsum()
        if combined_df_full.empty:
            raise ValueError("combined_df_full is empty")
    except Exception as e:
        print(f"Error preparing combined_df_full: {e}")
        exit()

    return initial_df, walk_forward_df, combined_df_full