"""
Multi-Asset Backtesting - Individual Strategy Analysis Module

This module handles detailed analysis of individual assets and strategies,
including PnL curve generation and strategy comparison.
"""

import pandas as pd


def view_individual_asset_details(all_results, config, data_dict=None):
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
            
            print(f"\n🏆 TOP 20 STRATEGIES FOR {selected_asset}:")
            display_columns = ['window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
            if config['TRANSFORMATION']:
                display_columns.insert(-4, 'transformation_window')
            
            print(results_df.head(20)[display_columns].to_string(index=True))
            
            # Interactive options for this asset
            print(f"\n🎯 OPTIONS FOR {selected_asset}:")
            print("  h: Show heatmap")
            print("  0-19: View PnL curve for specific strategy (enter strategy number)")
            print("  r: Return to menu")
            
            choice = input(f"Enter your choice: ").strip().lower()
            
            if choice == 'h':
                from .backtest_multi_asset_heatmaps import _create_single_asset_heatmap
                _create_single_asset_heatmap(all_results[selected_asset], selected_asset, config)
            elif choice == 'r':
                return
            elif choice.isdigit():
                strategy_idx = int(choice)
                if 0 <= strategy_idx < min(20, len(results_df)):
                    show_individual_strategy_pnl(selected_asset, strategy_idx, results_df, all_results[selected_asset], config, data_dict)
                else:
                    print(f"❌ Invalid strategy number. Please enter 0-{min(19, len(results_df)-1)}")
            else:
                print("❌ Invalid choice")
                
        elif choice == len(assets):
            print("↩️ Returning to menu...")
        else:
            print("❌ Invalid choice")
            
    except ValueError:
        print("❌ Invalid input")


def show_individual_strategy_pnl(asset, strategy_idx, results_df, asset_results, config, data_dict):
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
            walk_forward_df = data_dict[asset]['walk_forward_df']
            combined_df_full = data_dict[asset]['combined_df_full']
            initial_multi_factor_df = data_dict[asset]['initial_multi_factor_df']
            walk_forward_multi_factor_df = data_dict[asset]['walk_forward_multi_factor_df']
            initial_bnh_metrics = data_dict[asset]['initial_bnh_metrics']
            walk_forward_bnh_metrics = data_dict[asset]['walk_forward_bnh_metrics']
            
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
            print(f"❌ Could not find complete data for {asset} in data_dict")
            print("   Required data: walk_forward_df, combined_df_full, multi_factor_dfs, bnh_metrics")
        
    else:
        print(f"❌ Could not find backtest data for this strategy (key: {key})")
        print("Available keys:")
        for i, available_key in enumerate(list(backtest_dfs.keys())[:5]):
            print(f"   {i+1}: {available_key}")
        if len(backtest_dfs) > 5:
            print(f"   ... and {len(backtest_dfs) - 5} more")


def compare_strategies_across_assets(all_results, config, selected_strategies=None):
    """Compare specific strategies across multiple assets."""
    
    if selected_strategies is None:
        selected_strategies = {}
        
        print("\n🔄 CROSS-ASSET STRATEGY COMPARISON")
        print("=" * 80)
        print("Select one strategy from each asset for comparison:")
        
        for asset in sorted(all_results.keys()):
            results_df = all_results[asset]['results']
            print(f"\n📊 {asset} - Top 5 Strategies:")
            display_columns = ['window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
            print(results_df.head(5)[display_columns].to_string(index=True))
            
            try:
                choice = input(f"Select strategy for {asset} (0-4, or 's' to skip): ").strip()
                if choice.lower() == 's':
                    continue
                    
                choice_idx = int(choice)
                if 0 <= choice_idx < min(5, len(results_df)):
                    selected_strategies[asset] = results_df.iloc[choice_idx]
                    print(f"✅ Selected strategy {choice_idx} for {asset}")
                    
            except (ValueError, IndexError):
                print(f"❌ Invalid input for {asset}, skipping")
    
    if not selected_strategies:
        print("❌ No strategies selected for comparison")
        return
    
    # Display comparison table
    print("\n" + "=" * 120)
    print("🏆 CROSS-ASSET STRATEGY COMPARISON")
    print("=" * 120)
    print(f"{'Asset':<8} {'Window':<8} {'Threshold':<10} {'Trades':<8} {'AR (%)':<8} {'SR':<8} {'MDD (%)':<8} {'Calmar':<8}")
    print("-" * 120)
    
    for asset, strategy in selected_strategies.items():
        print(f"{asset:<8} {strategy['window']:<8.1f} {strategy['threshold']:<10.2f} "
              f"{strategy['trades']:<8} {strategy['ar'] * 100:<8.1f} {strategy['sr']:<8.3f} "
              f"{strategy['mdd'] * 100:<8.1f} {strategy['calmar']:<8.3f}")
    
    print("=" * 120)
    
    # Summary statistics
    comparison_df = pd.DataFrame(selected_strategies).T
    print(f"\n📊 COMPARISON SUMMARY:")
    print(f"Best Sharpe Ratio: {comparison_df['sr'].max():.3f} ({comparison_df['sr'].idxmax()})")
    print(f"Best Annual Return: {comparison_df['ar'].max() * 100:.1f}% ({comparison_df['ar'].idxmax()})")
    print(f"Lowest Max Drawdown: {comparison_df['mdd'].min() * 100:.1f}% ({comparison_df['mdd'].idxmin()})")
    print(f"Best Calmar Ratio: {comparison_df['calmar'].max():.3f} ({comparison_df['calmar'].idxmax()})")
    
    return selected_strategies


def show_asset_performance_ranking(all_results):
    """Show performance ranking across all assets."""
    
    print("\n📊 MULTI-ASSET PERFORMANCE RANKING")
    print("=" * 100)
    
    ranking_data = []
    for asset, result in all_results.items():
        results_df = result['results']
        if len(results_df) > 0:
            best = results_df.iloc[0]
            ranking_data.append({
                'Asset': asset,
                'Best_SR': best['sr'],
                'Best_AR': best['ar'] * 100,
                'Best_MDD': best['mdd'] * 100,
                'Best_Calmar': best['calmar'],
                'Total_Strategies': len(results_df),
                'Avg_SR': results_df['sr'].mean(),
                'Top_10_Avg_SR': results_df.head(10)['sr'].mean()
            })
    
    if ranking_data:
        ranking_df = pd.DataFrame(ranking_data)
        
        # Sort by different metrics
        print("🏆 RANKING BY BEST SHARPE RATIO:")
        sr_ranking = ranking_df.sort_values('Best_SR', ascending=False)
        for i, (_, row) in enumerate(sr_ranking.iterrows(), 1):
            print(f"   {i:2d}. {row['Asset']:<6} - SR: {row['Best_SR']:.3f}, AR: {row['Best_AR']:5.1f}%, MDD: {row['Best_MDD']:5.1f}%")
        
        print(f"\n📈 RANKING BY ANNUAL RETURN:")
        ar_ranking = ranking_df.sort_values('Best_AR', ascending=False)
        for i, (_, row) in enumerate(ar_ranking.iterrows(), 1):
            print(f"   {i:2d}. {row['Asset']:<6} - AR: {row['Best_AR']:5.1f}%, SR: {row['Best_SR']:.3f}, MDD: {row['Best_MDD']:5.1f}%")
        
        print(f"\n🛡️ RANKING BY LOWEST DRAWDOWN:")
        mdd_ranking = ranking_df.sort_values('Best_MDD', ascending=True)
        for i, (_, row) in enumerate(mdd_ranking.iterrows(), 1):
            print(f"   {i:2d}. {row['Asset']:<6} - MDD: {row['Best_MDD']:5.1f}%, SR: {row['Best_SR']:.3f}, AR: {row['Best_AR']:5.1f}%")
        
        print(f"\n⚖️ RANKING BY CALMAR RATIO:")
        calmar_ranking = ranking_df.sort_values('Best_Calmar', ascending=False)
        for i, (_, row) in enumerate(calmar_ranking.iterrows(), 1):
            print(f"   {i:2d}. {row['Asset']:<6} - Calmar: {row['Best_Calmar']:.3f}, SR: {row['Best_SR']:.3f}, AR: {row['Best_AR']:5.1f}%")
        
        print("=" * 100)
    else:
        print("❌ No ranking data available")


def show_strategy_distribution_analysis(all_results):
    """Show analysis of strategy parameter distributions across assets."""
    
    print("\n📊 STRATEGY PARAMETER DISTRIBUTION ANALYSIS")
    print("=" * 80)
    
    all_strategies = []
    for asset, result in all_results.items():
        results_df = result['results'].copy()
        results_df['asset'] = asset
        all_strategies.append(results_df)
    
    if all_strategies:
        combined_df = pd.concat(all_strategies, ignore_index=True)
        
        print(f"📈 WINDOW ANALYSIS (Top 10% strategies):")
        top_10_pct = int(len(combined_df) * 0.1)
        top_strategies = combined_df.head(top_10_pct)
        
        window_counts = top_strategies['window'].value_counts().head(5)
        print("   Most successful windows:")
        for window, count in window_counts.items():
            percentage = (count / len(top_strategies)) * 100
            print(f"     Window {window:3.0f}: {count:3d} strategies ({percentage:4.1f}%)")
        
        print(f"\n🎯 THRESHOLD ANALYSIS (Top 10% strategies):")
        threshold_ranges = pd.cut(top_strategies['threshold'], bins=5, precision=2)
        threshold_counts = threshold_ranges.value_counts()
        print("   Most successful threshold ranges:")
        for range_val, count in threshold_counts.items():
            percentage = (count / len(top_strategies)) * 100
            print(f"     {range_val}: {count:3d} strategies ({percentage:4.1f}%)")
        
        print(f"\n🏆 PERFORMANCE DISTRIBUTION:")
        print(f"   Sharpe Ratio - Mean: {combined_df['sr'].mean():.3f}, Std: {combined_df['sr'].std():.3f}")
        print(f"   Annual Return - Mean: {combined_df['ar'].mean() * 100:.1f}%, Std: {combined_df['ar'].std() * 100:.1f}%")
        print(f"   Max Drawdown - Mean: {combined_df['mdd'].mean() * 100:.1f}%, Std: {combined_df['mdd'].std() * 100:.1f}%")
        
        print("=" * 80)
    else:
        print("❌ No strategy data available for analysis") 