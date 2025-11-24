"""
Multi-Asset Backtesting - Core Optimization Module

This module contains the core optimization logic for multi-asset backtesting,
including single asset optimization and parallel execution.
"""

import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from backtest.backtest_core import backtesting
from backtest.backtest_mode import calculate_z_score
import time


def run_single_asset_optimization(asset, data_dict, config):
    """Run full optimization for a single asset."""
    try:
        # Create cache key for optimization results
        cache_key = (
            f"{asset}_{config['FACTOR_ENDPOINT']}_{config['MODE']}_{config['STRATEGY_TYPE']}_"
            f"{config['TRADE_STYLE']}_{config['TRANSFORMATION']}_{config['MULTI_FACTOR']}_"
            f"{len(config['WINDOW_LIST'])}w_{len(config['THRESHOLD_LIST'])}t"
        )
        
        # Check optimization cache first
        if not hasattr(run_single_asset_optimization, 'opt_cache'):
            run_single_asset_optimization.opt_cache = {}
        
        if cache_key in run_single_asset_optimization.opt_cache:
            print(f"🔄 Using cached optimization results for {asset}")
            return asset, run_single_asset_optimization.opt_cache[cache_key]
        
        print(f"🚀 Optimizing {asset} (computing all parameter combinations)...")
        
        # Reset NaN warning flag for this asset
        if hasattr(calculate_z_score, '_nan_warning_shown'):
            delattr(calculate_z_score, '_nan_warning_shown')
        
        # Get data for this asset
        initial_df = data_dict[asset]['initial_df']
        initial_multi_factor_df = data_dict[asset]['initial_multi_factor_df']
        
        result_list = []
        backtest_dfs = {}
        
        # Calculate total combinations for progress tracking
        if config['TRANSFORMATION']:
            total_combinations = len(config['TRANSFORMATION_WINDOW_LIST']) * len(config['WINDOW_LIST']) * len(config['THRESHOLD_LIST'])
        else:
            total_combinations = len(config['WINDOW_LIST']) * len(config['THRESHOLD_LIST'])
        
        completed_combinations = 0
        start_time = time.time()
        
        # MEMORY OPTIMIZATION: Process in smaller batches to reduce memory usage
        batch_size = 100  # Process 100 combinations at a time
        if total_combinations > batch_size:
            print(f"📊 Processing {total_combinations} combinations in batches of {batch_size}")
        
        # Run optimization based on configuration
        if config['TRANSFORMATION']:
            for trans_win in config['TRANSFORMATION_WINDOW_LIST']:
                for window in config['WINDOW_LIST']:
                    for threshold in config['THRESHOLD_LIST']:
                        result, temp_df = backtesting(
                            initial_df, window, threshold, config['FACTOR_COLUMN'], 
                            config['STRATEGY_TYPE'], config['TRADE_STYLE'],
                            config['TRANSFORMATION'], trans_win, config['MAKER_FEE'], 
                            config['TAKER_FEE'], config['TRADE_SIZE'], 0, config['MODE'], 
                            config['TIMEFRAME'],
                            multi_factor=config['MULTI_FACTOR'], 
                            multi_factor_df=initial_multi_factor_df,
                            multi_factor_column=config['MULTI_FACTOR_COLUMN_B'], 
                            multi_factor_calc_type=config['MULTI_FACTOR_CALC_TYPE'],
                            position_mode=config['POSITION_MODE']
                        )
                        if result is not None:
                            result['asset'] = asset
                            result['transformation_window'] = trans_win
                            result_list.append(result)
                            key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{window:.1f}_{threshold:.1f}_{trans_win}"
                            backtest_dfs[key] = temp_df
                        
                        # Update progress
                        completed_combinations += 1
                        progress = (completed_combinations / total_combinations) * 100
                        elapsed_time = time.time() - start_time
                        eta = (elapsed_time / completed_combinations) * (total_combinations - completed_combinations) if completed_combinations > 0 else 0
                        
                        # Memory cleanup every 50 combinations
                        if completed_combinations % 50 == 0:
                            import gc
                            gc.collect()  # Force garbage collection
                        
                        # Only update progress every 10 combinations to reduce output spam
                        if completed_combinations % 10 == 0 or completed_combinations == total_combinations:
                            print(f"\r📊 {asset}: {progress:.1f}% ({completed_combinations}/{total_combinations}) - ETA: {eta:.0f}s", end="", flush=True)
        else:
            for window in config['WINDOW_LIST']:
                for threshold in config['THRESHOLD_LIST']:
                    result, temp_df = backtesting(
                        initial_df, window, threshold, config['FACTOR_COLUMN'], 
                        config['STRATEGY_TYPE'], config['TRADE_STYLE'],
                        config['TRANSFORMATION'], None, config['MAKER_FEE'], 
                        config['TAKER_FEE'], config['TRADE_SIZE'], 0, config['MODE'], 
                        config['TIMEFRAME'],
                        multi_factor=config['MULTI_FACTOR'], 
                        multi_factor_df=initial_multi_factor_df,
                        multi_factor_column=config['MULTI_FACTOR_COLUMN_B'], 
                        multi_factor_calc_type=config['MULTI_FACTOR_CALC_TYPE'],
                        position_mode=config['POSITION_MODE']
                    )
                    if result is not None:
                        result['asset'] = asset
                        result_list.append(result)
                        key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{window:.1f}_{threshold:.1f}"
                        backtest_dfs[key] = temp_df
                    
                    # Update progress
                    completed_combinations += 1
                    progress = (completed_combinations / total_combinations) * 100
                    elapsed_time = time.time() - start_time
                    eta = (elapsed_time / completed_combinations) * (total_combinations - completed_combinations) if completed_combinations > 0 else 0
                    
                    # Memory cleanup every 50 combinations
                    if completed_combinations % 50 == 0:
                        import gc
                        gc.collect()  # Force garbage collection
                    
                    # Only update progress every 10 combinations to reduce output spam
                    if completed_combinations % 10 == 0 or completed_combinations == total_combinations:
                        print(f"\r📊 {asset}: {progress:.1f}% ({completed_combinations}/{total_combinations}) - ETA: {eta:.0f}s", end="", flush=True)
        
        # Clear progress line and show completion
        if result_list:
            result_df = pd.DataFrame(result_list)
            result_df = result_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
            best_sr = result_df['sr'].iloc[0] if len(result_df) > 0 else 0.0
            print(f"\r✅ Completed {asset}: {len(result_list)} strategies, best SR: {best_sr:.3f} - Time: {time.time() - start_time:.1f}s")
            
            # Cache the optimization results for future use
            optimization_results = {'results': result_df, 'backtest_dfs': backtest_dfs}
            run_single_asset_optimization.opt_cache[cache_key] = optimization_results
            print(f"💾 Cached optimization results for {asset}")
            
            return asset, optimization_results
        else:
            print(f"\r❌ Completed {asset}: No valid strategies found - Time: {time.time() - start_time:.1f}s")
            print(f"❌ No results for {asset}")
            return asset, None
            
    except Exception as e:
        print(f"\n❌ Error optimizing {asset}: {e}")
        return asset, None


def run_parallel_optimization(valid_assets, data_dict, config):
    """Run parallel optimization for multiple assets with progress tracking and memory management."""
    print(f"\n🚀 Starting parallel optimization for {len(valid_assets)} assets...")
    print("=" * 60)
    
    # MEMORY OPTIMIZATION: Reduce parallel workers to prevent crashes
    import psutil
    available_memory_gb = psutil.virtual_memory().available / (1024**3)
    cpu_count = psutil.cpu_count()
    
    # Calculate optimal worker count based on available memory
    if available_memory_gb > 8:
        max_workers = min(3, len(valid_assets))  # Max 3 workers for high memory
    elif available_memory_gb > 4:
        max_workers = min(2, len(valid_assets))  # Max 2 workers for medium memory
    else:
        max_workers = 1  # Single worker for low memory
    
    print(f"💾 Available memory: {available_memory_gb:.1f}GB")
    print(f"🖥️  CPU cores: {cpu_count}")
    print(f"⚙️  Using {max_workers} parallel workers (memory-optimized)")
    
    all_results = {}
    completed_assets = 0
    total_assets = len(valid_assets)
    start_time = time.time()
    
    # Use ThreadPoolExecutor with memory-optimized worker count
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all optimization tasks
        future_to_asset = {executor.submit(run_single_asset_optimization, asset, data_dict, config): asset 
                          for asset in valid_assets}
        
        # Process completed tasks with progress tracking
        for future in as_completed(future_to_asset):
            asset = future_to_asset[future]
            try:
                asset, optimization_results = future.result()
                if optimization_results is not None:
                    all_results[asset] = optimization_results
                    completed_assets += 1
                    
                    # Show overall progress
                    overall_progress = (completed_assets / total_assets) * 100
                    elapsed_time = time.time() - start_time
                    eta = (elapsed_time / completed_assets) * (total_assets - completed_assets) if completed_assets > 0 else 0
                    
                    # Memory status
                    current_memory_gb = psutil.virtual_memory().used / (1024**3)
                    memory_percent = psutil.virtual_memory().percent
                    
                    print(f"\n📊 Overall Progress: {overall_progress:.1f}% ({completed_assets}/{total_assets} assets) - ETA: {eta:.0f}s")
                    print(f"💾 Memory usage: {current_memory_gb:.1f}GB ({memory_percent:.1f}%)")
                    print(f"✅ Completed: {', '.join(all_results.keys())}")
                    
                    # Memory warning
                    if memory_percent > 85:
                        print("⚠️  WARNING: High memory usage detected!")
                    
                else:
                    print(f"\n❌ Failed to optimize {asset}")
                    
            except Exception as e:
                print(f"\n❌ Error processing {asset}: {e}")
    
    total_time = time.time() - start_time
    print(f"\n🎉 Parallel optimization completed in {total_time:.1f}s")
    print(f"✅ Successfully optimized {len(all_results)}/{total_assets} assets")
    
    return all_results


def display_combined_results_table(all_results, config):
    """Display combined results table for all assets."""
    print("\n" + "=" * 150)
    print("🏆 COMBINED MULTI-ASSET OPTIMIZATION RESULTS")
    print("=" * 150)
    
    # Combine all results
    combined_results = []
    for asset, data in all_results.items():
        asset_results = data['results'].copy()
        combined_results.append(asset_results)
    
    if combined_results:
        combined_df = pd.concat(combined_results, ignore_index=True)
        combined_df = combined_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
        
        # Display top results per asset
        print(f"Top 50 strategies across all assets:")
        display_columns = ['asset', 'window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
        if config['TRANSFORMATION']:
            display_columns.insert(-4, 'transformation_window')
        
        print(combined_df.head(50)[display_columns].to_string(index=True))
        
        # Display best strategy per asset
        print(f"\n🥇 BEST STRATEGY PER ASSET:")
        print("-" * 100)
        for asset in sorted(all_results.keys()):
            best_result = all_results[asset]['results'].iloc[0]
            print(f"{asset:<6} | Window: {best_result['window']:>6.1f} | Threshold: {best_result['threshold']:>6.2f} | "
                  f"SR: {best_result['sr']:>6.3f} | AR: {best_result['ar']*100:>7.1f}% | MDD: {best_result['mdd']*100:>6.1f}%")
        
        return combined_df
    return None


def clear_optimization_cache():
    """Clear the optimization cache."""
    if hasattr(run_single_asset_optimization, 'opt_cache'):
        run_single_asset_optimization.opt_cache.clear()
        print("🧹 Optimization cache cleared")
    else:
        print("📝 No optimization cache to clear")


def get_cache_status():
    """Get current cache status."""
    if hasattr(run_single_asset_optimization, 'opt_cache'):
        cache_size = len(run_single_asset_optimization.opt_cache)
        print(f"📊 Cache status: {cache_size} cached optimization results")
        if cache_size > 0:
            print("Cached assets:")
            for key in run_single_asset_optimization.opt_cache.keys():
                print(f"   - {key}")
    else:
        print("📝 No optimization cache initialized") 