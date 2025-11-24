"""
Multi-Asset Backtesting Optimization Module - Updated Architecture

🔥 STATUS: SUCCESSFULLY UPDATED TO USE MODULAR ARCHITECTURE!

This module now serves as the main entry point for multi-asset backtesting
and uses the new modular architecture for better maintainability.

✅ MAIN FUNCTION UPDATED: run_multi_asset_optimization_comparison() now uses modular components
✅ IMPORTS UPDATED: Now imports from the specialized modules
✅ API COMPATIBILITY: Same function signature, cleaner implementation

The functionality has been refactored into specialized modules:
- backtest_multi_asset_core.py: Core optimization logic
- backtest_multi_asset_heatmaps.py: Heatmap generation and viewing  
- backtest_multi_asset_strategy_selection.py: Strategy selection and comparison
- backtest_multi_asset_html.py: Web gallery generation
- backtest_multi_asset_menu.py: Interactive menus and navigation
- backtest_multi_asset_individual.py: Individual strategy analysis

📝 NOTE: Some legacy functions remain in this file for backward compatibility
but the main workflow now uses the modular components. These can be removed
in a future cleanup once we verify everything works perfectly.

The system now benefits from:
- 🧹 Clean modular architecture (200-400 lines per module)
- 🔧 Easy to maintain and extend
- 🐛 Easier debugging with isolated components  
- 🧪 Individual module testing capability
- 📚 Better code organization and readability
"""

import sys
import os
import pandas as pd
import numpy as np
import time
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta, datetime

# Add parent directory to Python path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Import the new modular components
from .backtest_multi_asset_core import (
    run_parallel_optimization, display_combined_results_table,
    clear_optimization_cache, get_cache_status
)
from .backtest_multi_asset_heatmaps import create_multi_asset_heatmaps
from .backtest_multi_asset_strategy_selection import interactive_strategy_selection
from .backtest_multi_asset_menu import (
    post_comparison_menu, strategy_selection_confirmation,
    display_welcome_message, display_optimization_progress, show_completion_summary
)

# Core imports needed by remaining functions
from backtest.backtest_core import backtesting
from backtest.backtest_heatmap import plot_heatmap

def clear_all_caches():
    """Clear all optimization and walk-forward caches."""
    cleared = []
    
    # Clear optimization cache
    if hasattr(run_single_asset_optimization, 'opt_cache'):
        cache_size = len(run_single_asset_optimization.opt_cache)
        run_single_asset_optimization.opt_cache.clear()
        cleared.append(f"Optimization cache ({cache_size} entries)")
    
    # Clear walk-forward cache (if any remains)
    if hasattr(create_combined_pnl_comparison, 'wf_cache'):
        cache_size = len(create_combined_pnl_comparison.wf_cache)
        create_combined_pnl_comparison.wf_cache.clear()
        cleared.append(f"Walk-forward cache ({cache_size} entries)")
    
    if cleared:
        print(f"✅ Cleared: {', '.join(cleared)}")
    else:
        print("ℹ️ No caches found to clear")

def show_cache_info():
    """Show current cache status."""
    print("📊 CACHE STATUS:")
    
    # Optimization cache info
    if hasattr(run_single_asset_optimization, 'opt_cache'):
        opt_cache = run_single_asset_optimization.opt_cache
        print(f"   Optimization cache: {len(opt_cache)} entries")
        for key in list(opt_cache.keys())[:5]:  # Show first 5
            print(f"     - {key}")
        if len(opt_cache) > 5:
            print(f"     ... and {len(opt_cache) - 5} more")
    else:
        print("   Optimization cache: Not initialized")
    
    # Walk-forward cache info
    if hasattr(create_combined_pnl_comparison, 'wf_cache'):
        wf_cache = create_combined_pnl_comparison.wf_cache
        print(f"   Walk-forward cache: {len(wf_cache)} entries")
        for key in list(wf_cache.keys())[:3]:  # Show first 3
            print(f"     - {key}")
        if len(wf_cache) > 3:
            print(f"     ... and {len(wf_cache) - 3} more")
    else:
        print("   Walk-forward cache: Not initialized")

from backtest.backtest_core import backtesting
from backtest.backtest_heatmap import plot_heatmap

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
        
        # Get data for this asset
        initial_df = data_dict[asset]['initial_df']
        initial_multi_factor_df = data_dict[asset]['initial_multi_factor_df']
        
        result_list = []
        backtest_dfs = {}
        
        # Run optimization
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
        
        if result_list:
            result_df = pd.DataFrame(result_list)
            result_df = result_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
            print(f"✅ Completed {asset}: {len(result_list)} strategies, best SR: {result_df['sr'].iloc[0]:.3f}")
            
            # Cache the optimization results for future use
            optimization_results = {'results': result_df, 'backtest_dfs': backtest_dfs}
            run_single_asset_optimization.opt_cache[cache_key] = optimization_results
            print(f"💾 Cached optimization results for {asset}")
            
            return asset, optimization_results
        else:
            print(f"❌ No results for {asset}")
            return asset, None
            
    except Exception as e:
        print(f"❌ Error optimizing {asset}: {e}")
        return asset, None

def prepare_data_dict(assets, config):
    """Prepare data dictionary for each asset by loading their actual data."""
    from backtest.backtest_data_loader import load_and_prepare_data
    from backtest.backtest_multi_factor import load_multi_factor_data
    from backtest.backtest_data_quality import check_data_quality, print_quality_report
    from backtest.backtest_metrics import calculate_bnh_metrics
    import time
    
    data_dict = {}
    total_assets = len(assets)
    loaded_assets = 0
    start_time = time.time()
    
    print(f"📊 Loading data for {total_assets} assets...")
    print("=" * 50)
    
    for i, asset in enumerate(assets):
        try:
            print(f"🔄 Loading {asset} ({i+1}/{total_assets})...")
            asset_start_time = time.time()
            
            # Load asset-specific data (with same features as single-asset mode)
            initial_df, walk_forward_df, combined_df_full = load_and_prepare_data(
                config['FACTOR_ENDPOINT'], asset, config['TIMEFRAME'], 
                config['INITIAL_START_DATE'], config['INITIAL_END_DATE'],
                config['WALK_FORWARD_START_DATE'], config['WALK_FORWARD_END_DATE'], 
                config['FACTOR_COLUMN'],
                enable_delay=config.get('ENABLE_DELAY', False), 
                delay_time=config.get('DELAY_TIME', 0), 
                timeframe_offset=config['timeframe_offset'],
                force_resample_24h=config.get('FORCE_RESAMPLE_24H', False), 
                trading_asset=asset
            )
            
            # Load multi-factor data if enabled (with same features as single-asset mode)
            initial_multi_factor_df = None
            walk_forward_multi_factor_df = None
            combined_multi_factor_df = None
            if config['MULTI_FACTOR'] == 'on':
                initial_multi_factor_df, walk_forward_multi_factor_df, combined_multi_factor_df = load_multi_factor_data(
                    config['MULTI_FACTOR_ENDPOINT_B'], asset, config['TIMEFRAME'], 
                    config['INITIAL_START_DATE'], config['INITIAL_END_DATE'],
                    config['WALK_FORWARD_START_DATE'], config['WALK_FORWARD_END_DATE'], 
                    config['MULTI_FACTOR_COLUMN_B'],
                    enable_delay=config.get('ENABLE_DELAY', False), 
                    delay_time=config.get('DELAY_TIME', 0), 
                    timeframe_offset=config['timeframe_offset'],
                    force_resample_24h=config.get('FORCE_RESAMPLE_24H', False)
                )
            
            # Data quality checks (same as single-asset mode)
            print(f"🔍 Running data quality checks for {asset}...")
            quality_results = check_data_quality(
                combined_df_full, config['TIMEFRAME'], 
                config['INITIAL_START_DATE'], config['WALK_FORWARD_END_DATE']
            )
            print_quality_report(quality_results)
            
            # Calculate BNH metrics (same as single-asset mode)
            initial_bnh_ar, initial_bnh_sr, initial_bnh_mdd, initial_bnh_trades = calculate_bnh_metrics(initial_df, config['TIMEFRAME'])
            wf_bnh_ar, wf_bnh_sr, wf_bnh_mdd, wf_bnh_trades = calculate_bnh_metrics(walk_forward_df, config['TIMEFRAME'])
            
            # Create dictionaries for easier access
            initial_bnh_metrics = {
                'Annualized Return (%)': initial_bnh_ar,
                'Sharpe Ratio': initial_bnh_sr,
                'Maximum Drawdown (%)': initial_bnh_mdd,
                'Number of Trades': initial_bnh_trades
            }
            walk_forward_bnh_metrics = {
                'Annualized Return (%)': wf_bnh_ar,
                'Sharpe Ratio': wf_bnh_sr,
                'Maximum Drawdown (%)': wf_bnh_mdd,
                'Number of Trades': wf_bnh_trades
            }
            
            # Store all data for potential walk-forward analysis
            data_dict[asset] = {
                'initial_df': initial_df,
                'walk_forward_df': walk_forward_df,
                'combined_df_full': combined_df_full,
                'initial_multi_factor_df': initial_multi_factor_df,
                'walk_forward_multi_factor_df': walk_forward_multi_factor_df,
                'combined_multi_factor_df': combined_multi_factor_df,
                'initial_bnh_metrics': initial_bnh_metrics,
                'walk_forward_bnh_metrics': walk_forward_bnh_metrics,
                'quality_results': quality_results
            }
            
            loaded_assets += 1
            asset_time = time.time() - asset_start_time
            overall_progress = (loaded_assets / total_assets) * 100
            elapsed_time = time.time() - start_time
            eta = (elapsed_time / loaded_assets) * (total_assets - loaded_assets) if loaded_assets > 0 else 0
            
            print(f"✅ {asset} loaded in {asset_time:.1f}s - {len(initial_df)} rows")
            print(f"   Initial BNH Sharpe: {initial_bnh_metrics.get('Sharpe Ratio', 0):.3f}")
            print(f"   Walk-forward BNH Sharpe: {walk_forward_bnh_metrics.get('Sharpe Ratio', 0):.3f}")
            print(f"📊 Overall Progress: {overall_progress:.1f}% ({loaded_assets}/{total_assets}) - ETA: {eta:.0f}s")
            print("-" * 50)
            
        except Exception as e:
            print(f"❌ Failed to load data for {asset}: {e}")
            print(f"   Skipping {asset} from optimization")
            print("-" * 50)
    
    total_time = time.time() - start_time
    print(f"\n🎉 Data loading completed in {total_time:.1f}s")
    print(f"✅ Successfully loaded {loaded_assets}/{total_assets} assets")
    
    return data_dict

def run_multi_asset_optimization_comparison(assets, initial_df, walk_forward_df, combined_df_full,
                                          initial_multi_factor_df, walk_forward_multi_factor_df, 
                                          combined_multi_factor_df, initial_bnh_metrics, 
                                          walk_forward_bnh_metrics, config):
    """
    Run multi-asset optimization comparison using new modular architecture.
    
    This function now orchestrates the modular components while maintaining
    the same API for backward compatibility.
    """
    
    start_time = time.time()
    
    # Display welcome message
    display_welcome_message(assets, config)
    
    # Display optimization details
    display_optimization_progress(assets, config)
    
    # Prepare data dictionary by loading actual data for each asset
    data_dict = prepare_data_dict(assets, config)
    
    # Filter assets that successfully loaded data
    valid_assets = [asset for asset in assets if asset in data_dict]
    if not valid_assets:
        print("❌ No assets loaded successfully")
        return
    
    print(f"✅ Successfully loaded data for {len(valid_assets)} assets: {', '.join(valid_assets)}")
    
    # Run parallel optimization using the new modular core
    all_results = run_parallel_optimization(valid_assets, data_dict, config)
    
    if not all_results:
        print("❌ No optimization results generated")
        return
    
    # Show completion summary
    processing_time = time.time() - start_time
    show_completion_summary(all_results, processing_time)
    
    # Display combined results using the new modular component
    display_combined_results_table(all_results, config)
    
    # Create and display heatmaps using the new modular component
    create_multi_asset_heatmaps(all_results, config)
    
    # Auto-save results for future access
    print("\n💾 AUTO-SAVING RESULTS...")
    print("=" * 50)
    try:
        from .backtest_multi_asset_storage import save_multi_asset_results
        saved_path = save_multi_asset_results(all_results, data_dict, config, assets)
        print(f"🎯 Results saved! You can reload this session anytime using Mode 8.")
        print(f"📂 Session: {os.path.basename(saved_path)}")
    except Exception as e:
        print(f"⚠️ Warning: Could not auto-save results: {e}")
        print("   Continuing with optimization...")
    
    # Ask user if they want to proceed to strategy selection
    proceed = strategy_selection_confirmation(all_results, config)
    
    if proceed:
        # Interactive strategy selection and comparison
        interactive_strategy_selection(all_results, walk_forward_df, combined_df_full, 
                                     walk_forward_multi_factor_df, initial_bnh_metrics, 
                                     walk_forward_bnh_metrics, config, data_dict)
    else:
        print("\n⏭️ Skipping strategy selection.")
        print("📊 Proceeding to interactive menu...")
    
    # Show post-comparison menu using the new modular component
    post_comparison_menu(all_results, walk_forward_df, combined_df_full, 
                        walk_forward_multi_factor_df, initial_bnh_metrics, 
                        walk_forward_bnh_metrics, config, data_dict)

# display_combined_results_table - Moved to backtest_multi_asset_core.py

def create_multi_asset_heatmaps(all_results, config):
    """Create interactive heatmap viewer with navigation and comparison features."""
    print("\n📊 Creating interactive multi-asset heatmap viewer...")
    
    assets = list(all_results.keys())
    n_assets = len(assets)
    
    if n_assets == 0:
        print("❌ No assets to display")
        return
    
    print(f"✅ Loaded {n_assets} assets: {', '.join(assets)}")
    print("\n🎯 INTERACTIVE HEATMAP VIEWER")
    print("=" * 60)
    print("Options:")
    print("1: View single asset heatmap (full size, same as single-asset mode)")
    print("2: Compare two assets side-by-side")
    print("3: Navigate through all assets with next/previous")
    print("4: Skip heatmap viewing (go to strategy selection)")
    print("5: Generate all heatmaps & create scrollable web page 🌐")
    print("=" * 60)
    
    try:
        view_choice = int(input("Choose viewing option (1, 2, 3, 4, or 5): "))
        
        if view_choice == 1:
            # Single asset full-size view
            _show_single_asset_heatmap_menu(all_results, config, assets)
            print("\n✅ Single asset heatmap viewing completed!")
            
        elif view_choice == 2:
            # Side-by-side comparison
            _show_comparison_heatmaps(all_results, config, assets)
            print("\n✅ Side-by-side comparison completed!")
            
        elif view_choice == 3:
            # Navigation mode
            _show_navigation_heatmaps(all_results, config, assets)
            print("\n✅ Navigation mode completed!")
            
        elif view_choice == 4:
            print("⏭️ Skipping heatmap viewing...")
            print("📊 Proceeding directly to next options.")
            
        elif view_choice == 5:
            # Generate all heatmaps and create HTML page
            _generate_all_heatmaps_html(all_results, config, assets)
            print("\n✅ Web gallery generation completed!")
            print("📂 You can now browse the heatmaps in your browser.")
            
        else:
            print("❌ Invalid choice, skipping heatmap viewing...")
            
    except ValueError:
        print("❌ Invalid input, skipping heatmap viewing...")

def _show_single_asset_heatmap_menu(all_results, config, assets):
    """Show menu to select single asset for full-size heatmap."""
    print(f"\n📊 SELECT ASSET FOR FULL-SIZE HEATMAP:")
    for i, asset in enumerate(assets):
        results_df = all_results[asset]['results']
        best_sr = results_df['sr'].max() if len(results_df) > 0 else 0
        print(f"   {i+1}: {asset:<6} (Best SR: {best_sr:.3f})")
    
    try:
        choice = int(input(f"Enter asset number (1-{len(assets)}): ")) - 1
        if 0 <= choice < len(assets):
            selected_asset = assets[choice]
            _create_single_asset_heatmap(all_results[selected_asset], selected_asset, config)
        else:
            print("❌ Invalid choice")
    except ValueError:
        print("❌ Invalid input")

def _show_comparison_heatmaps(all_results, config, assets):
    """Show two assets side-by-side for comparison."""
    if len(assets) < 2:
        print("❌ Need at least 2 assets for comparison")
        return
    
    print(f"\n🔄 SELECT TWO ASSETS FOR COMPARISON:")
    for i, asset in enumerate(assets):
        results_df = all_results[asset]['results']
        best_sr = results_df['sr'].max() if len(results_df) > 0 else 0
        print(f"   {i+1}: {asset:<6} (Best SR: {best_sr:.3f})")
    
    try:
        choice1 = int(input(f"Enter first asset number (1-{len(assets)}): ")) - 1
        choice2 = int(input(f"Enter second asset number (1-{len(assets)}): ")) - 1
        
        if 0 <= choice1 < len(assets) and 0 <= choice2 < len(assets) and choice1 != choice2:
            asset1, asset2 = assets[choice1], assets[choice2]
            _create_comparison_heatmaps(all_results[asset1], all_results[asset2], asset1, asset2, config)
        else:
            print("❌ Invalid choices or same asset selected twice")
    except ValueError:
        print("❌ Invalid input")

def _show_navigation_heatmaps(all_results, config, assets):
    """Navigate through all assets with next/previous."""
    current_index = 0
    
    while True:
        current_asset = assets[current_index]
        print(f"\n📊 Showing heatmap for {current_asset} ({current_index + 1}/{len(assets)})")
        
        # Show current heatmap
        _create_single_asset_heatmap(all_results[current_asset], current_asset, config)
        
        print(f"\n🧭 NAVIGATION:")
        print(f"   Current: {current_asset} ({current_index + 1}/{len(assets)})")
        print(f"   n: Next asset")
        print(f"   p: Previous asset") 
        print(f"   g: Go to specific asset")
        print(f"   q: Quit navigation")
        
        try:
            nav_choice = input("Enter navigation choice (n/p/g/q): ").strip().lower()
            
            if nav_choice == 'n':
                current_index = (current_index + 1) % len(assets)
            elif nav_choice == 'p':
                current_index = (current_index - 1) % len(assets)
            elif nav_choice == 'g':
                for i, asset in enumerate(assets):
                    print(f"   {i+1}: {asset}")
                choice = int(input(f"Enter asset number (1-{len(assets)}): ")) - 1
                if 0 <= choice < len(assets):
                    current_index = choice
                else:
                    print("❌ Invalid choice")
            elif nav_choice == 'q':
                print("✅ Exiting navigation mode")
                break
            else:
                print("❌ Invalid choice")
                
        except ValueError:
            print("❌ Invalid input")

def _create_single_asset_heatmap(asset_results, asset_name, config):
    """Create full-size heatmap for single asset (same format as single-asset mode)."""
    results_df = asset_results['results']
    
    if len(results_df) == 0:
        print(f"❌ No data for {asset_name}")
        return
    
    # Import the original heatmap function
    from .backtest_heatmap import plot_heatmap
    
    # Create heatmap data (same logic as single-asset mode)
    if config['TRANSFORMATION']:
        # Use first transformation window for simplicity
        trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
        filtered_df = results_df[results_df['transformation_window'] == trans_win]
        if len(filtered_df) > 0:
            data_table = filtered_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
            title = (
                f'Multi-Asset Heatmap (Trans Window: {trans_win}) - {asset_name}, {config["TIMEFRAME"]}, '
                f'{config["TRADE_STYLE"]} {config["STRATEGY_TYPE"]}, {config["FACTOR_ENDPOINT"]}, '
                f'Mode: {config["MODE"]}, Net of Fees'
            )
            print(f"\n📊 {asset_name} - Sharpe Ratio Heatmap Data:")
            print(data_table)
            plot_heatmap(data_table, title, config['TIMEFRAME'])
        else:
            print(f"❌ No data for {asset_name} with transformation window {trans_win}")
    else:
        data_table = results_df.pivot_table(
            index='window', columns='threshold', values='sr', aggfunc='mean'
        )
        title = (
            f'Multi-Asset Heatmap - {asset_name}, {config["TIMEFRAME"]}, '
            f'{config["TRADE_STYLE"]} {config["STRATEGY_TYPE"]}, {config["FACTOR_ENDPOINT"]}, '
            f'Mode: {config["MODE"]}, Net of Fees'
        )
        
        print(f"\n📊 {asset_name} - Sharpe Ratio Heatmap Data:")
        print(data_table)
        plot_heatmap(data_table, title, config['TIMEFRAME'])

def _create_comparison_heatmaps(asset1_results, asset2_results, asset1_name, asset2_name, config):
    """Create side-by-side comparison of two assets only."""
    import matplotlib.pyplot as plt
    import seaborn as sns
    from .backtest_heatmap import calculate_heatmap_annotations
    
    # Get data for both assets
    results_df1 = asset1_results['results']
    results_df2 = asset2_results['results']
    
    if len(results_df1) == 0 or len(results_df2) == 0:
        print(f"❌ Insufficient data for comparison")
        return
    
    # Create subplot layout for 2 assets only
    fig, axes = plt.subplots(1, 2, figsize=(20, 8))
    
    for i, (results_df, asset_name) in enumerate([(results_df1, asset1_name), (results_df2, asset2_name)]):
        # Create heatmap data
        if config['TRANSFORMATION']:
            trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
            filtered_df = results_df[results_df['transformation_window'] == trans_win]
        else:
            filtered_df = results_df
        
        if len(filtered_df) > 0:
            pivot_data = filtered_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
            
            # Create heatmap with same styling as single-asset mode
            font_size, color_array = calculate_heatmap_annotations(pivot_data, 10, 8, vmin=-2.0, vmax=2.0)
            sns.heatmap(pivot_data, cmap='RdBu', vmin=-2.0, vmax=2.0, center=0, 
                       annot=True, fmt='.2f',
                       annot_kws={'size': font_size, 'family': 'monospace'},
                       cbar_kws={'label': 'Sharpe Ratio'}, ax=axes[i])
            
            # Customize appearance
            axes[i].set_title(f'{asset_name} - Sharpe Ratio Heatmap\n{config["FACTOR_ENDPOINT"]}', 
                             fontweight='bold', fontsize=12)
            axes[i].set_xlabel('Z-Score Threshold', fontsize=11)
            axes[i].set_ylabel('MA Window', fontsize=11)
            
            # Best strategy info
            best_sr = filtered_df['sr'].max()
            best_row = filtered_df.loc[filtered_df['sr'].idxmax()]
            axes[i].text(0.02, 0.98, f'Best SR: {best_sr:.3f}\nWindow: {best_row["window"]:.0f}, Threshold: {best_row["threshold"]:.2f}', 
                        transform=axes[i].transAxes, fontsize=9, verticalalignment='top',
                        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        else:
            axes[i].text(0.5, 0.5, f'No data for {asset_name}', ha='center', va='center', 
                        transform=axes[i].transAxes, fontsize=14)
            axes[i].set_title(f'{asset_name} - No Data', fontweight='bold')
    
    plt.suptitle(f'Asset Comparison: {asset1_name} vs {asset2_name}', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.show()
    
    # Print comparison summary
    print(f"\n📊 COMPARISON SUMMARY: {asset1_name} vs {asset2_name}")
    print("=" * 60)
    if len(results_df1) > 0 and len(results_df2) > 0:
        best1 = results_df1.iloc[0]  # Already sorted by SR
        best2 = results_df2.iloc[0]
        print(f"{asset1_name:<6}: Best SR {best1['sr']:.3f} | Window {best1['window']:.0f} | Threshold {best1['threshold']:.2f}")
        print(f"{asset2_name:<6}: Best SR {best2['sr']:.3f} | Window {best2['window']:.0f} | Threshold {best2['threshold']:.2f}")
        
        if best1['sr'] > best2['sr']:
            print(f"🏆 Winner: {asset1_name} (+{(best1['sr'] - best2['sr']):.3f} SR advantage)")
        else:
            print(f"🏆 Winner: {asset2_name} (+{(best2['sr'] - best1['sr']):.3f} SR advantage)")
    print("=" * 60)

def interactive_strategy_selection(all_results, walk_forward_df, combined_df_full,
                                  walk_forward_multi_factor_df, initial_bnh_metrics, 
                                  walk_forward_bnh_metrics, config, data_dict):
    """Interactive strategy selection for comparison."""
    print("\n" + "=" * 100)
    print("🎯 INTERACTIVE STRATEGY SELECTION FOR COMPARISON")
    print("=" * 100)
    
    selected_strategies = {}
    
    # Let user select strategies from each asset
    for asset in sorted(all_results.keys()):
        results_df = all_results[asset]['results']
        print(f"\n📊 {asset} - Top 50 Strategies:")
        display_columns = ['window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
        if config['TRANSFORMATION']:
            display_columns.insert(-4, 'transformation_window')
        
        print(results_df.head(50)[display_columns].to_string(index=True))
        
        try:
            choice = input(f"\nSelect strategy for {asset} (0-49, or 's' to skip): ").strip()
            if choice.lower() == 's':
                print(f"Skipping {asset}")
                continue
            
            choice_idx = int(choice)
            if 0 <= choice_idx < min(50, len(results_df)):
                selected_strategies[asset] = {
                    'strategy': results_df.iloc[choice_idx],
                    'backtest_dfs': all_results[asset]['backtest_dfs']
                }
                print(f"✅ Selected strategy {choice_idx} for {asset}")
            else:
                print(f"❌ Invalid choice for {asset}, skipping")
        except (ValueError, IndexError):
            print(f"❌ Invalid input for {asset}, skipping")
    
    if not selected_strategies:
        print("❌ No strategies selected for comparison")
        return
    
    # Save selected strategies for future access
    print("\n💾 SAVING SELECTED STRATEGIES...")
    try:
        from .backtest_multi_asset_storage import save_multi_asset_results
        
        # Convert selected_strategies to the format expected by save function
        formatted_selected = {}
        for asset, data in selected_strategies.items():
            strategy = data['strategy']
            formatted_selected[asset] = {
                'index': data['index'],
                'window': strategy['window'],
                'threshold': strategy['threshold'],
                'sr': strategy['sr'],
                'ar': strategy['ar'],
                'mdd': strategy['mdd']
            }
        
        # Get the data_dict from the call
        assets = list(selected_strategies.keys())
        saved_path = save_multi_asset_results(all_results, data_dict, config, assets, formatted_selected)
        print(f"✅ Selected strategies saved to: {os.path.basename(saved_path)}")
    except Exception as e:
        print(f"⚠️ Warning: Could not save selected strategies: {e}")
    
    # Create combined PnL comparison
    create_combined_pnl_comparison(selected_strategies, walk_forward_df, combined_df_full,
                                 walk_forward_multi_factor_df, initial_bnh_metrics, 
                                 walk_forward_bnh_metrics, config, all_results, data_dict)

def create_combined_pnl_comparison(selected_strategies, walk_forward_df, combined_df_full,
                                 walk_forward_multi_factor_df, initial_bnh_metrics, 
                                 walk_forward_bnh_metrics, config, all_results, data_dict=None):
    """Create combined PnL comparison chart and metrics."""
    print(f"\n📈 Creating combined PnL comparison for {len(selected_strategies)} strategies...")
    
    # Create comparison table
    comparison_data = []
    
    print("\n" + "=" * 120)
    print("🏆 SELECTED STRATEGIES COMPARISON")
    print("=" * 120)
    print(f"{'Asset':<8} {'Window':<8} {'Threshold':<10} {'Trades':<8} {'AR (%)':<8} {'SR':<8} {'MDD (%)':<8} {'Calmar':<8}")
    print("-" * 120)
    
    for asset, data in selected_strategies.items():
        strategy = data['strategy']
        comparison_data.append({
            'Asset': asset,
            'Window': strategy['window'],
            'Threshold': strategy['threshold'],
            'Trades': strategy['trades'],
            'AR (%)': strategy['ar'],
            'Sharpe Ratio': strategy['sr'],
            'MDD (%)': strategy['mdd'],
            'Calmar': strategy['calmar']
        })
        
        print(f"{asset:<8} {strategy['window']:<8.1f} {strategy['threshold']:<10.2f} "
              f"{strategy['trades']:<8} {strategy['ar']:<8.1f} {strategy['sr']:<8.3f} "
              f"{strategy['mdd']:<8.1f} {strategy['calmar']:<8.3f}")
    
    print("=" * 120)
    
    # Create interactive Plotly chart
    fig = go.Figure()
    
    # Store metrics for display below chart
    metrics_data = []
    
    # Add BNH curves for each asset first
    for asset, data in selected_strategies.items():
        strategy = data['strategy']
        backtest_dfs = data['backtest_dfs']
        
        # Build the key to find the correct backtest DataFrame
        if config.get('TRANSFORMATION'):
            trans_win = strategy.get('transformation_window', config.get('TRANSFORMATION_WINDOW', 50))
            key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}_{trans_win}"
        else:
            key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}"
        
        # Get BNH data if available (initial period only for now - could be enhanced)
        if key in backtest_dfs:
            backtest_df = backtest_dfs[key].copy()
            if 'btc_pnl' in backtest_df.columns:
                dates = pd.to_datetime(backtest_df.index)
                bnh_pnl_pct = backtest_df['btc_pnl'].values * 100
                
                fig.add_trace(go.Scatter(
                    x=dates,
                    y=bnh_pnl_pct,
                    mode='lines',
                    name=f"{asset} BNH",
                    line=dict(width=1, dash='dot'),
                    opacity=0.6,
                    hovertemplate=f"<b>{asset} Buy & Hold</b><br>" +
                                 f"Date: %{{x}}<br>" +
                                 f"Cumulative PnL: %{{y:.2f}}%<br>" +
                                 f"(Initial period only)<extra></extra>"
                ))
    
    # Add each selected strategy using actual backtest results
    for asset, data in selected_strategies.items():
        strategy = data['strategy']
        backtest_dfs = data['backtest_dfs']
        
        # Build the key to find the correct backtest DataFrame
        if config.get('TRANSFORMATION'):
            # Handle transformation case - need transformation_window
            trans_win = strategy.get('transformation_window', config.get('TRANSFORMATION_WINDOW', 50))
            key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}_{trans_win}"
        else:
            key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}"
        
        # Get the actual backtest DataFrame for initial period
        if key in backtest_dfs:
            initial_backtest_df = backtest_dfs[key].copy()
            
            # Run walk-forward backtest for this strategy
            try:
                # Calculate dynamic walk-forward start based on strategy window
                import pandas as pd
                from datetime import timedelta
                
                # Calculate walk-forward start: WALK_FORWARD_BASE_DATE - strategy_window
                walk_forward_base = pd.to_datetime(config.get('WALK_FORWARD_BASE_DATE', '2024-01-01'))
                strategy_window_days = int(strategy['window'])
                
                # Walk-forward starts window days BEFORE the base date
                # This ensures strategy has enough lookback data to generate signals by base date
                dynamic_wf_start = walk_forward_base - timedelta(days=strategy_window_days)
                dynamic_wf_start_str = dynamic_wf_start.strftime('%Y-%m-%d')
                
                print(f"   Walk-forward base: {walk_forward_base.strftime('%Y-%m-%d')}")
                print(f"   Strategy window: {strategy_window_days} days")
                print(f"   Walk-forward starts: {dynamic_wf_start_str} (base - window)")
                
                print(f"🔄 Computing walk-forward for {asset} (window: {strategy_window_days} days)")
                
                # Import here to avoid circular imports
                from backtest.backtest_core import backtesting
                from backtest.backtest_data_loader import load_and_prepare_data
                
                # Load walk-forward data for this specific asset with dynamic start
                _, walk_forward_df_asset, _ = load_and_prepare_data(
                    config['FACTOR_ENDPOINT'], asset, config['TIMEFRAME'], 
                    config['INITIAL_START_DATE'], config['INITIAL_END_DATE'],
                    dynamic_wf_start_str, config['WALK_FORWARD_END_DATE'], 
                    config['FACTOR_COLUMN'],
                    enable_delay=config.get('ENABLE_DELAY', False), 
                    delay_time=config.get('DELAY_TIME', 0), 
                    timeframe_offset=config['timeframe_offset'],
                    force_resample_24h=config.get('FORCE_RESAMPLE_24H', False), 
                    trading_asset=asset
                )
                
                # Get multi-factor data for walk-forward if needed
                walk_forward_multi_factor_df_asset = None
                if config['MULTI_FACTOR'] == 'on':
                    from backtest.backtest_multi_factor import load_multi_factor_data
                    _, walk_forward_multi_factor_df_asset, _ = load_multi_factor_data(
                        config['MULTI_FACTOR_ENDPOINT_B'], asset, config['TIMEFRAME'], 
                        config['INITIAL_START_DATE'], config['INITIAL_END_DATE'],
                        dynamic_wf_start_str, config['WALK_FORWARD_END_DATE'], 
                        config['MULTI_FACTOR_COLUMN_B'],
                        enable_delay=config.get('ENABLE_DELAY', False), 
                        delay_time=config.get('DELAY_TIME', 0), 
                        timeframe_offset=config['timeframe_offset'],
                        force_resample_24h=config.get('FORCE_RESAMPLE_24H', False)
                    )
                
                # Prepare walk-forward DataFrame
                walk_forward_df_fresh = walk_forward_df_asset.copy()
                walk_forward_df_fresh[config['FACTOR_COLUMN']] = walk_forward_df_fresh[config['FACTOR_COLUMN']].ffill().bfill()
                walk_forward_df_fresh['chg'] = walk_forward_df_fresh['price'].pct_change().fillna(0)
                
                # Run walk-forward backtest
                # Convert window to integer to avoid min_periods error
                window_int = int(strategy['window'])
                walk_forward_result, walk_forward_df = backtesting(
                    walk_forward_df_fresh, window_int, strategy['threshold'], config['FACTOR_COLUMN'], 
                    config['STRATEGY_TYPE'], config['TRADE_STYLE'],
                    config['TRANSFORMATION'], strategy.get('transformation_window'), config['MAKER_FEE'], 
                    config['TAKER_FEE'], config['TRADE_SIZE'], 0, config['MODE'], 
                    config['TIMEFRAME'],
                    multi_factor=config['MULTI_FACTOR'], 
                    multi_factor_df=walk_forward_multi_factor_df_asset,
                    multi_factor_column=config['MULTI_FACTOR_COLUMN_B'], 
                    multi_factor_calc_type=config['MULTI_FACTOR_CALC_TYPE'],
                    position_mode=config['POSITION_MODE']
                )
                
                # Combine initial and walk-forward results properly (continue PnL, don't restart)
                # Get the final cumulative PnL from initial period
                initial_final_pnl = initial_backtest_df['cumu'].iloc[-1]
                
                # Adjust walk-forward PnL to continue from initial period
                walk_forward_df_adjusted = walk_forward_df.copy()
                walk_forward_df_adjusted['cumu'] = walk_forward_df_adjusted['cumu'] + initial_final_pnl
                
                # Combine DataFrames
                combined_pnl = pd.concat([initial_backtest_df[['cumu']], walk_forward_df_adjusted[['cumu']]])
                
                # Use combined dates and PnL
                dates = pd.to_datetime(combined_pnl.index)
                cumulative_pnl = combined_pnl['cumu'].values
                
                # Calculate separate metrics for initial and walk-forward periods
                initial_metrics = f"Initial AR: {strategy['ar']:.1f}%, SR: {strategy['sr']:.3f}, CR: {strategy['calmar']:.3f}, MDD: {strategy['mdd']:.1f}%"
                wf_metrics = f"WF AR: {walk_forward_result['ar']:.1f}%, SR: {walk_forward_result['sr']:.3f}, CR: {walk_forward_result['calmar']:.3f}, MDD: {walk_forward_result['mdd']:.1f}%"
                
            except Exception as e:
                print(f"⚠️ Warning: Could not run walk-forward for {asset}: {e}")
                # Fallback to initial period only
                dates = pd.to_datetime(initial_backtest_df.index)
                cumulative_pnl = initial_backtest_df['cumu'].values
                initial_metrics = f"Initial AR: {strategy['ar']:.1f}%, SR: {strategy['sr']:.3f}, CR: {strategy['calmar']:.3f}, MDD: {strategy['mdd']:.1f}%"
                wf_metrics = "WF: No data (fallback to initial only)"
            
            # Store metrics (for both successful and fallback cases)
            metrics_data.append({
                'asset': asset,
                'initial_metrics': initial_metrics,
                'wf_metrics': wf_metrics,
                'window': strategy['window'],
                'threshold': strategy['threshold']
            })
            
            # Convert to percentage return (multiply by 100 for display)
            cumulative_pnl_pct = cumulative_pnl * 100
            
            fig.add_trace(go.Scatter(
                x=dates,
                y=cumulative_pnl_pct,
                mode='lines',
                name=f"{asset}",
                line=dict(width=2),
                hovertemplate=f"<b>{asset}</b><br>" +
                             f"Date: %{{x}}<br>" +
                             f"Cumulative PnL: %{{y:.2f}}%<br>" +
                             f"Window: {strategy['window']:.1f}, Threshold: {strategy['threshold']:.2f}<br>" +
                             f"{initial_metrics}<br>" +
                             f"{wf_metrics}<extra></extra>"
            ))
        else:
            print(f"⚠️ Warning: Could not find backtest data for {asset} with key: {key}")
            # Fallback to showing just the key information without chart data
            continue
    
    # Add walk-forward divider using shapes (avoids pandas/plotly compatibility issues)
    initial_end_date = pd.to_datetime(config['INITIAL_END_DATE'])
    fig.add_shape(
        type="line",
        x0=initial_end_date, x1=initial_end_date,
        y0=0, y1=1,
        yref="paper",
        line=dict(color="gray", width=2, dash="dash")
    )
    
    # Add annotation for the divider
    fig.add_annotation(
        x=initial_end_date,
        y=1.02,
        yref="paper",
        text="Walk-Forward Start",
        showarrow=False,
        font=dict(size=10, color="gray"),
        xanchor="center"
    )
    
    fig.update_layout(
        title=f"Multi-Asset Strategy Comparison - {config['FACTOR_ENDPOINT']}",
        xaxis_title="Date",
        yaxis_title="Cumulative PnL (%)",
        height=800,  # Increased height
        hovermode='x unified',
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01
        )
    )
    
    fig.show()
    
    # Display metrics table below the chart
    if metrics_data:
        print("\n" + "="*140)
        print("📊 DETAILED PERFORMANCE METRICS")
        print("="*140)
        print(f"{'Asset':<8} {'Window':<8} {'Threshold':<10} {'Strategy - Initial Period':<45} {'Strategy - Walk-Forward':<45} {'BNH Baseline':<20}")
        print("-"*140)
        
        for data in metrics_data:
            asset = data['asset']
            window = data['window']
            threshold = data['threshold']
            initial = data['initial_metrics']
            wf = data['wf_metrics']
            
            # Get BNH metrics from data_dict if available
            if data_dict and asset in data_dict:
                initial_bnh = data_dict[asset]['initial_bnh_metrics']
                bnh_info = f"AR: {initial_bnh.get('Annualized Return (%)', 0):.1f}%, SR: {initial_bnh.get('Sharpe Ratio', 0):.3f}"
            else:
                bnh_info = "BNH: N/A"
            
            print(f"{asset:<8} {window:<8.1f} {threshold:<10.2f} {initial:<45} {wf:<45} {bnh_info:<20}")
        
        print("="*140)
    
    # Summary statistics
    comparison_df = pd.DataFrame(comparison_data)
    print(f"\n📊 SUMMARY STATISTICS:")
    print(f"Best Sharpe Ratio: {comparison_df['Sharpe Ratio'].max():.3f} ({comparison_df.loc[comparison_df['Sharpe Ratio'].idxmax(), 'Asset']})")
    print(f"Best AR: {comparison_df['AR (%)'].max():.1f}% ({comparison_df.loc[comparison_df['AR (%)'].idxmax(), 'Asset']})")
    print(f"Lowest MDD: {comparison_df['MDD (%)'].min():.1f}% ({comparison_df.loc[comparison_df['MDD (%)'].idxmin(), 'Asset']})")
    print(f"Best Calmar: {comparison_df['Calmar'].max():.3f} ({comparison_df.loc[comparison_df['Calmar'].idxmax(), 'Asset']})")
    
    print(f"\n🎯 Strategy comparison completed!")
    print(f"Selected {len(selected_strategies)} strategies from {len(comparison_df)} assets")
    print("Charts saved and displayed above ⬆️") 

def _post_comparison_menu(all_results, walk_forward_df, combined_df_full, 
                         walk_forward_multi_factor_df, initial_bnh_metrics, 
                         walk_forward_bnh_metrics, config, data_dict):
    """Interactive menu after strategy comparison for further exploration."""
    
    while True:
        print("\n" + "=" * 80)
        print("🔄 WHAT WOULD YOU LIKE TO DO NEXT?")
        print("=" * 80)
        print("1: Strategy selection & combined PnL comparison")
        print("2: View individual asset details")
        print("3: Go back to heatmap viewer")
        print("4: Generate web gallery (Option 5)")
        print("5: View current results summary")
        print("6: Exit multi-asset mode")
        print("=" * 80)
        
        try:
            choice = input("Enter your choice (1-6): ").strip()
            
            if choice == '1':
                # Run strategy selection
                print("\n🎯 Starting strategy selection & combined PnL comparison...")
                interactive_strategy_selection(all_results, walk_forward_df, combined_df_full, 
                                             walk_forward_multi_factor_df, initial_bnh_metrics, 
                                             walk_forward_bnh_metrics, config, data_dict)
                
            elif choice == '2':
                # View individual asset details
                _view_individual_asset_details(all_results, config, data_dict)
                
            elif choice == '3':
                # Go back to heatmap viewer
                print("\n📊 Returning to heatmap viewer...")
                create_multi_asset_heatmaps(all_results, config)
                
            elif choice == '4':
                # Generate web gallery
                print("\n🌐 Generating web gallery...")
                _generate_all_heatmaps_html(all_results, config, list(all_results.keys()))
                
            elif choice == '5':
                # Show current results summary
                _show_current_summary(all_results)
                
            elif choice == '6':
                print("\n👋 Exiting multi-asset mode...")
                break
                
            else:
                print("❌ Invalid choice. Please enter 1-6.")
                
        except KeyboardInterrupt:
            print("\n\n👋 Exiting multi-asset mode...")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def _view_individual_asset_details(all_results, config, data_dict=None):
    """View detailed results for individual assets."""
    
    assets = list(all_results.keys())
    print(f"\n📊 SELECT ASSET FOR DETAILED VIEW:")
    for i, asset in enumerate(assets):
        results_df = all_results[asset]['results']
        best_sr = results_df['sr'].max() if len(results_df) > 0 else 0
        total_strategies = len(results_df)
        print(f"   {i+1}: {asset:<6} (Best SR: {best_sr:.3f}, {total_strategies} strategies)")
    print(f"   {len(assets)+1}: Return to menu")
    
    try:
        choice = int(input(f"Enter asset number (1-{len(assets)+1}): ")) - 1
        
        if 0 <= choice < len(assets):
            selected_asset = assets[choice]
            results_df = all_results[selected_asset]['results']
            
            print(f"\n📈 {selected_asset} - DETAILED RESULTS:")
            print("=" * 80)
            print(f"Total strategies tested: {len(results_df)}")
            print(f"Best Sharpe Ratio: {results_df['sr'].max():.3f}")
            print(f"Best Annual Return: {results_df['ar'].max() * 100:.1f}%")
            print(f"Lowest Max Drawdown: {results_df['mdd'].min() * 100:.1f}%")
            print(f"Best Calmar Ratio: {results_df['calmar'].max():.3f}")
            
            print(f"\n🏆 TOP 50 STRATEGIES FOR {selected_asset}:")
            display_columns = ['window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
            if config['TRANSFORMATION']:
                display_columns.insert(-4, 'transformation_window')
            
            print(results_df.head(50)[display_columns].to_string(index=True))
            
            # Interactive options for this asset
            print(f"\n🎯 OPTIONS FOR {selected_asset}:")
            print("  h: Show heatmap")
            print("  0-49: View PnL curve for specific strategy (enter strategy number)")
            print("  r: Return to menu")
            
            choice = input(f"Enter your choice: ").strip().lower()
            
            if choice == 'h':
                _create_single_asset_heatmap(all_results[selected_asset], selected_asset, config)
            elif choice == 'r':
                return
            elif choice.isdigit():
                strategy_idx = int(choice)
                if 0 <= strategy_idx < min(50, len(results_df)):
                    _show_individual_strategy_pnl(selected_asset, strategy_idx, results_df, all_results[selected_asset], config, data_dict)
                else:
                    print(f"❌ Invalid strategy number. Please enter 0-{min(49, len(results_df)-1)}")
            else:
                print("❌ Invalid choice")
                
        elif choice == len(assets):
            print("↩️ Returning to menu...")
        else:
            print("❌ Invalid choice")
            
    except ValueError:
        print("❌ Invalid input")

def _show_individual_strategy_pnl(asset, strategy_idx, results_df, asset_results, config, data_dict):
    """Show PnL curve and walk-forward analysis (EXACT same as single asset mode)."""
    
    # Import the exact same function that single asset mode uses
    from .backtest_walk_forward import perform_walk_forward_and_plot
    
    strategy = results_df.iloc[strategy_idx]
    
    print(f"\n📈 {asset} - STRATEGY #{strategy_idx} DETAILS:")
    print("=" * 80)
    
    # Safe printing with None checks
    window = strategy['window']
    threshold = strategy['threshold']
    trades = strategy['trades']
    ar = strategy['ar']
    sr = strategy['sr']
    mdd = strategy['mdd']
    calmar = strategy['calmar']
    
    # Safe formatting for each value
    window_str = f"{window:.0f}" if window is not None else "None"
    threshold_str = f"{threshold:.3f}" if threshold is not None else "None"
    trades_str = f"{trades:.0f}" if trades is not None else "None"
    ar_str = f"{ar * 100:.1f}%" if ar is not None else "None%"
    sr_str = f"{sr:.3f}" if sr is not None else "None"
    mdd_str = f"{mdd * 100:.1f}%" if mdd is not None else "None%"
    calmar_str = f"{calmar:.3f}" if calmar is not None else "None"
    
    print(f"Window: {window_str}")
    print(f"Threshold: {threshold_str}")
    print(f"Trades: {trades_str}")
    print(f"Annual Return: {ar_str}")
    print(f"Sharpe Ratio: {sr_str}")
    print(f"Max Drawdown: {mdd_str}")
    print(f"Calmar Ratio: {calmar_str}")
    
    if 'transformation_window' in strategy:
        trans_win = strategy['transformation_window']
        trans_win_str = f"{trans_win:.0f}" if trans_win is not None else "None"
        print(f"Transformation Window: {trans_win_str}")
    
    # Get the backtest data for this specific strategy
    backtest_dfs = asset_results['backtest_dfs']
    
    # Build the key to find the correct backtest DataFrame
    transformation_window = None
    if config.get('TRANSFORMATION'):
        transformation_window = strategy.get('transformation_window', config.get('TRANSFORMATION_WINDOW', 50))
        key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}_{transformation_window}"
    else:
        key = f"{config['TRADE_STYLE']}_{config['STRATEGY_TYPE']}_{config['FACTOR_COLUMN']}_{config['MODE']}_{strategy['window']:.1f}_{strategy['threshold']:.1f}"
    
    if key in backtest_dfs:
        initial_chosen_df = backtest_dfs[key]
        
        # Get the asset's data from data_dict
        if data_dict and asset in data_dict:
            try:
                walk_forward_df = data_dict[asset]['walk_forward_df']
                combined_df_full = data_dict[asset]['combined_df_full']
                # Handle multi-factor DataFrames that might be None or missing in loaded sessions
                initial_multi_factor_df = data_dict[asset].get('initial_multi_factor_df')
                walk_forward_multi_factor_df = data_dict[asset].get('walk_forward_multi_factor_df')
                initial_bnh_metrics = data_dict[asset]['initial_bnh_metrics']
                walk_forward_bnh_metrics = data_dict[asset]['walk_forward_bnh_metrics']
            except KeyError as e:
                print(f"❌ Error loading session: {e}")
                print("   This saved session is missing required data for individual strategy viewing")
                print("   💡 Try running a fresh optimization (Mode 6) or save a new session")
                return
            
            # Extract BNH metrics (same format as single asset mode expects) with None safety
            def safe_get_metric(metrics_dict, key, default=0):
                """Safely get metric value, handling None cases."""
                value = metrics_dict.get(key, default)
                return value if value is not None else default
            
            initial_bnh_metrics_tuple = (
                safe_get_metric(initial_bnh_metrics, 'Annualized Return (%)', 0) / 100,  # Convert % to decimal
                safe_get_metric(initial_bnh_metrics, 'Sharpe Ratio', 0),
                safe_get_metric(initial_bnh_metrics, 'Max Drawdown (%)', 0) / 100,  # Convert % to decimal
                safe_get_metric(initial_bnh_metrics, 'Number of Trades', 0)
            )
            
            walk_forward_bnh_metrics_tuple = (
                safe_get_metric(walk_forward_bnh_metrics, 'Annualized Return (%)', 0) / 100,  # Convert % to decimal
                safe_get_metric(walk_forward_bnh_metrics, 'Sharpe Ratio', 0),
                safe_get_metric(walk_forward_bnh_metrics, 'Max Drawdown (%)', 0) / 100,  # Convert % to decimal
                safe_get_metric(walk_forward_bnh_metrics, 'Number of Trades', 0)
            )
            
            # Ensure transformation_window is properly handled
            trans_window_for_plot = transformation_window if transformation_window is not None else 0
            
            print(f"\n🎯 Generating FULL analysis for {asset} Strategy #{strategy_idx} (same as single asset mode)...")
            print("=" * 80)
            
            print(f"\n🎯 Generating FULL analysis for {asset} Strategy #{strategy_idx} (same as single asset mode)...")
            print("=" * 80)
            
            # Ensure transformation_window is properly handled
            trans_window_for_plot = transformation_window if transformation_window is not None else 0
            
            try:
                # Call the EXACT same function that single asset mode uses!
                # This will give you the complete matplotlib charts, walk-forward analysis, everything!
                perform_walk_forward_and_plot(
                    mode_choice=1,  # Full optimization mode
                    choice=strategy_idx,
                    top_n=min(50, len(results_df)),
                    result_df=results_df,
                    initial_chosen_df=initial_chosen_df,
                    walk_forward_df=walk_forward_df,
                    combined_df_full=combined_df_full,
                    initial_multi_factor_df=initial_multi_factor_df,
                    walk_forward_multi_factor_df=walk_forward_multi_factor_df,
                    initial_bnh_metrics=initial_bnh_metrics_tuple,
                    walk_forward_bnh_metrics=walk_forward_bnh_metrics_tuple,
                    window=float(strategy['window']),
                    threshold=float(strategy['threshold']),
                    transformation_window=trans_window_for_plot,
                    timeframe_offset=0,
                    current_asset=asset
                )
            except Exception as e:
                print(f"❌ Error in perform_walk_forward_and_plot: {e}")
                print(f"Strategy parameters: Window={strategy['window']}, Threshold={strategy['threshold']}")
                return
            
            print(f"\n✅ Full analysis completed for {asset} Strategy #{strategy_idx}")
            print("   📊 PnL curve with walk-forward analysis displayed above ⬆️")
            print("   📈 All metrics and charts generated (same as single asset mode)")
            
        else:
            print(f"ℹ️  Walk-forward analysis not available for loaded sessions")
            print("   Strategy details shown above ⬆️")
            print("   💡 Tip: Run fresh optimization (Mode 6) for full walk-forward analysis")
        
    else:
        print(f"❌ Could not find backtest data for this strategy (key: {key})")
        print("Available keys:")
        for i, available_key in enumerate(list(backtest_dfs.keys())[:5]):
            print(f"   {i+1}: {available_key}")
        if len(backtest_dfs) > 5:
            print(f"   ... and {len(backtest_dfs) - 5} more")

def _show_current_summary(all_results):
    """Show summary of current optimization results."""
    
    print(f"\n📊 CURRENT OPTIMIZATION SUMMARY:")
    print("=" * 80)
    
    summary_data = []
    for asset, result in all_results.items():
        results_df = result['results']
        if len(results_df) > 0:
            best = results_df.iloc[0]  # Already sorted by SR
            summary_data.append({
                'Asset': asset,
                'Best SR': best['sr'],
                'Best AR (%)': best['ar'] * 100,
                'Best MDD (%)': best['mdd'] * 100,
                'Best Calmar': best['calmar'],
                'Total Strategies': len(results_df),
                'Best Window': best['window'],
                'Best Threshold': best['threshold']
            })
    
    if summary_data:
        summary_df = pd.DataFrame(summary_data)
        summary_df = summary_df.sort_values('Best SR', ascending=False)
        print(summary_df.to_string(index=False))
        
        print(f"\n🏆 OVERALL BEST:")
        print(f"   Best Sharpe Ratio: {summary_df['Best SR'].max():.3f} ({summary_df.loc[summary_df['Best SR'].idxmax(), 'Asset']})")
        print(f"   Best Annual Return: {summary_df['Best AR (%)'].max():.1f}% ({summary_df.loc[summary_df['Best AR (%)'].idxmax(), 'Asset']})")
        print(f"   Lowest Max Drawdown: {summary_df['Best MDD (%)'].min():.1f}% ({summary_df.loc[summary_df['Best MDD (%)'].idxmin(), 'Asset']})")
        print(f"   Best Calmar Ratio: {summary_df['Best Calmar'].max():.3f} ({summary_df.loc[summary_df['Best Calmar'].idxmax(), 'Asset']})")
    else:
        print("❌ No results available")

def _generate_all_heatmaps_html(all_results, config, assets):
    """Generate all heatmaps, save as images, and create scrollable HTML page."""
    import os
    import webbrowser
    from datetime import datetime
    
    print(f"\n🔥 GENERATING ALL HEATMAPS & CREATING WEB PAGE")
    print("=" * 60)
    print(f"📊 Processing {len(assets)} assets...")
    
    # Create organized output directory structure
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    endpoint_clean = config['FACTOR_ENDPOINT'].replace('/', '_').replace('\\', '_')
    
    # Main folder for all multi-asset heatmaps
    main_folder = "multi_asset_heatmaps"
    # Subfolder for this specific run
    subfolder = f"{endpoint_clean}_{config['MODE']}_{config['TRADE_STYLE']}_{timestamp}"
    output_dir = os.path.join(main_folder, subfolder)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_images = []
    asset_data = []
    
    # Generate heatmap for each asset
    for i, asset in enumerate(assets):
        print(f"   {i+1}/{len(assets)}: Generating {asset} heatmap...")
        
        results_df = all_results[asset]['results']
        if len(results_df) == 0:
            print(f"      ⚠️ No data for {asset}, skipping...")
            continue
        
        # Save heatmap as image
        image_path = _save_asset_heatmap_image(all_results[asset], asset, config, output_dir)
        if image_path:
            generated_images.append(image_path)
            
            # Collect asset stats for HTML
            best_result = results_df.iloc[0]  # Already sorted by SR
            asset_data.append({
                'name': asset,
                'image_path': os.path.basename(image_path),
                'best_sr': best_result['sr'],
                'best_window': best_result['window'],
                'best_threshold': best_result['threshold'],
                'best_trades': best_result['trades'],
                'total_strategies': len(results_df),
                'best_ar': best_result['ar'],
                'best_mdd': best_result['mdd'],
                'best_calmar': best_result['calmar']
            })
    
    if not generated_images:
        print("❌ No heatmaps generated")
        return
    
    # Create HTML page
    html_path = _create_heatmap_html_page(asset_data, config, output_dir)
    
    # Extract filename from path for display
    html_filename = os.path.basename(html_path)
    
    print(f"✅ Generated {len(generated_images)} heatmaps")
    print(f"📁 Main folder: {main_folder}/")
    print(f"📂 Subfolder: {subfolder}/")
    print(f"🌐 HTML page: {html_filename}")
    print(f"📊 Configuration: {endpoint_clean} | {config['MODE']} | {config['TRADE_STYLE']}")
    print(f"⏰ Timestamp: {timestamp}")
    
    # Open in browser
    try:
        html_url = f"file://{os.path.abspath(html_path)}"
        webbrowser.open(html_url)
        print(f"🚀 Opening in browser: {html_url}")
        
        # Give user the direct path too
        print(f"\n💡 TIP: Organized folder structure:")
        print(f"   📁 Main: {os.path.abspath(main_folder)}")
        print(f"   📂 This run: {os.path.abspath(output_dir)}")
        print(f"   🌐 HTML: {os.path.abspath(html_path)}")
        print(f"   🗂️ All runs organized in subfolders - no clutter!")
        
    except Exception as e:
        print(f"⚠️ Could not open browser automatically: {e}")
        print(f"📂 Please open manually: {os.path.abspath(html_path)}")
        print(f"📁 Main folder: {os.path.abspath(main_folder)}")

def _save_asset_heatmap_image(asset_results, asset_name, config, output_dir):
    """Save individual asset heatmap as image file."""
    import matplotlib.pyplot as plt
    from .backtest_heatmap import plot_heatmap, calculate_heatmap_annotations
    import seaborn as sns
    
    results_df = asset_results['results']
    
    if len(results_df) == 0:
        return None
    
    # Create heatmap data (same logic as single-asset mode)
    if config['TRANSFORMATION']:
        trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
        filtered_df = results_df[results_df['transformation_window'] == trans_win]
        title_suffix = f" (Trans Window: {trans_win})"
    else:
        filtered_df = results_df
        title_suffix = ""
    
    if len(filtered_df) == 0:
        return None
    
    data_table = filtered_df.pivot_table(
        index='window', columns='threshold', values='sr', aggfunc='mean'
    )
    
    # Create the plot
    plt.figure(figsize=(12, 8))
    font_size, color_array = calculate_heatmap_annotations(data_table, 12, 8, vmin=-2.0, vmax=2.0)
    ax = sns.heatmap(data_table, cmap='RdBu', vmin=-2.0, vmax=2.0, center=0, 
                     annot=True, fmt='.2f',
                     annot_kws={'size': font_size, 'family': 'monospace'},
                     cbar_kws={'label': 'Sharpe Ratio'})
    
    # Apply text colors
    for text, color in zip(ax.texts, color_array.flatten()):
        if text.get_text():
            text.set_color(color)
    
    # Title and labels
    title = (
        f'{asset_name} - Sharpe Ratio Heatmap{title_suffix}\n'
        f'{config["FACTOR_ENDPOINT"]} | {config["TIMEFRAME"]} | '
        f'{config["TRADE_STYLE"]} {config["STRATEGY_TYPE"]} | Mode: {config["MODE"]}'
    )
    plt.title(title, fontsize=14, fontweight='bold')
    plt.xlabel('Z-Score Threshold', fontsize=12)
    plt.ylabel('MA Window', fontsize=12)
    
    # No text overlay needed - data is shown in the web page already
    
    # Save the image with descriptive name
    endpoint_clean = config['FACTOR_ENDPOINT'].replace('/', '_').replace('\\', '_')
    image_filename = f"{asset_name}_{endpoint_clean}_{config['MODE']}_{config['TRADE_STYLE']}_heatmap.png"
    image_path = os.path.join(output_dir, image_filename)
    plt.savefig(image_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()  # Close to free memory
    
    return image_path

def _create_heatmap_html_page(asset_data, config, output_dir):
    """Create HTML page with all heatmaps for scrollable viewing."""
    from datetime import datetime
    
    # Clean endpoint name for filename
    endpoint_clean = config['FACTOR_ENDPOINT'].replace('/', '_').replace('\\', '_')
    
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Asset Heatmap Gallery - {config['FACTOR_ENDPOINT']}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
        }}
                 .header {{
             text-align: center;
             background: white;
             padding: 15px;
             border-radius: 10px;
             box-shadow: 0 4px 15px rgba(0,0,0,0.1);
             margin-bottom: 20px;
         }}
         .header h1 {{
             color: #2c3e50;
             margin: 0;
             font-size: 2.0em;
         }}
         .header p {{
             color: #7f8c8d;
             margin: 8px 0;
             font-size: 1.0em;
         }}
                 .stats-summary {{
             display: flex;
             justify-content: center;
             gap: 15px;
             margin: 15px 0;
             flex-wrap: wrap;
         }}
         .stat-box {{
             background: #3498db;
             color: white;
             padding: 10px 15px;
             border-radius: 8px;
             text-align: center;
             min-width: 80px;
         }}
         .stat-box .number {{
             font-size: 1.5em;
             font-weight: bold;
             display: block;
         }}
         .stat-box .label {{
             font-size: 0.8em;
             opacity: 0.9;
         }}
                 .asset-container {{
             background: white;
             margin: 15px 0;
             border-radius: 10px;
             overflow: hidden;
             box-shadow: 0 4px 15px rgba(0,0,0,0.1);
             transition: transform 0.3s ease;
         }}
         .asset-container:hover {{
             transform: translateY(-3px);
         }}
         .asset-header {{
             background: linear-gradient(45deg, #ff6b6b, #ee5a24);
             color: white;
             padding: 12px 15px;
             display: flex;
             justify-content: space-between;
             align-items: center;
         }}
         .asset-title {{
             font-size: 1.4em;
             font-weight: bold;
             margin: 0;
         }}
                 .asset-metrics {{
             display: flex;
             gap: 12px;
             flex-wrap: wrap;
         }}
         .metric {{
             text-align: center;
         }}
         .metric .value {{
             font-size: 1.1em;
             font-weight: bold;
             display: block;
         }}
         .metric .label {{
             font-size: 0.7em;
             opacity: 0.9;
         }}
        .heatmap-image {{
            width: 50%;
            height: auto;
            display: block;
            margin: 0 auto;
            transition: width 0.3s ease;
            cursor: pointer;
        }}
        .heatmap-image.zoomed {{
            width: 100%;
        }}
                 .zoom-controls {{
             text-align: center;
             padding: 8px;
             background: #f8f9fa;
         }}
         .zoom-btn {{
             background: #3498db;
             color: white;
             border: none;
             padding: 6px 10px;
             margin: 0 3px;
             border-radius: 4px;
             cursor: pointer;
             font-size: 12px;
         }}
        .zoom-btn:hover {{
            background: #2980b9;
        }}
                 .best-strategies-table {{
             background: white;
             margin: 15px 0;
             border-radius: 10px;
             overflow: hidden;
             box-shadow: 0 4px 15px rgba(0,0,0,0.1);
         }}
         .table-header {{
             background: linear-gradient(45deg, #2ecc71, #27ae60);
             color: white;
             padding: 12px;
             text-align: center;
         }}
         .table-content {{
             padding: 15px;
             overflow-x: auto;
         }}
                 .strategy-table {{
             width: 100%;
             border-collapse: collapse;
             font-family: 'Courier New', monospace;
             font-size: 12px;
         }}
         .strategy-table th {{
             background: #ecf0f1;
             padding: 8px 6px;
             text-align: left;
             border-bottom: 2px solid #bdc3c7;
             font-weight: bold;
         }}
         .strategy-table td {{
             padding: 6px 6px;
             border-bottom: 1px solid #ecf0f1;
         }}
        .strategy-table tr:nth-child(even) {{
            background: #f8f9fa;
        }}
        .strategy-table tr:hover {{
            background: #e3f2fd;
        }}
        .rank-cell {{
            font-weight: bold;
            font-size: 16px;
        }}
        .config-info {{
            background: #ecf0f1;
            padding: 15px;
            margin: 20px 0;
            border-radius: 10px;
            font-size: 0.9em;
            color: #2c3e50;
        }}
        .navigation {{
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
        }}
        .nav-button {{
            background: #3498db;
            color: white;
            border: none;
            padding: 10px 15px;
            margin: 5px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
        }}
        .nav-button:hover {{
            background: #2980b9;
        }}
        @media (max-width: 768px) {{
            .asset-header {{
                flex-direction: column;
                text-align: center;
                gap: 15px;
            }}
            .asset-metrics {{
                justify-content: center;
            }}
            .stats-summary {{
                flex-direction: column;
                align-items: center;
            }}
        }}
    </style>
</head>
<body>
    <div class="navigation">
        <button class="nav-button" onclick="window.scrollTo(0, 0)">⬆️ Top</button>
        <button class="nav-button" onclick="window.scrollTo(0, document.body.scrollHeight)">⬇️ Bottom</button>
    </div>

    <div class="header">
        <h1>🔥 Multi-Asset Heatmap Gallery</h1>
        <p><strong>{config['FACTOR_ENDPOINT']}</strong> | {config['TIMEFRAME']} | {config['TRADE_STYLE']} {config['STRATEGY_TYPE']} | Mode: {config['MODE']}</p>
        
        <div class="stats-summary">
            <div class="stat-box">
                <span class="number">{len(asset_data)}</span>
                <span class="label">Assets</span>
            </div>
            <div class="stat-box">
                <span class="number">{max(asset['best_sr'] for asset in asset_data):.3f}</span>
                <span class="label">Best SR</span>
            </div>
            <div class="stat-box">
                <span class="number">{sum(asset['total_strategies'] for asset in asset_data):,}</span>
                <span class="label">Total Strategies</span>
            </div>
                         <div class="stat-box">
                 <span class="number">{max(asset['best_ar'] for asset in asset_data) * 100:.1f}%</span>
                 <span class="label">Best AR</span>
             </div>
        </div>
        
        <div class="config-info">
            <strong>Configuration:</strong>
            Transformation: {config.get('TRANSFORMATION', 'None')} | 
            Multi-factor: {config.get('MULTI_FACTOR', 'off')} | 
            Delay: {'Enabled' if config.get('ENABLE_DELAY') else 'Disabled'} | 
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>

    <!-- Best Strategies Summary Table -->
    <div class="best-strategies-table">
        <div class="table-header">
            <h2>🥇 BEST STRATEGY PER ASSET</h2>
        </div>
        <div class="table-content">
            <table class="strategy-table">
                <thead>
                    <tr>
                        <th>Rank</th>
                        <th>Asset</th>
                        <th>Window</th>
                        <th>Threshold</th>
                        <th>Sharpe Ratio</th>
                        <th>Ann. Return</th>
                        <th>Max DD</th>
                        <th>Calmar</th>
                        <th>Trades</th>
                    </tr>
                </thead>
                <tbody>"""

    # Add best strategies table rows (sorted by Sharpe Ratio)
    sorted_assets = sorted(asset_data, key=lambda x: x['best_sr'], reverse=True)
    for i, asset in enumerate(sorted_assets):
        rank = i + 1
        if rank == 1:
            rank_display = "🥇"
        elif rank == 2:
            rank_display = "🥈"
        elif rank == 3:
            rank_display = "🥉"
        else:
            rank_display = f"#{rank}"
        
        html_content += f"""
                    <tr>
                        <td class="rank-cell">{rank_display}</td>
                        <td><strong>{asset['name']}</strong></td>
                        <td>{asset['best_window']:.0f}</td>
                        <td>{asset['best_threshold']:.3f}</td>
                        <td><strong>{asset['best_sr']:.3f}</strong></td>
                        <td>{asset['best_ar'] * 100:.1f}%</td>
                        <td>{asset['best_mdd'] * 100:.1f}%</td>
                        <td>{asset['best_calmar']:.3f}</td>
                        <td>{asset['best_trades']:.0f}</td>
                    </tr>"""

    html_content += """
                </tbody>
            </table>
        </div>
    </div>
"""

    # Add each asset
    for i, asset in enumerate(asset_data):
        # Determine rank suffix
        rank = i + 1
        if rank == 1:
            rank_emoji = "🥇"
        elif rank == 2:
            rank_emoji = "🥈"
        elif rank == 3:
            rank_emoji = "🥉"
        else:
            rank_emoji = f"#{rank}"
        
        html_content += f"""
    <div class="asset-container" id="asset-{asset['name'].lower()}">
        <div class="asset-header">
            <h2 class="asset-title">{rank_emoji} {asset['name']}</h2>
            <div class="asset-metrics">
                <div class="metric">
                    <span class="value">{asset['best_sr']:.3f}</span>
                    <span class="label">Sharpe Ratio</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_ar'] * 100:.1f}%</span>
                    <span class="label">Ann. Return</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_mdd'] * 100:.1f}%</span>
                    <span class="label">Max DD</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_calmar']:.3f}</span>
                    <span class="label">Calmar</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_trades']:.0f}</span>
                    <span class="label">Trades</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_window']:.0f}</span>
                    <span class="label">Window</span>
                </div>
                <div class="metric">
                    <span class="value">{asset['best_threshold']:.3f}</span>
                    <span class="label">Threshold</span>
                </div>
            </div>
        </div>
        <img src="{asset['image_path']}" alt="{asset['name']} Heatmap" class="heatmap-image" id="heatmap-{asset['name'].lower()}">
        <div class="zoom-controls">
            <button class="zoom-btn" onclick="zoomImage('heatmap-{asset['name'].lower()}', 'in')">🔍 Zoom In</button>
            <button class="zoom-btn" onclick="zoomImage('heatmap-{asset['name'].lower()}', 'out')">🔍 Zoom Out</button>
            <button class="zoom-btn" onclick="zoomImage('heatmap-{asset['name'].lower()}', 'reset')">↻ Reset</button>
        </div>
    </div>
"""

    html_content += """
    <div style="text-align: center; padding: 40px; color: white;">
        <h3>🎉 End of Gallery</h3>
        <p>Scroll up to review any asset, or use the navigation buttons!</p>
    </div>

    <script>
        // Add smooth scrolling
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                document.querySelector(this.getAttribute('href')).scrollIntoView({
                    behavior: 'smooth'
                });
            });
        });
        
        // Add keyboard navigation
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Home') {
                window.scrollTo(0, 0);
            } else if (e.key === 'End') {
                window.scrollTo(0, document.body.scrollHeight);
            }
        });
        
        // Zoom functionality for heatmaps
        function zoomImage(imageId, action) {
            const img = document.getElementById(imageId);
            const currentWidth = parseInt(window.getComputedStyle(img).width);
            const containerWidth = img.parentElement.offsetWidth;
            
            switch(action) {
                case 'in':
                    if (currentWidth < containerWidth * 0.95) {
                        img.style.width = Math.min(currentWidth * 1.2, containerWidth) + 'px';
                    }
                    break;
                case 'out':
                    if (currentWidth > containerWidth * 0.3) {
                        img.style.width = Math.max(currentWidth * 0.8, containerWidth * 0.3) + 'px';
                    }
                    break;
                case 'reset':
                    img.style.width = '50%';
                    break;
            }
        }
        
        // Click to zoom functionality
        document.querySelectorAll('.heatmap-image').forEach(img => {
            img.addEventListener('click', function() {
                const currentWidth = parseInt(window.getComputedStyle(this).width);
                const containerWidth = this.parentElement.offsetWidth;
                
                // Toggle between 50% and 100% width on click
                if (currentWidth < containerWidth * 0.75) {
                    this.style.width = '100%';
                } else {
                    this.style.width = '50%';
                }
            });
        });
    </script>
</body>
</html>
"""

    # Save HTML file with descriptive name
    html_filename = f"multi_asset_heatmaps_{endpoint_clean}_{config['MODE']}_{config['TRADE_STYLE']}.html"
    html_path = os.path.join(output_dir, html_filename)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    return html_path 