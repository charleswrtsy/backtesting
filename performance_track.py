import pandas as pd
import numpy as np
import datetime
from pathlib import Path
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from strategy.strategy_config import ASSETS
import os

def get_delay_configuration():
    """Get delay configuration from user"""
    print("\n=== DELAY CONFIGURATION ===")
    print("Delay simulates realistic trading conditions by accounting for the time")
    print("between when factor data becomes available and when trades are executed.")
    print("This requires 10-minute price data files to work correctly.")
    
    while True:
        enable_delay_input = input("Enable delay simulation? (y/n): ").lower().strip()
        if enable_delay_input in ['y', 'yes']:
            enable_delay = True
            break
        elif enable_delay_input in ['n', 'no']:
            enable_delay = False
            break
        else:
            print("Please enter 'y' or 'n'")
    
    if not enable_delay:
        print("Delay simulation disabled")
        return False, 0
    
    # Check if 10-minute data exists
    btc_10m_file = "market_price_usd_close_BTC_10m.csv"
    eth_10m_file = "market_price_usd_close_ETH_10m.csv"
    
    if not os.path.exists(btc_10m_file) and not os.path.exists(eth_10m_file):
        print(f"\n⚠️  WARNING: 10-minute price data not found!")
        print(f"Required files: {btc_10m_file} or {eth_10m_file}")
        print("Delay simulation requires 10-minute price data to work correctly.")
        print("Continuing without delay simulation.")
        return False, 0
    
    print(f"✅ 10-minute price data found")
    
    while True:
        try:
            delay_time = int(input("Enter delay time in minutes (must be multiple of 10, e.g., 10, 20, 30): "))
            if delay_time > 0 and delay_time % 10 == 0:
                break
            else:
                print("Delay time must be positive and a multiple of 10 minutes")
        except ValueError:
            print("Please enter a valid number")
    
    print(f"✅ Delay configuration: {delay_time} minutes")
    return True, delay_time

def apply_delay_to_data(df, asset, delay_time):
    """
    Apply delay to price data using 10-minute data.
    This simulates the delay between factor data availability and trade execution.
    Uses the same sophisticated approach as backtest.
    """
    if delay_time == 0:
        return df
    
    # Load 10-minute price data
    price_10m_filename = f"market_price_usd_close_{asset}_10m.csv"
    
    try:
        price_10m_df = pd.read_csv(price_10m_filename, index_col='timestamp', parse_dates=True)
        print(f"✅ Loaded 10-minute price data for {asset}")
    except FileNotFoundError:
        print(f"⚠️  10-minute price data not found for {asset}: {price_10m_filename}")
        print("Continuing without delay for this asset")
        return df
    
    # Filter to required date range
    start_date = df.index.min() - pd.Timedelta(days=1)
    end_date = df.index.max() + pd.Timedelta(days=1)
    price_10m_df = price_10m_df.loc[start_date:end_date]
    
    if len(price_10m_df) == 0:
        print(f"⚠️  No 10-minute data in date range for {asset}")
        return df
    
    # Use the same sophisticated delay logic as backtest
    print(f"🕐 Applying {delay_time}-minute delay using backtest-style logic")
    
    # Determine timeframe and frequency
    if '_1h' in str(df.index.freq) or df.index.freq == 'H' or len(df) > 24*365:  # Likely hourly
        freq = 'H'
        expected_size = 6  # 6 10-minute periods per hour
    else:  # Daily or other
        freq = 'D'
        expected_size = 24 * 6  # 144 10-minute periods per day
    
    # Apply time offset to simulate delay (same as backtest)
    offset = -pd.Timedelta(minutes=delay_time)  # Negative offset for delay
    
    # Create temporary timestamp for grouping
    price_10m_df = price_10m_df.reset_index()
    price_10m_df['temp_timestamp'] = (price_10m_df['timestamp'] + offset).dt.floor(freq)
    
    # Group by the temporary timestamp and aggregate
    grouped = price_10m_df.groupby('temp_timestamp')
    
    # Filter groups that have the expected number of 10-minute bars
    # and aggregate using 'last' mode (same as backtest)
    delayed_price_df = (
        grouped
        .filter(lambda x: len(x) >= expected_size * 0.8)  # Allow some tolerance for missing bars
        .groupby('temp_timestamp')
        .agg({'price': 'last'})  # Use last price in each period
        .reset_index()
        .rename(columns={'temp_timestamp': 'timestamp'})
    )
    
    # Set timestamp as index for merging
    delayed_price_df.set_index('timestamp', inplace=True)
    
    # Merge with original factor data
    result_df = df.copy()
    result_df = result_df.join(delayed_price_df[['price']], rsuffix='_delayed', how='left')
    
    # Use delayed price if available, otherwise keep original
    if 'price_delayed' in result_df.columns:
        # Count how many prices were successfully updated
        updated_count = result_df['price_delayed'].notna().sum()
        total_count = len(result_df)
        
        result_df['price'] = result_df['price_delayed'].fillna(result_df['price'])
        result_df.drop('price_delayed', axis=1, inplace=True)
        
        print(f"   ✅ Applied delay to {updated_count}/{total_count} price points ({updated_count/total_count*100:.1f}%)")
    
    # Recalculate percentage change with delayed prices
    result_df['pct_change'] = result_df['price'].pct_change().fillna(0)
    
    print(f"✅ Successfully applied {delay_time}-minute delay using backtest-style logic")
    
    return result_df

def recalculate_pnl(df, trading_fee=0.0004, trade_size=1.0):
    """
    Recalculate PNL using the same formula as backtest: pnl = pos_t-1 * chg - fee_return
    """
    df = df.copy()
    
    # Calculate position from previous period
    df['pos_t-1'] = df['pos'].shift(1).fillna(0)
    
    # Calculate trades and fees (matching backtest logic)
    df['pos_prev'] = df['pos'].shift(1).fillna(0)
    df['trade'] = np.where(df['pos'] != df['pos_prev'], 1, 0)
    
    # Calculate if it's a complete reversal (from -1 to 1 or 1 to -1)
    df['is_reversal'] = np.abs(df['pos'] - df['pos_prev']) == 2
    
    # Apply double fees for complete reversals (matching backtest)
    df['fee_usdt'] = np.where(
        df['trade'] == 1,
        np.where(
            df['is_reversal'],
            trading_fee * 2 * trade_size * df['price'],  # Double fee for reversals
            trading_fee * trade_size * df['price']  # Normal fee
        ),
        0
    )
    
    # Calculate P&L using chg instead of pct_change (matching backtest)
    if 'chg' in df.columns:
        df['gross_pnl'] = df['pos_t-1'] * df['chg']
    else:
        # Fallback to pct_change if chg not available
        df['gross_pnl'] = df['pos_t-1'] * df['pct_change']
    
    # Calculate fee return (matching backtest)
    df['fee_return'] = df['fee_usdt'].shift(1) / (trade_size * df['price'].shift(1))
    df['net_pnl'] = df['gross_pnl'] - df['fee_return'].fillna(0)
    df['cumu'] = df['net_pnl'].cumsum()
    
    # Keep original column names for compatibility
    df['pnl'] = df['net_pnl']
    
    return df

def calculate_metrics(pnl_series, timeframe_days, period_days=None):
    if len(pnl_series) < 2:
        return {
            'sharpe_ratio': 0, 'annualized_return': 0, 'max_drawdown': np.nan, 'calmar_ratio': np.nan,
            'current_drawdown': np.nan, 'current_drawdown_period': np.nan, 'average_dd': np.nan, 
            'average_drawdown_period': np.nan, 'sr_cr': np.nan, 'sr_sqrt_cr': np.nan, 'sr_mdd': np.nan, 
            'sr_sqrt_mdd': np.nan, 'suggested_weight_sr': np.nan, 'suggested_weight_sr_cr': np.nan,
            'suggested_weight_sr_sqrt_cr': np.nan, 'suggested_weight_sr_mdd': np.nan, 'suggested_weight_sr_sqrt_mdd': np.nan
        }
    
    # Align with backtest approach: calculate metrics only on non-null data
    # This excludes periods when strategy had no data (like window periods or missing data)
    calc_df = pnl_series.dropna()
    
    if len(calc_df) < 2:
        return {
            'sharpe_ratio': 0, 'annualized_return': 0, 'max_drawdown': np.nan, 'calmar_ratio': np.nan,
            'current_drawdown': np.nan, 'current_drawdown_period': np.nan, 'average_dd': np.nan, 
            'average_drawdown_period': np.nan, 'sr_cr': np.nan, 'sr_sqrt_cr': np.nan, 'sr_mdd': np.nan, 
            'sr_sqrt_mdd': np.nan, 'suggested_weight_sr': np.nan, 'suggested_weight_sr_cr': np.nan,
            'suggested_weight_sr_sqrt_cr': np.nan, 'suggested_weight_sr_mdd': np.nan, 'suggested_weight_sr_sqrt_mdd': np.nan
        }
    
    if period_days:
        cutoff = calc_df.index[-1] - pd.Timedelta(days=period_days)
        calc_df = calc_df[calc_df.index >= cutoff]
    
    # Calculate metrics on non-null data (matches backtest approach exactly)
    mean_return = calc_df.mean()
    std_return = calc_df.std()
    sharpe_ratio = (mean_return / std_return) * np.sqrt(365) if std_return != 0 else 0
    annualized_return = mean_return * 365
    
    # For cumulative PnL, use the full series for proper drawdown calculation
    # This captures the full portfolio performance including inactive periods
    cumu_pnl = pnl_series.cumsum()
    
    # Calculate drawdown
    running_max = cumu_pnl.cummax()
    drawdown = (running_max - cumu_pnl)
    max_drawdown = drawdown.max() if not drawdown.empty else np.nan
    current_drawdown = drawdown.iloc[-1] if not drawdown.empty else np.nan
    
    # Calculate current drawdown period
    if not np.isnan(current_drawdown) and current_drawdown > 0:
        # Find the last peak
        last_peak_idx = cumu_pnl[cumu_pnl == running_max.iloc[-1]].index[-1]
        if isinstance(cumu_pnl.index[-1], pd.Timestamp) and isinstance(last_peak_idx, pd.Timestamp):
            current_drawdown_period = (cumu_pnl.index[-1] - last_peak_idx).days
        else:
            current_drawdown_period = np.nan
    else:
        current_drawdown_period = 0

    # Calculate average drawdown and period
    drawdown_series = drawdown[drawdown > 0]
    average_dd = drawdown_series.mean() if not drawdown_series.empty else np.nan
    
    # Simple average drawdown period (this is a simplified calculation)
    average_drawdown_period = 30  # Placeholder - could be calculated more precisely
    
    calmar_ratio = annualized_return / max_drawdown if max_drawdown != 0 and not np.isnan(max_drawdown) else np.nan
    
    # Calculate additional ratios
    sr_cr = sharpe_ratio * calmar_ratio if not np.isnan(calmar_ratio) else np.nan
    sr_sqrt_cr = sharpe_ratio * np.sqrt(calmar_ratio) if not np.isnan(calmar_ratio) and calmar_ratio > 0 else np.nan
    sr_mdd = sharpe_ratio / max_drawdown if max_drawdown != 0 and not np.isnan(max_drawdown) else np.nan
    sr_sqrt_mdd = sharpe_ratio / np.sqrt(max_drawdown) if max_drawdown > 0 and not np.isnan(max_drawdown) else np.nan

    return {
        'sharpe_ratio': sharpe_ratio,
        'annualized_return': annualized_return,
        'max_drawdown': max_drawdown, 
        'calmar_ratio': calmar_ratio,
        'current_drawdown': current_drawdown,
        'current_drawdown_period': current_drawdown_period,
        'average_dd': average_dd,
        'average_drawdown_period': average_drawdown_period,
        'sr_cr': sr_cr,
        'sr_sqrt_cr': sr_sqrt_cr,
        'sr_mdd': sr_mdd,
        'sr_sqrt_mdd': sr_sqrt_mdd,
        'suggested_weight_sr': np.nan,  # Will be calculated later
        'suggested_weight_sr_cr': np.nan,
        'suggested_weight_sr_sqrt_cr': np.nan,
        'suggested_weight_sr_mdd': np.nan,
        'suggested_weight_sr_sqrt_mdd': np.nan
    }

def load_all_data(start_date, end_date, enable_delay=False, delay_time=0):
    all_pnl = {}
    all_pos = {}
    all_names = []
    all_bnh = {}
    asset_successful = {}
    loaded_count = 0

    # Load BTC and ETH price data for buy-and-hold comparison
    bnh_data = {}
    for asset in ['BTC', 'ETH']:
        price_file = f"market_price_usd_close_{asset}_24h.csv"
        try:
            print(f'DEBUG: Loading price data for {asset} buy-and-hold from {price_file}')
            df_price = pd.read_csv(price_file)
            df_price['timestamp'] = pd.to_datetime(df_price['timestamp'], errors='coerce')
            df_price = df_price.dropna(subset=['timestamp'])
            df_price = df_price.set_index('timestamp')
            df_price = df_price[(df_price.index >= start_date) & (df_price.index <= end_date)]
            
            if len(df_price) > 0:
                # Handle different price column names (price or v)
                price_col = 'price' if 'price' in df_price.columns else 'v'
                if price_col in df_price.columns:
                    # Calculate buy-and-hold returns (position = 1 always)
                    df_price['pct_change'] = df_price[price_col].pct_change().fillna(0)
                    bnh_data[asset] = {
                        'pnl': df_price['pct_change'],  # Daily returns for BNH
                        'pos': pd.Series(1, index=df_price.index),  # Always position = 1
                        'price': df_price[price_col]
                    }
                    print(f'✅ Successfully loaded {asset} buy-and-hold data, {len(df_price)} rows')
                else:
                    print(f'DEBUG: No price column found for {asset}')
            else:
                print(f'DEBUG: No data in date range for {asset}')
        except Exception as e:
            print(f'DEBUG: Error loading {asset} price data: {e}')

    for asset in ASSETS:
        strategies = ASSETS[asset]['strategies']
        pnl_files = [f"{config['name']}_{config['factor'].replace('/', '_')}_PnL.csv" for config in strategies]
        short_names = [f"{config['name']}_{config['factor'].split('/')[-1]}_{asset}" for config in strategies]
        successful_indices = []
        asset_price = None

        for i, csv_path in enumerate(pnl_files):
            print(f'DEBUG: Trying to load {csv_path} for {asset}')
            try:
                df = pd.read_csv(csv_path)
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')  # Fix early
                df = df.dropna(subset=['timestamp'])  # Drop invalid dates
                df = df.set_index('timestamp')
                df = df[(df.index >= start_date) & (df.index <= end_date)]
                print(f'DEBUG: Filtered rows for {csv_path}: {len(df)}')
                if len(df) < 50 or 'pnl' not in df or 'pos' not in df:
                    print(f'DEBUG: Skipped {csv_path} - too few rows or missing columns')
                    continue
                
                # Apply delay BEFORE resampling (if enabled)
                if enable_delay and delay_time > 0:
                    print(f'DEBUG: Applying {delay_time}-minute delay to {csv_path}')
                    df = apply_delay_to_data(df, asset, delay_time)
                    # Recalculate PNL with delayed prices
                    df = recalculate_pnl(df)
                    print(f'DEBUG: Recalculated PNL with delay for {csv_path}')
                
                # Add chg column to match backtest (if not present)
                if 'chg' not in df.columns:
                    df['chg'] = df['pct_change']
                
                # Resample hourly to daily (if needed) - match backtest approach
                if '_1h' in csv_path:
                    # Use same resampling logic as backtest
                    df = df.resample('D').agg({
                        'pnl': 'sum', 
                        'pos': 'last', 
                        'price': 'last',
                        'chg': 'sum',  # Sum the changes for daily
                        'pct_change': 'sum'  # Keep pct_change for compatibility
                    })
                
                if df.empty:
                    print(f'DEBUG: {csv_path} empty after filter')
                    continue
                print(f'DEBUG: Head of {csv_path}:\n{df.head(2)}')  # Show sample
                col = f'strat_{len(all_pnl) + 1}'
                all_pnl[col] = df['pnl']
                all_pos[col] = df['pos']
                all_names.append(short_names[i])
                successful_indices.append(i)
                loaded_count += 1
                if 'price' in df:
                    print(f"DEBUG: Price present in {csv_path} for {asset}, rows={len(df['price'])}")
                    if asset_price is None:
                        asset_price = df['price']
                else:
                    print(f'DEBUG: No price in {csv_path}')
            except Exception as e:
                print(f'DEBUG: Error loading {csv_path}: {e}')
                continue

        asset_successful[asset] = successful_indices
        if asset_price is not None and not asset_price.empty:
            bnh = asset_price.pct_change().fillna(0)
            all_bnh[f'bnh_{asset}'] = bnh
            print(f'DEBUG: BNH created for {asset}')
        else:
            print(f'DEBUG: No BNH for {asset} - missing price')
    
    # Add BTC and ETH buy-and-hold as separate "strategies"
    for asset, data in bnh_data.items():
        col = f'strat_{len(all_pnl) + 1}'
        all_pnl[col] = data['pnl']
        all_pos[col] = data['pos']
        all_names.append(f'BuyHold_{asset}')
        loaded_count += 1
        print(f'DEBUG: Added {asset} Buy-and-Hold as strategy {col}')

    if loaded_count == 0:
        print('WARNING: No data loaded - generating synthetic test data')
        index = pd.date_range(start_date, end_date, freq='D')
        synthetic_pnl1 = pd.Series(np.cumsum(np.random.normal(0, 0.01, len(index))), index=index)
        all_pnl['strat_1'] = synthetic_pnl1
        all_pos['pos_1'] = pd.Series(1, index=index)
        all_names.append('Test_Strat_BTC')
        synthetic_pnl2 = pd.Series(np.cumsum(np.random.normal(0, 0.015, len(index))), index=index)
        all_pnl['strat_2'] = synthetic_pnl2
        all_pos['pos_2'] = pd.Series(0.5, index=index)
        all_names.append('Test_Strat_ETH')
        all_bnh['bnh_test'] = (synthetic_pnl1 + synthetic_pnl2) / 2  # Synthetic BNH

    index = pd.date_range(start_date, end_date, freq='D')
    all_df = pd.DataFrame(index=index)
    for col, series in all_pnl.items():
        all_df[col] = series.reindex(index).fillna(0)
    for col, series in all_pos.items():
        all_df[col.replace('strat', 'pos')] = series.reindex(index).fillna(0)  # Fix col naming
    for col, series in all_bnh.items():
        all_df[col] = series.reindex(index).fillna(0)

    return all_df, all_names, asset_successful

def calculate_metrics_and_weights(all_df, all_names, timeframe_days):
    metrics_results = []
    pnl_cols = [c for c in all_df.columns if c.startswith('strat_')]
    for col, name in zip(pnl_cols, all_names):
        m = calculate_metrics(all_df[col], timeframe_days)
        metrics_results.append({'Strategy': name, **m})

    # Separate strategies by asset (exclude buy-and-hold from weighting)
    assets = {}
    buyhold_indices = []
    for i, name in enumerate(all_names):
        if name.startswith('BuyHold_'):
            buyhold_indices.append(i)  # Track buy-and-hold separately
        else:
            parts = name.split('_')
            if len(parts) >= 2:
                asset = parts[-1]  # Last part is the asset
                if asset not in assets:
                    assets[asset] = []
                assets[asset].append(i)
    
    # Calculate weights based on different metrics
    sr_scores = [m['sharpe_ratio'] for m in metrics_results]
    sr_cr_scores = [m['sr_cr'] for m in metrics_results]
    sr_sqrt_cr_scores = [m['sr_sqrt_cr'] for m in metrics_results]
    sr_mdd_scores = [m['sr_mdd'] for m in metrics_results]
    sr_sqrt_mdd_scores = [m['sr_sqrt_mdd'] for m in metrics_results]
    
    # Extract config weights from ASSETS configuration
    config_weights = [0] * len(pnl_cols)
    for asset, indices in assets.items():
        if asset in ASSETS and 'weights' in ASSETS[asset]:
            asset_config_weights = ASSETS[asset]['weights']
            # Map config weights to corresponding strategy indices
            for i, strategy_idx in enumerate(indices):
                if i < len(asset_config_weights):
                    config_weights[strategy_idx] = asset_config_weights[i]
                else:
                    print(f"⚠️  Warning: No config weight found for strategy {i} in asset {asset}")
        else:
            print(f"⚠️  Warning: No config weights found for asset {asset}")
    
    # Normalize scores separately for each asset (handle NaN values)
    def normalize_scores_by_asset(scores, asset_indices):
        # Extract scores for this asset
        asset_scores = [scores[i] for i in asset_indices]
        valid_scores = [s for s in asset_scores if not np.isnan(s)]
        
        if not valid_scores:
            # Equal weights if all NaN
            return [1.0/len(asset_indices)] * len(asset_indices)
        
        total = sum(valid_scores)
        if total == 0:
            # Equal weights if total is 0
            return [1.0/len(asset_indices)] * len(asset_indices)
        
        # Normalize only within this asset
        normalized_asset_scores = [s/total if not np.isnan(s) else 0 for s in asset_scores]
        
        # Create full list with zeros for other assets
        full_scores = [0] * len(scores)
        for i, score in zip(asset_indices, normalized_asset_scores):
            full_scores[i] = score
        
        return full_scores
    
    # Calculate weights for each asset separately
    suggested_weights_sr = [0] * len(pnl_cols)
    suggested_weights_sr_cr = [0] * len(pnl_cols)
    suggested_weights_sr_sqrt_cr = [0] * len(pnl_cols)
    suggested_weights_sr_mdd = [0] * len(pnl_cols)
    suggested_weights_sr_sqrt_mdd = [0] * len(pnl_cols)
    normalized_config_weights = [0] * len(pnl_cols)
    
    for asset, indices in assets.items():
        asset_sr = normalize_scores_by_asset(sr_scores, indices)
        asset_sr_cr = normalize_scores_by_asset(sr_cr_scores, indices)
        asset_sr_sqrt_cr = normalize_scores_by_asset(sr_sqrt_cr_scores, indices)
        asset_sr_mdd = normalize_scores_by_asset(sr_mdd_scores, indices)
        asset_sr_sqrt_mdd = normalize_scores_by_asset(sr_sqrt_mdd_scores, indices)
        
        # IMPORTANT: Normalize config weights per asset (same as other schemes)
        asset_config_weights = normalize_scores_by_asset(config_weights, indices)
        
        # Add to the full weight lists
        for i, idx in enumerate(indices):
            suggested_weights_sr[idx] = asset_sr[idx]
            suggested_weights_sr_cr[idx] = asset_sr_cr[idx]
            suggested_weights_sr_sqrt_cr[idx] = asset_sr_sqrt_cr[idx]
            suggested_weights_sr_mdd[idx] = asset_sr_mdd[idx]
            suggested_weights_sr_sqrt_mdd[idx] = asset_sr_sqrt_mdd[idx]
            normalized_config_weights[idx] = asset_config_weights[idx]
    
    # Update metrics_results with calculated weights
    for i, m in enumerate(metrics_results):
        if i in buyhold_indices:
            # Buy-and-hold strategies get zero weights (they're benchmarks)
            m['suggested_weight_sr'] = 0.0
            m['suggested_weight_sr_cr'] = 0.0
            m['suggested_weight_sr_sqrt_cr'] = 0.0
            m['suggested_weight_sr_mdd'] = 0.0
            m['suggested_weight_sr_sqrt_mdd'] = 0.0
            m['config_weight'] = 0.0
        else:
            m['suggested_weight_sr'] = suggested_weights_sr[i]
            m['suggested_weight_sr_cr'] = suggested_weights_sr_cr[i]
            m['suggested_weight_sr_sqrt_cr'] = suggested_weights_sr_sqrt_cr[i]
            m['suggested_weight_sr_mdd'] = suggested_weights_sr_mdd[i]
            m['suggested_weight_sr_sqrt_mdd'] = suggested_weights_sr_sqrt_mdd[i]
            m['config_weight'] = normalized_config_weights[i]  # Use normalized weights

    print('\n=== WEIGHTING SCHEMES (Normalized per Asset) ===')
    # Calculate equal weights per asset (excluding buy-and-hold)
    equal_weights = [0] * len(pnl_cols)
    for asset, indices in assets.items():
        weight_per_strategy = 1.0 / len(indices)
        for idx in indices:
            equal_weights[idx] = weight_per_strategy
    
    # Buy-and-hold strategies get zero weights (they're benchmarks)
    for idx in buyhold_indices:
        if idx < len(equal_weights):
            equal_weights[idx] = 0.0
    
    print(f"Equal Weights: {[round(w, 3) for w in equal_weights]}")
    print(f"Config Weights (Raw): {[round(float(w), 3) for w in config_weights]}")
    print(f"Config Weights (Normalized): {[round(float(w), 3) for w in normalized_config_weights]}")
    print(f"SR Weights: {[round(float(w), 3) for w in suggested_weights_sr]}")
    print(f"SR*CR Weights: {[round(float(w), 3) for w in suggested_weights_sr_cr]}")
    print(f"SR*sqrt(CR) Weights: {[round(float(w), 3) for w in suggested_weights_sr_sqrt_cr]}")
    print(f"SR/MDD Weights: {[round(float(w), 3) for w in suggested_weights_sr_mdd]}")
    print(f"SR/sqrt(MDD) Weights: {[round(float(w), 3) for w in suggested_weights_sr_sqrt_mdd]}")
    print('=' * 50)

    return suggested_weights_sr, metrics_results

def get_asset_allocation(all_names):
    """Get asset allocation percentages from user"""
    # Identify available assets (exclude buy-and-hold strategies)
    assets = set()
    for name in all_names:
        if not name.startswith('BuyHold_'):  # Exclude buy-and-hold from asset allocation
            parts = name.split('_')
            if len(parts) >= 2:
                assets.add(parts[-1])
    
    asset_list = sorted(list(assets))
    
    print(f"\nAvailable assets: {', '.join(asset_list)}")
    print("Enter allocation percentages for each asset (must sum to 1.0)")
    
    allocation = {}
    total_allocation = 0.0
    
    for asset in asset_list:
        while True:
            try:
                percentage = float(input(f"Allocation for {asset} (0.0-1.0): "))
                if 0.0 <= percentage <= 1.0:
                    allocation[asset] = percentage
                    total_allocation += percentage
                    break
                else:
                    print("Please enter a value between 0.0 and 1.0")
            except ValueError:
                print("Please enter a valid number")
    
    # Normalize if total doesn't equal 1.0
    if abs(total_allocation - 1.0) > 0.001:
        print(f"Total allocation is {total_allocation:.3f}, normalizing to 1.0")
        for asset in allocation:
            allocation[asset] /= total_allocation
    
    print("\nFinal Asset Allocation:")
    for asset, pct in allocation.items():
        print(f"{asset}: {pct:.3f} ({pct*100:.1f}%)")
    
    return allocation

def generate_combined_pnl(all_df, weights, metrics_results, short_names, asset_allocation):
    pnl_cols = [c for c in all_df.columns if c.startswith('strat_')]
    
    # Extract different weight schemes from metrics_results (all are normalized per asset)
    sr_weights = [m['suggested_weight_sr'] for m in metrics_results]
    sr_cr_weights = [m['suggested_weight_sr_cr'] for m in metrics_results]
    sr_sqrt_cr_weights = [m['suggested_weight_sr_sqrt_cr'] for m in metrics_results]
    sr_mdd_weights = [m['suggested_weight_sr_mdd'] for m in metrics_results]
    sr_sqrt_mdd_weights = [m['suggested_weight_sr_sqrt_mdd'] for m in metrics_results]
    config_weights = [m['config_weight'] for m in metrics_results]  # Now normalized!
    
    # Dynamically identify assets from strategy names (exclude buy-and-hold)
    assets = {}
    for i, name in enumerate(short_names):
        if not name.startswith('BuyHold_'):  # Exclude buy-and-hold from combined portfolios
            # Extract asset from strategy name (e.g., "strat_1_BTC" -> "BTC")
            parts = name.split('_')
            if len(parts) >= 2:
                asset = parts[-1]  # Last part is the asset
                if asset not in assets:
                    assets[asset] = []
                assets[asset].append(i)
    
    # Generate combined PNL and position curves for each weighting scheme
    def create_combined_curve(weight_scheme, suffix):
        combined_pnl = pd.Series(0, index=all_df.index)
        asset_positions = {asset: pd.Series(0, index=all_df.index) for asset in assets}
        
        for i, (col, w) in enumerate(zip(pnl_cols, weight_scheme)):
            combined_pnl += all_df[col] * w
            pos_col = col.replace('strat', 'pos')
            if pos_col in all_df:
                # Find which asset this strategy belongs to
                for asset, indices in assets.items():
                    if i in indices:
                        asset_positions[asset] += all_df[pos_col] * w
                        break
        
        # Apply asset allocation to combined PNL
        # Each asset's contribution is weighted by its allocation percentage
        combined_pnl = pd.Series(0, index=all_df.index)
        for asset, indices in assets.items():
            asset_pnl = pd.Series(0, index=all_df.index)
            for i in indices:
                col = pnl_cols[i]
                w = weight_scheme[i]
                asset_pnl += all_df[col] * w
            # Apply asset allocation percentage
            combined_pnl += asset_pnl * asset_allocation.get(asset, 0.0)
        
        all_df[f'combined_pnl_{suffix}'] = combined_pnl
        for asset in assets:
            # Apply asset allocation to positions as well
            all_df[f'combined_pos_{asset.lower()}_{suffix}'] = asset_positions[asset] * asset_allocation.get(asset, 0.0)
    
    # Create equal weights (1/N for each asset)
    equal_weights = [0] * len(pnl_cols)
    for asset, indices in assets.items():
        weight_per_strategy = 1.0 / len(indices)
        for idx in indices:
            equal_weights[idx] = weight_per_strategy
    
    # Create combined curves for each weighting scheme
    # NOTE: Removed redundant 'user' weights (was identical to SR weights)
    create_combined_curve(equal_weights, 'equal')  # Equal weights
    create_combined_curve(config_weights, 'config')  # Config weights
    create_combined_curve(sr_weights, 'sr')
    create_combined_curve(sr_cr_weights, 'sr_cr')
    create_combined_curve(sr_sqrt_cr_weights, 'sr_sqrt_cr')
    create_combined_curve(sr_mdd_weights, 'sr_mdd')
    create_combined_curve(sr_sqrt_mdd_weights, 'sr_sqrt_mdd')
    
    print(f"\nGenerated combined curves: {[col for col in all_df.columns if col.startswith('combined_pnl_')]}")
    for asset in assets:
        print(f"Generated {asset} position curves: {[col for col in all_df.columns if col.startswith(f'combined_pos_{asset.lower()}_')]}")
    
    return all_df

def plot_pnl(combined_pnl, start_date, end_date, metrics_results, short_names):
    """Generate an interactive Plotly chart with PNL curves and total position curves"""
    output_path = Path('date_range_performance')
    output_path.mkdir(exist_ok=True)
    date_str = f"{start_date.strftime('%Y%m%d')}_to_{end_date.strftime('%Y%m%d')}"

    # Add combined portfolio metrics to metrics_results
    timeframe_days = (end_date - start_date).days + 1
    combined_portfolios = [
        ('combined_pnl_equal', 'Combined (Equal Weights)'),
        ('combined_pnl_config', 'Combined (Config Weights)'),
        ('combined_pnl_sr', 'Combined (SR Weights)'),
        ('combined_pnl_sr_cr', 'Combined (SR*CR Weights)'),
        ('combined_pnl_sr_sqrt_cr', 'Combined (SR*sqrt(CR) Weights)'),
        ('combined_pnl_sr_mdd', 'Combined (SR/MDD Weights)'),
        ('combined_pnl_sr_sqrt_mdd', 'Combined (SR/sqrt(MDD) Weights)'),
    ]
    for col, name in combined_portfolios:
        if col in combined_pnl.columns:
            # Set timestamp as index for proper date calculations
            temp_df = combined_pnl.set_index('timestamp')
            m = calculate_metrics(temp_df[col], timeframe_days)
            m['Strategy'] = name
            # No suggested weights for combined portfolios
            m['suggested_weight_sr'] = np.nan
            m['suggested_weight_sr_cr'] = np.nan
            m['suggested_weight_sr_sqrt_cr'] = np.nan
            m['suggested_weight_sr_mdd'] = np.nan
            m['suggested_weight_sr_sqrt_mdd'] = np.nan
            metrics_results.append(m)

    # Dynamically identify assets from strategy names
    assets = set()
    for name in short_names:
        parts = name.split('_')
        if len(parts) >= 2:
            assets.add(parts[-1])  # Last part is the asset
    
    asset_list = sorted(list(assets))
    asset_label = "/".join(asset_list) if asset_list else "Assets"

    # Create subplots: 3 rows (PNL, Positions, Metrics Table)
    fig = make_subplots(
        rows=3, cols=1,
        row_heights=[0.5, 0.3, 0.2],
        specs=[[{"type": "xy"}], [{"type": "xy"}], [{"type": "table"}]],
        vertical_spacing=0.05,
        subplot_titles=("Cumulative PNL", f"Asset Positions ({asset_label})")
    )

    # Infer pnl_cols for combined plot
    pnl_cols = [col for col in combined_pnl.columns if col.startswith('strat_')]

    # Plot individual strategy PNL curves
    for col, short_name in zip(pnl_cols, short_names):
        if col in combined_pnl.columns:
            # Style buy-and-hold differently
            if short_name.startswith('BuyHold_'):
                line_style = dict(width=4, dash='solid', color='black' if 'BTC' in short_name else 'gray')
                name_display = f"📈 {short_name}"
            else:
                line_style = dict(width=1)
                name_display = short_name
                
            fig.add_trace(
                go.Scatter(
                    x=combined_pnl['timestamp'], y=combined_pnl[col].cumsum(), name=name_display,
                    mode='lines', line=line_style
                ),
                row=1, col=1
            )

    # Plot combined PNL curves for different weighting schemes
    if 'combined_pnl_equal' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_equal'].cumsum(), name='Combined (Equal Weights)',
                mode='lines', line=dict(width=3, dash='dot')
            ),
            row=1, col=1
        )
    if 'combined_pnl_config' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_config'].cumsum(), name='Combined (Config Weights)',
                mode='lines', line=dict(width=4, dash='solid', color='darkblue')
            ),
            row=1, col=1
        )
    if 'combined_pnl_sr' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_sr'].cumsum(), name='Combined (SR Weights)',
                mode='lines', line=dict(width=3, dash='solid', color='orange')
            ),
            row=1, col=1
        )
    if 'combined_pnl_sr_cr' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_sr_cr'].cumsum(),
                name='Combined (SR*CR Weights)',
                mode='lines', line=dict(width=3, dash='solid', color='purple')
            ),
            row=1, col=1
        )
    if 'combined_pnl_sr_sqrt_cr' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_sr_sqrt_cr'].cumsum(),
                name='Combined (SR*sqrt(CR) Weights)',
                mode='lines', line=dict(width=3, dash='solid', color='green')
            ),
            row=1, col=1
        )
    if 'combined_pnl_sr_mdd' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_sr_mdd'].cumsum(),
                name='Combined (SR/MDD Weights)',
                mode='lines', line=dict(width=3, dash='solid', color='blue')
            ),
            row=1, col=1
        )
    if 'combined_pnl_sr_sqrt_mdd' in combined_pnl.columns:
        fig.add_trace(
            go.Scatter(
                x=combined_pnl['timestamp'], y=combined_pnl['combined_pnl_sr_sqrt_mdd'].cumsum(),
                name='Combined (SR/sqrt(MDD) Weights)',
                mode='lines', line=dict(width=3, dash='solid', color='red')
            ),
            row=1, col=1
        )

    # Plot buy-and-hold position curves (always 1)
    for col, short_name in zip(pnl_cols, short_names):
        if short_name.startswith('BuyHold_'):
            asset = short_name.replace('BuyHold_', '')
            pos_col = col.replace('strat', 'pos')
            if pos_col in combined_pnl.columns:
                fig.add_trace(
                    go.Scatter(
                        x=combined_pnl['timestamp'], 
                        y=combined_pnl[pos_col], 
                        name=f'📈 {asset} Buy&Hold Position',
                        mode='lines', 
                        line=dict(width=3, dash='dot', color='black' if asset == 'BTC' else 'gray')
                    ),
                    row=2, col=1
                )

    # Plot position curves for each asset and weighting scheme
    weighting_schemes = ['equal', 'config', 'sr', 'sr_cr', 'sr_sqrt_cr', 'sr_mdd', 'sr_sqrt_mdd']
    colors = ['green', 'darkblue', 'orange', 'purple', 'red', 'brown', 'pink']
    
    for asset in asset_list:
        asset_lower = asset.lower()
        for i, scheme in enumerate(weighting_schemes):
            col_name = f'combined_pos_{asset_lower}_{scheme}'
            if col_name in combined_pnl.columns:
                # Create a color variation for each asset
                base_color = colors[i % len(colors)]
                if asset == 'ETH':
                    color = 'darkorange'
                elif asset == 'BTC':
                    color = base_color
                else:
                    color = base_color
                
                fig.add_trace(
                    go.Scatter(
                        x=combined_pnl['timestamp'], 
                        y=combined_pnl[col_name], 
                        name=f'{asset} Pos ({scheme.upper()} Weights)',
                        mode='lines', 
                        line=dict(width=2, dash='solid', color=color)
                    ),
                    row=2, col=1
                )

    # Create table with metrics
    metrics_df = pd.DataFrame(metrics_results)
    table_data = []
    for _, row in metrics_df.iterrows():
        table_data.append([
            row['Strategy'],
            f"{row['sharpe_ratio']:.2f}",
            f"{row['calmar_ratio']:.2f}" if not np.isnan(row['calmar_ratio']) else 'NaN',
            f"{row['annualized_return']:.2%}",
            f"{row['max_drawdown']:.4f}" if not np.isnan(row['max_drawdown']) else 'NaN',
            f"{row['current_drawdown']:.4f}" if not np.isnan(row['current_drawdown']) else 'NaN',
            f"{int(row['current_drawdown_period'])}" if not np.isnan(row['current_drawdown_period']) else 'NaN',
            f"{row['average_dd']:.4f}" if not np.isnan(row['average_dd']) else 'NaN',
            f"{row['average_drawdown_period']:.1f}" if not np.isnan(row['average_drawdown_period']) else 'NaN',
            f"{row['sr_cr']:.2f}" if not np.isnan(row['sr_cr']) else 'NaN',
            f"{row['sr_sqrt_cr']:.2f}" if not np.isnan(row['sr_sqrt_cr']) else 'NaN',
            f"{row['sr_mdd']:.2f}" if not np.isnan(row['sr_mdd']) else 'NaN',
            f"{row['sr_sqrt_mdd']:.2f}" if not np.isnan(row['sr_sqrt_mdd']) else 'NaN',
            f"{row['config_weight']:.3f}" if not np.isnan(row['config_weight']) else 'NaN',
            f"{row['suggested_weight_sr']:.3f}" if not np.isnan(row['suggested_weight_sr']) else 'NaN',
            f"{row['suggested_weight_sr_cr']:.3f}" if not np.isnan(row['suggested_weight_sr_cr']) else 'NaN',
            f"{row['suggested_weight_sr_sqrt_cr']:.3f}" if not np.isnan(row['suggested_weight_sr_sqrt_cr']) else 'NaN',
            f"{row['suggested_weight_sr_mdd']:.3f}" if not np.isnan(row['suggested_weight_sr_mdd']) else 'NaN',
            f"{row['suggested_weight_sr_sqrt_mdd']:.3f}" if not np.isnan(row['suggested_weight_sr_sqrt_mdd']) else 'NaN'
        ])

    # Create table with horizontal scrolling (separate file)
    table_fig = go.Figure(data=[go.Table(
            header=dict(
                values=['Strategy', 'Sharpe', 'Calmar', 'AR', 'MDD', 'DD', 'DD Period', 'Avg DD', 'Avg DD Period',
                        'SR*CR', 'SR*sqrt(CR)', 'SR/MDD', 'SR/sqrt(MDD)', 'Config Wt', 'Sug. Wt (SR)', 'Sug. Wt (SR*CR)',
                        'Sug. Wt (SR*sqrt(CR))', 'Sug. Wt (SR/MDD)', 'Sug. Wt (SR/sqrt(MDD))'],
                align='center',
                fill_color='lightgrey',
                font=dict(size=10),
                line_color='darkslategray',
                height=30
            ),
            cells=dict(
                values=[list(col) for col in zip(*table_data)],
                align='center',
                fill_color='white',
                font=dict(size=9),
                line_color='darkslategray',
                height=25
            ),
            columnwidth=[150, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80]
    )])
    
    # Add table to main figure
    fig.add_trace(table_fig.data[0], row=3, col=1)

    fig.update_layout(
        title=f'PNL and Position Performance ({start_date.strftime("%Y-%m-%d")} to {end_date.strftime("%Y-%m-%d")})',
        height=1200,  # Back to original height for table
        margin=dict(l=50, r=50, t=100, b=50),
        showlegend=True,
        legend=dict(x=1.05, y=1, xanchor='left', yanchor='top')
    )

    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    fig.update_yaxes(title_text="Cumulative PNL", row=1, col=1)
    fig.update_yaxes(title_text="Total Position", row=2, col=1)

    fig.write_html(output_path / f'pnl_{date_str}.html')
    fig.show()
    print(f"Interactive chart saved to {output_path / f'pnl_{date_str}.html'}")
    print("Chart opened in browser. Use Plotly's save button to export as PNG or HTML.")

    # Create separate table with horizontal scrolling
    table_fig.update_layout(
        title=f'Strategy Performance Table ({start_date.strftime("%Y-%m-%d")} to {end_date.strftime("%Y-%m-%d")})',
        height=400,
        width=1200,
        margin=dict(l=20, r=20, t=50, b=20)
    )
    
    table_fig.write_html(output_path / f'table_{date_str}.html')
    print(f"Scrollable table saved to {output_path / f'table_{date_str}.html'}")
    print("Table opened in browser with horizontal scrolling.")

def main():
    print("=== PNL ANALYSIS ===")
    print("Sharpe ratios calculated only on non-null data (matches backtest approach)")
    
    # Date mode selection
    print("\n=== DATE MODE SELECTION ===")
    print("1. Fixed end date (yesterday)")
    print("2. Custom end date")
    
    while True:
        mode = input("Select mode (1 or 2): ").strip()
        if mode == "1":
            # Fixed end date as yesterday
            start_date = pd.to_datetime(input("Start date (YYYY-MM-DD): "))
            end_date = pd.to_datetime(datetime.datetime.now() - datetime.timedelta(days=1))  # Yesterday
            print(f"End date: {end_date.strftime('%Y-%m-%d')} (yesterday)")
            break
        elif mode == "2":
            # Custom end date
            start_date = pd.to_datetime(input("Start date (YYYY-MM-DD): "))
            end_date = pd.to_datetime(input("End date (YYYY-MM-DD): "))
            break
        else:
            print("Please enter 1 or 2")
    
    if start_date > end_date:
        print("Invalid dates")
        return

    # Get delay configuration first
    enable_delay, delay_time = get_delay_configuration()
    
    # Load data with delay configuration
    all_df, all_names, asset_successful = load_all_data(start_date, end_date, enable_delay, delay_time)
    
    # Get asset allocation from user
    asset_allocation = get_asset_allocation(all_names)

    timeframe_days = (end_date - start_date).days + 1
    weights, metrics_results = calculate_metrics_and_weights(all_df, all_names, timeframe_days)
    all_df = generate_combined_pnl(all_df, weights, metrics_results, all_names, asset_allocation)
    plot_pnl(all_df.reset_index(names='timestamp'), start_date, end_date, metrics_results, all_names)  # Adjust metrics for table

if __name__ == "__main__":
    main()