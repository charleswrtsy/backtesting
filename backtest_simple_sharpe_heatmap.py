#!/usr/bin/env python3
"""
Simple Sharpe Ratio Heatmap

Creates a clean heatmap showing Sharpe ratios for all timeframe/offset combinations.
Green = positive Sharpe, Blue = negative Sharpe
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import sys
import os
from tqdm import tqdm
from multiprocessing import Pool, cpu_count
from functools import partial

# Import project modules
from .backtest_data_loader import load_and_prepare_data
from .backtest_timeframe_resampler import validate_timeframe, get_possible_offsets
from .backtest_core import backtesting

def process_single_combination(timeframe_offset_config):
    """Worker function to process a single timeframe/offset combination."""
    timeframe, offset, config = timeframe_offset_config
    
    try:
        # Debug: Check config structure
        if not isinstance(config, dict):
            print(f"❌ Config is not a dict: {type(config)}")
            return None
            
        if 'FACTOR_ENDPOINT' not in config:
            print(f"❌ FACTOR_ENDPOINT not in config. Keys: {list(config.keys())}")
            return None
        
        # Load data with this timeframe and offset
        initial_df, walk_forward_df, combined_df_full = load_and_prepare_data(
            config['FACTOR_ENDPOINT'], 
            config['ASSET'], 
            timeframe,
            config['INITIAL_START_DATE'], 
            config['INITIAL_END_DATE'],
            config['WALK_FORWARD_START_DATE'], 
            config['WALK_FORWARD_END_DATE'],
            config['FACTOR_COLUMN'],
            enable_delay=config['ENABLE_DELAY'],
            delay_time=config['DELAY_TIME'],
            timeframe_offset=offset,
            force_resample_24h=config['FORCE_RESAMPLE_24H'],
            trading_asset=config.get('TRADING_ASSET')  # Support cross-asset
        )
        
        # Run parameter optimization
        best_result = optimize_parameters_fast(initial_df, config, timeframe)
        
        if best_result:
            return {
                'timeframe': timeframe,
                'offset': offset,
                'sharpe_ratio': best_result['sr'],
                'annual_return': best_result['ar'],
                'max_drawdown': best_result['mdd'],
                'calmar_ratio': best_result['calmar'],
                'num_trades': best_result['trades'],
                'window': best_result['window'],
                'threshold': best_result['threshold']
            }
    except Exception as e:
        print(f"❌ Error in process_single_combination: {e}")
        import traceback
        traceback.print_exc()
    
    return None

def test_all_combinations(timeframes, config):
    """Test all timeframe/offset combinations with parameter optimization."""
    
    print(f"🔥 SIMPLE SHARPE RATIO HEATMAP ANALYSIS")
    print("=" * 60)
    print(f"⏰ Timeframes: {timeframes}")
    print(f"📊 Factor: {config['FACTOR_ENDPOINT']}")
    print("=" * 60)
    
    all_results = []
    
    # Calculate total combinations for progress bar
    total_combinations = 0
    timeframe_offsets = []
    
    for timeframe in timeframes:
        is_valid, error_msg, hours_interval = validate_timeframe(timeframe)
        if is_valid:
            possible_offsets = get_possible_offsets(hours_interval)
            for offset in possible_offsets:
                timeframe_offsets.append((timeframe, offset))
                total_combinations += 1
    
    print(f"📊 Total combinations to test: {total_combinations}")
    print(f"🔧 Parameters per combination: {len(config['WINDOW_LIST'])} windows × {len(config['THRESHOLD_LIST'])} thresholds = {len(config['WINDOW_LIST']) * len(config['THRESHOLD_LIST'])}")
    print(f"🚀 Using {cpu_count()} CPU cores for parallel processing")
    print("=" * 60)
    
    # Prepare data for multiprocessing
    work_items = [(timeframe, offset, config) for timeframe, offset in timeframe_offsets]
    
    # Use multiprocessing with progress bar
    with Pool(processes=cpu_count()) as pool:
        with tqdm(total=total_combinations, desc="🚀 Testing combinations", unit="combo") as pbar:
            # Use imap for progress tracking
            for result in pool.imap(process_single_combination, work_items):
                if result is not None:
                    all_results.append(result)
                    pbar.set_postfix({
                        'Current': f"{result['timeframe']} offset {result['offset']}h",
                        'Best SR': f"{result['sharpe_ratio']:.3f}"
                    })
                else:
                    pbar.set_postfix({'Status': "Processing..."})
                
                pbar.update(1)
    
    return pd.DataFrame(all_results)

def optimize_parameters(df, config, timeframe):
    """Run parameter optimization with full parameter space."""
    
    # Use full parameter space - no reduction
    windows = config['WINDOW_LIST']
    thresholds = config['THRESHOLD_LIST']
    total_param_combinations = len(windows) * len(thresholds)
    
    best_sr = -float('inf')
    best_result = None
    
    # Progress bar for parameter optimization (nested, leave=False to not interfere with main progress)
    with tqdm(total=total_param_combinations, desc=f"  ⚙️  {timeframe} params", 
              unit="param", leave=False, disable=True) as param_pbar:
        
        for window in windows:
            for threshold in thresholds:
                try:
                    result, temp_df = backtesting(
                        df, window, threshold, config['FACTOR_COLUMN'], 
                        config['STRATEGY_TYPE'], config['TRADE_STYLE'],
                        config['TRANSFORMATION'], None, 
                        config['MAKER_FEE'], config['TAKER_FEE'], config['TRADE_SIZE'], 
                        0, config['MODE'], timeframe
                    )
                    
                    if result['sr'] > best_sr:
                        best_sr = result['sr']
                        best_result = {
                            'window': window,
                            'threshold': threshold,
                            'sr': result['sr'],
                            'ar': result['ar'],
                            'mdd': result['mdd'],
                            'calmar': result['calmar'],
                            'trades': result['trades']
                        }
                        
                except Exception:
                    pass
                
                param_pbar.update(1)
    
    return best_result

def optimize_parameters_fast(df, config, timeframe):
    """Fast parameter optimization using vectorized operations where possible."""
    
    windows = config['WINDOW_LIST']
    thresholds = config['THRESHOLD_LIST']
    
    best_sr = -float('inf')
    best_result = None
    
    # Skip progress bar for speed - just run the optimization
    for window in windows:
        for threshold in thresholds:
            try:
                result, temp_df = backtesting(
                    df, window, threshold, config['FACTOR_COLUMN'], 
                    config['STRATEGY_TYPE'], config['TRADE_STYLE'],
                    config['TRANSFORMATION'], None, 
                    config['MAKER_FEE'], config['TAKER_FEE'], config['TRADE_SIZE'], 
                    0, config['MODE'], timeframe
                )
                
                if result['sr'] > best_sr:
                    best_sr = result['sr']
                    best_result = {
                        'window': window,
                        'threshold': threshold,
                        'sr': result['sr'],
                        'ar': result['ar'],
                        'mdd': result['mdd'],
                        'calmar': result['calmar'],
                        'trades': result['trades']
                    }
                    
            except Exception:
                pass
    
    return best_result

def create_simple_sharpe_heatmap(results_df, config):
    """Create a simple, clean Sharpe ratio heatmap."""
    
    if len(results_df) == 0:
        print("❌ No results to visualize")
        return None
    
    print(f"\n📊 Creating Sharpe Ratio Heatmap...")
    
    # Get best performer for title
    best_result = results_df.loc[results_df['sharpe_ratio'].idxmax()]
    
    # Create pivot table for heatmap
    pivot_data = results_df.pivot(index='timeframe', columns='offset', values='sharpe_ratio')
    
    # Use same styling as heatmap.py
    plt.figure(figsize=(12, 8))
    
    # Calculate font size and colors like heatmap.py
    num_rows, num_cols = pivot_data.shape
    cell_width = 12 / num_cols
    cell_height = 8 / num_rows
    cell_size = min(cell_width, cell_height)
    max_chars = 5
    font_size = cell_size * 18 / max_chars
    font_size = min(max(font_size, 6), 14)
    
    # Use seaborn heatmap with same settings as heatmap.py
    ax = sns.heatmap(pivot_data, cmap='RdBu', vmin=-2.0, vmax=2.0, center=0, 
                     annot=True, fmt='.3f',
                     annot_kws={'size': font_size, 'family': 'monospace'},
                     cbar_kws={'label': 'Sharpe Ratio'})
    
    # Create comprehensive title like original heatmaps
    title = f"Sharpe Ratio Heatmap - Multi-Timeframe & Offset Analysis\n"
    if config.get('TRADING_ASSET') and config['TRADING_ASSET'] != config['ASSET']:
        title += f"Signal: {config['ASSET']} | Trading: {config['TRADING_ASSET']} | Endpoint: {config['FACTOR_ENDPOINT']} | Mode: {config['MODE']} | Strategy: {config['STRATEGY_TYPE']}\n"
    else:
        title += f"Endpoint: {config['FACTOR_ENDPOINT']} | Asset: {config['ASSET']} | Mode: {config['MODE']} | Strategy: {config['STRATEGY_TYPE']}\n"
    title += f"Best: {best_result['timeframe']} offset {best_result['offset']}h | SR: {best_result['sharpe_ratio']:.3f} | "
    title += f"Window: {best_result['window']} | Threshold: {best_result['threshold']:.1f} | AR: {best_result['annual_return']*100:.1f}%"
    
    plt.title(title, fontsize=12, fontweight='bold', pad=20)
    plt.xlabel('Offset (hours)', fontsize=12, fontweight='bold')
    plt.ylabel('Timeframe', fontsize=12, fontweight='bold')
    
    plt.tight_layout()
    plt.show()
    
    # Show detailed results table like backtest format
    print(f"\n📊 DETAILED RESULTS TABLE (sorted by Sharpe Ratio):")
    print("=" * 120)
    print(f"{'Rank':<4} {'TF':<4} {'Offset':<6} {'Sharpe':<7} {'Annual':<7} {'MDD':<6} {'Calmar':<7} {'Trades':<6} {'Window':<6} {'Threshold':<9}")
    print("=" * 120)
    
    sorted_results = results_df.sort_values('sharpe_ratio', ascending=False)
    for i, (_, row) in enumerate(sorted_results.iterrows(), 1):
        print(f"{i:<4} {row['timeframe']:<4} {row['offset']:<6} {row['sharpe_ratio']:<7.4f} {row['annual_return']*100:<7.1f}% {row['max_drawdown']*100:<6.1f}% {row['calmar_ratio']:<7.3f} {row['num_trades']:<6} {row['window']:<6} {row['threshold']:<9.1f}")
    
    print("=" * 120)
    print(f"Total combinations tested: {len(results_df)}")
    print(f"Best performer: {sorted_results.iloc[0]['timeframe']} offset {sorted_results.iloc[0]['offset']}h with SR={sorted_results.iloc[0]['sharpe_ratio']:.4f}")
    
    return None

def run_specific_combination(config, results_df):
    """Interactive menu to choose and run a specific timeframe/offset combination."""
    
    # Sort by Sharpe ratio and get top results
    top_results = results_df.sort_values('sharpe_ratio', ascending=False)
    num_results = min(50, len(top_results))  # Show up to 50 or all if less
    top_50 = top_results.head(num_results)
    
    print(f"\n🎯 TOP {num_results} COMBINATIONS BY SHARPE RATIO - CHOOSE ONE TO RUN IN DETAIL:")
    print("=" * 120)
    print(f"{'#':<3} {'TF':<4} {'Offset':<6} {'Sharpe':<7} {'Annual':<7} {'MDD':<6} {'Calmar':<7} {'Trades':<6} {'Window':<6} {'Threshold':<9}")
    print("=" * 120)
    
    combinations = {}
    for i, (_, row) in enumerate(top_50.iterrows(), 1):
        print(f"{i:<3} {row['timeframe']:<4} {row['offset']:<6} {row['sharpe_ratio']:<7.3f} {row['annual_return']*100:<7.1f}% {row['max_drawdown']*100:<6.1f}% {row['calmar_ratio']:<7.3f} {row['num_trades']:<6} {row['window']:<6} {row['threshold']:<9.1f}")
        combinations[str(i)] = (row['timeframe'], row['offset'])
    
    print("=" * 120)
    print(f"{num_results+1}. Custom (Enter your own timeframe/offset)")
    print(f"{num_results+2}. Skip - analysis complete")
    print("=" * 120)
    
    choice = input(f"Enter your choice (1-{num_results+2}): ").strip()
    
    if choice in combinations:
        timeframe, offset = combinations[choice]
        print(f"\n🚀 Running detailed backtest for {timeframe} offset {offset}h...")
        run_detailed_backtest(timeframe, offset, config)
    elif choice == str(num_results+1):
        timeframe = input("Enter timeframe (1h, 2h, 3h, 4h, 6h, 8h, 12h, 24h): ").strip()
        try:
            offset = int(input("Enter offset hours: ").strip())
            print(f"\n🚀 Running detailed backtest for {timeframe} offset {offset}h...")
            run_detailed_backtest(timeframe, offset, config)
        except ValueError:
            print("❌ Invalid offset. Skipping detailed run.")
    elif choice == str(num_results+2):
        print("✅ Analysis complete!")
    else:
        print("❌ Invalid choice. Analysis complete.")

def run_detailed_backtest(timeframe, offset, config):
    """Run a detailed backtest for a specific timeframe/offset combination."""
    
    print(f"\n📊 DETAILED BACKTEST: {timeframe.upper()} TIMEFRAME, OFFSET {offset}H")
    print("=" * 80)
    print("⚠️  Detailed backtest feature is not available in multi-timeframe mode.")
    print("   This mode focuses on finding the best timeframe/offset combinations.")
    print("   Use the main backtest mode (Mode 1) for detailed parameter optimization.")
    print("=" * 80)

def main_with_config(fast_mode=False, config=None):
    """Main function to run simple Sharpe ratio heatmap analysis with provided config.
    
    Args:
        fast_mode (bool): If True, use reduced parameter space for faster testing
        config (dict): Configuration dictionary with all required parameters
    """
    
    if config is None:
        print("❌ No configuration provided")
        return None
    
    # Debug: Print config to verify it's correct
    print(f"🔧 Config received successfully:")
    print(f"   WINDOW_LIST type: {type(config['WINDOW_LIST'])}")
    print(f"   THRESHOLD_LIST type: {type(config['THRESHOLD_LIST'])}")
    print(f"   WINDOW_LIST length: {len(config['WINDOW_LIST'])}")
    print(f"   THRESHOLD_LIST length: {len(config['THRESHOLD_LIST'])}")
    
    # Validate config has required keys
    required_keys = ['FACTOR_ENDPOINT', 'ASSET', 'FACTOR_COLUMN', 'WINDOW_LIST', 'THRESHOLD_LIST']
    missing_keys = [key for key in required_keys if key not in config]
    if missing_keys:
        print(f"❌ Missing required config keys: {missing_keys}")
        return None
    
    print(f"🔥 SIMPLE SHARPE RATIO HEATMAP {'(FAST MODE)' if fast_mode else ''}")
    print(f"📊 Factor: {config['FACTOR_ENDPOINT']}")
    print(f"🎯 Signal Asset: {config['ASSET']}")
    if config.get('TRADING_ASSET') and config['TRADING_ASSET'] != config['ASSET']:
        print(f"💰 Trading Asset: {config['TRADING_ASSET']}")
        print(f"🔄 Cross-Asset Strategy: Using {config['ASSET']} signals to trade {config['TRADING_ASSET']}")
    
    if fast_mode:
        print(f"⚡ Fast mode: Using {len(config['WINDOW_LIST'])} windows (every 3rd) and {len(config['THRESHOLD_LIST'])} thresholds (every 2nd)")
    else:
        print(f"🔧 Full mode: Using {len(config['WINDOW_LIST'])} windows and {len(config['THRESHOLD_LIST'])} thresholds")
    
    # Define timeframes to test
    timeframes = ['1h', '2h', '3h', '4h', '6h', '8h', '12h', '24h']
    
    print(f"\n🎯 Testing timeframes: {timeframes}")
    print(f"🔍 This will show you exactly which combinations work best!")
    
    # Run analysis
    results_df = test_all_combinations(timeframes, config)
    
    if len(results_df) > 0:
        # Create simple heatmap and show results FIRST
        create_simple_sharpe_heatmap(results_df, config)
        
        # Then show interactive menu
        run_specific_combination(config, results_df)
        
        return results_df
    else:
        print("❌ No valid results generated")
        return None



if __name__ == "__main__":
    print("🚀 Running Simple Sharpe Heatmap Analysis (Standalone Mode)")
    print("=" * 60)
    print("⚠️  This module is designed to be run from the main backtest system.")
    print("   Please use the main backtest script: python backtest/backtest_main.py")
    print("   Then select Mode 5: Multi-Timeframe Sharpe Heatmap") 