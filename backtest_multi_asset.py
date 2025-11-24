"""
Multi-Asset Backtesting Module
Handles parallel backtesting across multiple assets with comparison functionality.

USAGE:
This module is automatically used when MULTI_ASSET_MODE = True in backtest_main.py

Features:
- Parallel processing of multiple assets
- Individual backtest results for each asset
- Comparison charts (performance, risk-return, equity curves)
- Summary tables ranked by performance metrics
- Integrated with existing backtest infrastructure

Example:
    from backtest.backtest_multi_asset import run_multi_asset_backtests
    
    config = {'FACTOR_ENDPOINT': 'market/price_usd_close', ...}
    asset_list = ['BTC', 'ETH', 'BNB']
    results = run_multi_asset_backtests(config, asset_list)
"""

import sys
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add parent directory to Python path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

from backtest.backtest_data_loader import load_and_prepare_data
from backtest.backtest_metrics import calculate_bnh_metrics
from backtest.backtest_mode_selection import run_mode_selection
from backtest.backtest_multi_factor import load_multi_factor_data

class MultiAssetBacktester:
    """Multi-asset backtesting system integrated with existing backtest infrastructure."""
    
    def __init__(self, config):
        """Initialize with configuration from backtest_main.py"""
        self.config = config
        self.results = {}
    
    def run_single_asset_backtest(self, asset, trading_asset=None):
        """Run backtest for a single asset and return results."""
        try:
            print(f"🚀 Starting backtest for {asset}...")
            
            # Use the asset as trading asset if not specified
            if trading_asset is None:
                trading_asset = asset
            
            # Load and prepare data
            initial_df, walk_forward_df, combined_df_full = load_and_prepare_data(
                self.config['FACTOR_ENDPOINT'], asset, self.config['TIMEFRAME'], 
                self.config['INITIAL_START_DATE'], self.config['INITIAL_END_DATE'],
                self.config['WALK_FORWARD_START_DATE'], self.config['WALK_FORWARD_END_DATE'], 
                self.config['FACTOR_COLUMN'],
                enable_delay=self.config['ENABLE_DELAY'], delay_time=self.config['DELAY_TIME'], 
                timeframe_offset=self.config['TIMEFRAME_OFFSET'],
                force_resample_24h=self.config['FORCE_RESAMPLE_24H'], trading_asset=trading_asset
            )

            # Load multi-factor data if enabled
            if self.config['MULTI_FACTOR'] == 'on':
                initial_multi_factor_df, walk_forward_multi_factor_df, combined_multi_factor_df = load_multi_factor_data(
                    self.config['MULTI_FACTOR_ENDPOINT_B'], asset, self.config['TIMEFRAME'], 
                    self.config['INITIAL_START_DATE'], self.config['INITIAL_END_DATE'],
                    self.config['WALK_FORWARD_START_DATE'], self.config['WALK_FORWARD_END_DATE'], 
                    self.config['MULTI_FACTOR_COLUMN_B'],
                    enable_delay=self.config['ENABLE_DELAY'], delay_time=self.config['DELAY_TIME'], 
                    timeframe_offset=self.config['TIMEFRAME_OFFSET'],
                    force_resample_24h=self.config['FORCE_RESAMPLE_24H']
                )
            else:
                initial_multi_factor_df = None
                walk_forward_multi_factor_df = None
                combined_multi_factor_df = None

            # Calculate BNH metrics
            initial_bnh_metrics = calculate_bnh_metrics(initial_df, self.config['TIMEFRAME'])
            walk_forward_bnh_metrics = calculate_bnh_metrics(walk_forward_df, self.config['TIMEFRAME'])

            # Store the results
            result = {
                'asset': asset,
                'trading_asset': trading_asset,
                'initial_df': initial_df,
                'walk_forward_df': walk_forward_df,
                'combined_df_full': combined_df_full,
                'initial_multi_factor_df': initial_multi_factor_df,
                'walk_forward_multi_factor_df': walk_forward_multi_factor_df,
                'combined_multi_factor_df': combined_multi_factor_df,
                'initial_bnh_metrics': initial_bnh_metrics,
                'walk_forward_bnh_metrics': walk_forward_bnh_metrics
            }
            
            print(f"✅ Completed data loading for {asset}")
            return asset, result
            
        except Exception as e:
            print(f"❌ Error processing {asset}: {e}")
            return asset, None

    def run_parallel_backtests(self, asset_list):
        """Run backtests for multiple assets in parallel."""
        print(f"🔥 MULTI-ASSET MODE: Running backtests for {len(asset_list)} assets")
        print(f"📈 Assets: {', '.join(asset_list)}")
        print(f"🎯 Factor: {self.config['FACTOR_ENDPOINT']}")
        print("=" * 80)
        
        results = {}
        
        # Run backtests in parallel
        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_asset = {
                executor.submit(self.run_single_asset_backtest, asset): asset 
                for asset in asset_list
            }
            
            for future in as_completed(future_to_asset):
                asset, result = future.result()
                if result:
                    results[asset] = result
                else:
                    print(f"⚠️  Skipping {asset} due to errors")
        
        print("=" * 80)
        print(f"🎉 Completed data loading for {len(results)} assets")
        
        if results:
            # Run backtesting for each asset
            print("\n🔍 Running backtesting analysis for each asset...")
            for asset, result in results.items():
                print(f"\n--- BACKTESTING RESULTS FOR {asset} ---")
                run_mode_selection(
                    result['initial_df'], result['walk_forward_df'], result['combined_df_full'],
                    result['initial_multi_factor_df'], result['walk_forward_multi_factor_df'],
                    result['combined_multi_factor_df'], result['initial_bnh_metrics'], 
                    result['walk_forward_bnh_metrics'], timeframe_offset=self.config['TIMEFRAME_OFFSET'], current_asset=asset
                )
            
            # Store results for comparison
            self.results = results
            
            # Create comparison plots and summary
            self.create_comparison_analysis()
        
        return results

    def create_comparison_analysis(self):
        """Create all comparison analysis."""
        print("\n📊 Creating multi-asset comparison analysis...")
        
        # 1. Summary table
        self.create_summary_table()
        
        # 2. Comparison plots
        self.create_performance_comparison_chart()
        self.create_combined_equity_curves()
        self.create_risk_return_scatter()

    def create_summary_table(self):
        """Create and print a summary table of all assets."""
        print("\n" + "=" * 120)
        print("🏆 MULTI-ASSET BACKTESTING SUMMARY")
        print("=" * 120)
        
        summary_data = []
        for asset, result in self.results.items():
            initial_metrics = result['initial_bnh_metrics']
            wf_metrics = result['walk_forward_bnh_metrics']
            
            summary_data.append({
                'Asset': asset,
                'Initial_Return': initial_metrics.get('Annualized Return (%)', 0),
                'Initial_Sharpe': initial_metrics.get('Sharpe Ratio', 0),
                'Initial_MaxDD': initial_metrics.get('Maximum Drawdown (%)', 0),
                'WF_Return': wf_metrics.get('Annualized Return (%)', 0),
                'WF_Sharpe': wf_metrics.get('Sharpe Ratio', 0),
                'WF_MaxDD': wf_metrics.get('Maximum Drawdown (%)', 0),
            })
        
        summary_df = pd.DataFrame(summary_data)
        summary_df = summary_df.sort_values('WF_Sharpe', ascending=False)
        
        print(f"{'Asset':<6} {'Init Ret':<10} {'WF Ret':<10} {'Init Sharpe':<12} {'WF Sharpe':<12} {'Init MaxDD':<12} {'WF MaxDD':<12}")
        print("-" * 120)
        
        for _, row in summary_df.iterrows():
            print(f"{row['Asset']:<6} {row['Initial_Return']:<10.2f} {row['WF_Return']:<10.2f} "
                  f"{row['Initial_Sharpe']:<12.3f} {row['WF_Sharpe']:<12.3f} "
                  f"{row['Initial_MaxDD']:<12.2f} {row['WF_MaxDD']:<12.2f}")
        
        print("=" * 120)

    def create_performance_comparison_chart(self):
        """Create performance comparison bar chart."""
        assets = list(self.results.keys())
        initial_returns = [self.results[asset]['initial_bnh_metrics'].get('Annualized Return (%)', 0) for asset in assets]
        wf_returns = [self.results[asset]['walk_forward_bnh_metrics'].get('Annualized Return (%)', 0) for asset in assets]
        initial_sharpe = [self.results[asset]['initial_bnh_metrics'].get('Sharpe Ratio', 0) for asset in assets]
        wf_sharpe = [self.results[asset]['walk_forward_bnh_metrics'].get('Sharpe Ratio', 0) for asset in assets]
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Annualized Returns (%)', 'Sharpe Ratios', 'Performance Summary', 'Asset Rankings'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"colspan": 2}, None]],
            vertical_spacing=0.15
        )
        
        # Returns comparison
        fig.add_trace(go.Bar(name='Initial Period', x=assets, y=initial_returns, marker_color='blue'), row=1, col=1)
        fig.add_trace(go.Bar(name='Walk-Forward', x=assets, y=wf_returns, marker_color='orange'), row=1, col=1)
        
        # Sharpe comparison
        fig.add_trace(go.Bar(name='Initial Sharpe', x=assets, y=initial_sharpe, marker_color='blue', showlegend=False), row=1, col=2)
        fig.add_trace(go.Bar(name='WF Sharpe', x=assets, y=wf_sharpe, marker_color='orange', showlegend=False), row=1, col=2)
        
        # Summary table
        fig.add_trace(
            go.Table(
                header=dict(values=['Asset', 'Initial Return (%)', 'WF Return (%)', 'Initial Sharpe', 'WF Sharpe']),
                cells=dict(values=[
                    assets,
                    [f"{ret:.2f}" for ret in initial_returns],
                    [f"{ret:.2f}" for ret in wf_returns],
                    [f"{sharpe:.3f}" for sharpe in initial_sharpe],
                    [f"{sharpe:.3f}" for sharpe in wf_sharpe]
                ])
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title=f'Multi-Asset Performance Comparison - {self.config["FACTOR_ENDPOINT"]}',
            height=800,
            showlegend=True
        )
        
        fig.show()

    def create_combined_equity_curves(self):
        """Create combined normalized equity curves for all assets."""
        fig = go.Figure()
        
        for asset, result in self.results.items():
            df = result['combined_df_full']
            if 'price' in df.columns and len(df) > 0:
                # Normalize prices to start at 100
                normalized_price = (df['price'] / df['price'].iloc[0]) * 100
                
                fig.add_trace(go.Scatter(
                    x=df.index,
                    y=normalized_price,
                    mode='lines',
                    name=f'{asset}',
                    line=dict(width=2)
                ))
        
        fig.update_layout(
            title=f'Multi-Asset Normalized Price Comparison (Base = 100) - {self.config["FACTOR_ENDPOINT"]}',
            xaxis_title='Date',
            yaxis_title='Normalized Price',
            height=600,
            hovermode='x unified',
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01
            )
        )
        
        fig.show()

    def create_risk_return_scatter(self):
        """Create risk-return scatter plot."""
        fig = go.Figure()
        
        # Collect data
        initial_returns = []
        initial_maxdd = []
        wf_returns = []
        wf_maxdd = []
        assets = []
        
        for asset, result in self.results.items():
            assets.append(asset)
            initial_returns.append(result['initial_bnh_metrics'].get('Annualized Return (%)', 0))
            initial_maxdd.append(abs(result['initial_bnh_metrics'].get('Maximum Drawdown (%)', 0)))
            wf_returns.append(result['walk_forward_bnh_metrics'].get('Annualized Return (%)', 0))
            wf_maxdd.append(abs(result['walk_forward_bnh_metrics'].get('Maximum Drawdown (%)', 0)))
        
        # Initial period
        fig.add_trace(go.Scatter(
            x=initial_maxdd,
            y=initial_returns,
            mode='markers+text',
            text=assets,
            textposition='top center',
            name='Initial Period',
            marker=dict(size=12, color='blue', opacity=0.7)
        ))
        
        # Walk-forward period
        fig.add_trace(go.Scatter(
            x=wf_maxdd,
            y=wf_returns,
            mode='markers+text',
            text=assets,
            textposition='bottom center',
            name='Walk-Forward',
            marker=dict(size=12, color='orange', opacity=0.7)
        ))
        
        fig.update_layout(
            title=f'Risk-Return Profile by Asset - {self.config["FACTOR_ENDPOINT"]}',
            xaxis_title='Maximum Drawdown (%)',
            yaxis_title='Annualized Return (%)',
            height=600
        )
        
        fig.show()

# ================================
# CONVENIENCE FUNCTION
# ================================

def run_multi_asset_backtests(config, asset_list):
    """Convenience function to run multi-asset backtests."""
    backtester = MultiAssetBacktester(config)
    return backtester.run_parallel_backtests(asset_list) 