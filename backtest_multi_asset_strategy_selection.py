"""
Multi-Asset Backtesting - Strategy Selection Module

This module handles interactive strategy selection and combined PnL comparison
across multiple assets.
"""

import pandas as pd
import plotly.graph_objects as go
from datetime import timedelta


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
        print(f"\n📊 {asset} - Top 10 Strategies:")
        display_columns = ['window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
        if config['TRANSFORMATION']:
            display_columns.insert(-4, 'transformation_window')
        
        print(results_df.head(10)[display_columns].to_string(index=True))
        
        try:
            choice = input(f"\nSelect strategy for {asset} (0-9, or 's' to skip): ").strip()
            if choice.lower() == 's':
                print(f"Skipping {asset}")
                continue
            
            choice_idx = int(choice)
            if 0 <= choice_idx < min(10, len(results_df)):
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
                    timeframe_offset=config.get('timeframe_offset', 0),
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
                        timeframe_offset=config.get('timeframe_offset', 0),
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
                
                # Convert to percentage
                cumulative_pnl_pct = cumulative_pnl * 100
                
                # Calculate metrics for hover
                initial_ar = strategy['ar'] * 100
                initial_sr = strategy['sr']
                initial_mdd = strategy['mdd'] * 100
                initial_metrics = f"Initial: AR={initial_ar:.1f}%, SR={initial_sr:.3f}, MDD={initial_mdd:.1f}%"
                
                if walk_forward_result:
                    wf_ar = walk_forward_result['ar'] * 100
                    wf_sr = walk_forward_result['sr']
                    wf_mdd = walk_forward_result['mdd'] * 100
                    wf_metrics = f"WF: AR={wf_ar:.1f}%, SR={wf_sr:.3f}, MDD={wf_mdd:.1f}%"
                else:
                    wf_metrics = "WF: N/A"
                
                # Store for table display
                metrics_data.append({
                    'asset': asset,
                    'window': strategy['window'],
                    'threshold': strategy['threshold'],
                    'initial_metrics': initial_metrics,
                    'wf_metrics': wf_metrics
                })
                
                # Add to plot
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
                
            except Exception as e:
                print(f"❌ Error processing {asset}: {e}")
                
                # Fallback to just initial period
                dates = pd.to_datetime(initial_backtest_df.index)
                cumulative_pnl_pct = initial_backtest_df['cumu'].values * 100
                
                initial_ar = strategy['ar'] * 100
                initial_sr = strategy['sr']
                initial_mdd = strategy['mdd'] * 100
                initial_metrics = f"Initial: AR={initial_ar:.1f}%, SR={initial_sr:.3f}, MDD={initial_mdd:.1f}%"
                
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
                                 f"WF: Error<extra></extra>"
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