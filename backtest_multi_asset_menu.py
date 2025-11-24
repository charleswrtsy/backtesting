"""
Multi-Asset Backtesting - Menu & Navigation Module

This module handles all interactive menus, navigation, and user interaction
for the multi-asset backtesting system.
"""

import pandas as pd


def show_current_summary(all_results):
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


def post_comparison_menu(all_results, walk_forward_df, combined_df_full, 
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
                from .backtest_multi_asset_strategy_selection import interactive_strategy_selection
                interactive_strategy_selection(all_results, walk_forward_df, combined_df_full, 
                                             walk_forward_multi_factor_df, initial_bnh_metrics, 
                                             walk_forward_bnh_metrics, config, data_dict)
                
            elif choice == '2':
                # View individual asset details
                from .backtest_multi_asset_individual import view_individual_asset_details
                view_individual_asset_details(all_results, config, data_dict)
                
            elif choice == '3':
                # Go back to heatmap viewer
                print("\n📊 Returning to heatmap viewer...")
                from .backtest_multi_asset_heatmaps import create_multi_asset_heatmaps
                create_multi_asset_heatmaps(all_results, config)
                
            elif choice == '4':
                # Generate web gallery
                print("\n🌐 Generating web gallery...")
                from .backtest_multi_asset_html import generate_all_heatmaps_html
                generate_all_heatmaps_html(all_results, config, list(all_results.keys()))
                
            elif choice == '5':
                # Show current results summary
                show_current_summary(all_results)
                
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


def strategy_selection_confirmation(all_results, config):
    """Ask user if they want to proceed to strategy selection."""
    print("\n" + "=" * 80)
    print("🤔 STRATEGY SELECTION & COMBINED PnL COMPARISON")
    print("=" * 80)
    print("Next step: Select strategies from each asset to create a combined PnL curve.")
    print("This will go through each asset and ask you to pick a strategy (0-9).")
    print("📊 Skip this if you just want to browse heatmaps or individual assets.")
    print("=" * 80)
    
    try:
        proceed = input("Proceed to strategy selection now? (y/n): ").strip().lower()
        return proceed == 'y'
        
    except KeyboardInterrupt:
        print("\n\n👋 Exiting multi-asset mode...")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def display_navigation_info():
    """Display navigation information."""
    print("\n💡 NAVIGATION TIPS:")
    print("   • Use numbers (0-19) to view individual strategy PnL curves")
    print("   • Type 'h' to show heatmaps")
    print("   • Type 'r' to return to previous menu")
    print("   • All charts are interactive with zoom and hover details")
    print("   • Web galleries include zoom controls and full-screen viewing")


def display_welcome_message(assets, config):
    """Display welcome message for multi-asset mode."""
    print("\n" + "=" * 100)
    print("🔥 MULTI-ASSET BACKTESTING SYSTEM")
    print("=" * 100)
    print(f"📊 Analyzing {len(assets)} assets: {', '.join(assets)}")
    print(f"🎯 Strategy: {config['TRADE_STYLE']} {config['STRATEGY_TYPE']}")
    print(f"📈 Factor: {config['FACTOR_ENDPOINT']} | Mode: {config['MODE']}")
    print(f"⏱️ Timeframe: {config['TIMEFRAME']}")
    if config['TRANSFORMATION']:
        print(f"🔄 Transformation: {config['TRANSFORMATION']} (Windows: {config['TRANSFORMATION_WINDOW_LIST']})")
    if config['MULTI_FACTOR'] == 'on':
        print(f"📊 Multi-Factor: {config['MULTI_FACTOR_ENDPOINT_B']} ({config['MULTI_FACTOR_CALC_TYPE']})")
    print("=" * 100)


def display_optimization_progress(assets, config):
    """Display optimization progress information."""
    total_combinations = len(config['WINDOW_LIST']) * len(config['THRESHOLD_LIST'])
    if config['TRANSFORMATION']:
        total_combinations *= len(config['TRANSFORMATION_WINDOW_LIST'])
    
    print(f"\n🚀 OPTIMIZATION DETAILS:")
    print(f"   Assets: {len(assets)}")
    print(f"   Windows: {len(config['WINDOW_LIST'])} ({min(config['WINDOW_LIST'])}-{max(config['WINDOW_LIST'])})")
    print(f"   Thresholds: {len(config['THRESHOLD_LIST'])} ({min(config['THRESHOLD_LIST']):.1f}-{max(config['THRESHOLD_LIST']):.1f})")
    if config['TRANSFORMATION']:
        print(f"   Transformation Windows: {len(config['TRANSFORMATION_WINDOW_LIST'])}")
    print(f"   Combinations per asset: {total_combinations:,}")
    print(f"   Total combinations: {total_combinations * len(assets):,}")
    print(f"   Parallel workers: 3")
    print(f"   Caching: Enabled")


def show_completion_summary(all_results, processing_time=None):
    """Show completion summary after optimization."""
    print("\n" + "=" * 80)
    print("🎉 MULTI-ASSET OPTIMIZATION COMPLETED!")
    print("=" * 80)
    
    if processing_time:
        print(f"⏱️ Processing time: {processing_time:.1f} seconds")
    
    print(f"✅ Successfully optimized {len(all_results)} assets")
    
    # Quick stats
    total_strategies = sum(len(result['results']) for result in all_results.values())
    best_srs = [result['results']['sr'].max() for result in all_results.values() if len(result['results']) > 0]
    
    if best_srs:
        print(f"📊 Total strategies tested: {total_strategies:,}")
        print(f"🏆 Best Sharpe Ratio: {max(best_srs):.3f}")
        print(f"📈 Average best SR: {sum(best_srs)/len(best_srs):.3f}")
    
    print("=" * 80)
    print("🎯 Ready for analysis! Choose from heatmaps, strategy selection, or web gallery.")
    print("=" * 80) 