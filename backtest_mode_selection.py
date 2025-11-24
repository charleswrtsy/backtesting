import pandas as pd
import numpy as np
from .backtest_strategy_type import apply_strategy_type
from .backtest_trade_style import apply_trade_style
from .backtest_transformation import apply_transformation
from .backtest_mode import calculate_z_score
from .backtest_multi_factor import apply_multi_factor
from .backtest_heatmap import plot_heatmap
from .backtest_walk_forward import perform_walk_forward_and_plot
from .backtest_equity_curve import perform_equity_curve_trading
from .backtest_core import backtesting
from . import backtest_simple_sharpe_heatmap as simple_sharpe_heatmap

# Plateau detection integration
from .backtest_plateau_single_mode import add_plateau_analysis_to_single_mode

def run_mode_selection(initial_df, walk_forward_df, combined_df_full, initial_multi_factor_df,
                       walk_forward_multi_factor_df, combined_multi_factor_df, initial_bnh_metrics,
                       walk_forward_bnh_metrics, timeframe_offset=0, current_asset=None):
    """Run backtest based on user-selected mode."""
    from .backtest_main import (
        WINDOW_LIST, THRESHOLD_LIST, TRANSFORMATION_WINDOW_LIST, ASSET, STRATEGY_TYPE, TRADE_STYLE,
        TRANSFORMATION, MODE, MULTI_FACTOR, MULTI_FACTOR_ENDPOINT_B, MULTI_FACTOR_COLUMN_B,
        MULTI_FACTOR_CALC_TYPE, INITIAL_START_DATE, INITIAL_END_DATE, WALK_FORWARD_WINDOW_DAYS,
        WALK_FORWARD_START_DATE, WALK_FORWARD_END_DATE, MAKER_FEE, TAKER_FEE, TRADE_SIZE, POSITION_MODE,
        FACTOR_COLUMN, TIMEFRAME, FACTOR_ENDPOINT, TRANSFORMATION_WINDOW, TRADING_ASSET, ENABLE_DELAY, DELAY_TIME,
        FORCE_RESAMPLE_24H, WALK_FORWARD_BASE_DATE, MULTI_ASSET_LIST,  # Added MULTI_ASSET_LIST
        ENABLE_PLATEAU_DETECTION, PLATEAU_SHARPE_THRESHOLD, PLATEAU_STABILITY_THRESHOLD,  # Added plateau detection settings
        PLATEAU_STABILITY_WINDOWS, PLATEAU_WINDOW_WEIGHTS  # Added plateau detection window configuration
    )
    
    # Use current_asset if provided (for multi-asset mode), otherwise use global ASSET
    CURRENT_ASSET = current_asset if current_asset is not None else ASSET

    print("Choose backtest mode:")
    print("1: Full optimization")
    print("2: Single backtest")
    print("3: Combined long/short strategy with separate windows/thresholds")
    print("4: Equity Curve Trading")
    print("5: Multi-Timeframe Sharpe Heatmap (All timeframes & offsets)")
    print("6: Multi-Asset Full Optimization & Comparison")
    print("7: Cache Management (Clear/Show Cache)")
    print("8: Load Saved Multi-Asset Results")
    try:
        mode_choice = int(input("Enter mode (1, 2, 3, 4, 5, 6, 7, or 8): "))
        if mode_choice not in [1, 2, 3, 4, 5, 6, 7, 8]:
            raise ValueError("Mode must be 1, 2, 3, 4, 5, 6, 7, or 8")
    except ValueError as e:
        print(f"Invalid mode choice: {e}")
        exit()

    if mode_choice == 1:
        result_list = []
        backtest_dfs = {}
        try:
            if TRANSFORMATION:
                for trans_win in TRANSFORMATION_WINDOW_LIST:
                    for window in WINDOW_LIST:
                        for threshold in THRESHOLD_LIST:
                            result, temp_df = backtesting(
                                initial_df, window, threshold, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
                                TRANSFORMATION, trans_win, MAKER_FEE, TAKER_FEE, TRADE_SIZE, 0, MODE, TIMEFRAME,
                                multi_factor=MULTI_FACTOR, multi_factor_df=initial_multi_factor_df,
                                multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                                position_mode=POSITION_MODE
                            )
                            result_list.append(result)
                            key = f"{TRADE_STYLE}_{STRATEGY_TYPE}_{FACTOR_COLUMN}_{MODE}_{window:.1f}_{threshold:.1f}_{trans_win}"
                            backtest_dfs[key] = temp_df
            else:
                for window in WINDOW_LIST:
                    for threshold in THRESHOLD_LIST:
                        result, temp_df = backtesting(
                            initial_df, window, threshold, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
                            TRANSFORMATION, None, MAKER_FEE, TAKER_FEE, TRADE_SIZE, 0, MODE, TIMEFRAME,
                            multi_factor=MULTI_FACTOR, multi_factor_df=initial_multi_factor_df,
                            multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                            position_mode=POSITION_MODE
                        )
                        result_list.append(result)
                        key = f"{TRADE_STYLE}_{STRATEGY_TYPE}_{FACTOR_COLUMN}_{MODE}_{window:.1f}_{threshold:.1f}"
                        backtest_dfs[key] = temp_df
        except Exception as e:
            print(f"Error during mode 1 backtesting: {e}")
            exit()

        result_df = pd.DataFrame(result_list)
        result_df['Strategy'] = (result_df['trade_style'] + " " + result_df['strategy_type'] + " (" +
                                result_df['factor'] + " - " + MODE + ")")
        result_df = result_df.sort_values(by='sr', ascending=False).reset_index(drop=True)

        # Print results
        if TRANSFORMATION:
            columns_to_show = ['Strategy', 'window', 'threshold', 'transformation_window', 'trades', 'ar', 'sr', 'mdd',
                              'calmar']
            for trans_win in TRANSFORMATION_WINDOW_LIST:
                trans_df = result_df[result_df['transformation_window'] == trans_win]
                trans_df = trans_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
                top_n_trans = min(40, len(trans_df))
                print(
                    f"\nTop {top_n_trans} Strategies for Transformation Window {trans_win} "
                    f"({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - Mode: {MODE} - "
                    f"Timeframe: {TIMEFRAME} - Initial Period {INITIAL_START_DATE} to {INITIAL_END_DATE}):"
                )
                print(trans_df.head(top_n_trans)[columns_to_show])
        print(
            f"\nAll Ranked Strategies ({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - Mode: {MODE} - "
            f"Timeframe: {TIMEFRAME} - Initial Period {INITIAL_START_DATE} to {INITIAL_END_DATE}):"
        )
        print(result_df.head(10))

        # Plot heatmaps
        if TRANSFORMATION:
            for trans_win in TRANSFORMATION_WINDOW_LIST:
                data_table = result_df[result_df['transformation_window'] == trans_win].pivot(
                    index='window', columns='threshold', values='sr'
                )
                print(
                    f"\nSharpe Ratio Heatmap Data (Transformation Window: {trans_win}, {TRADE_STYLE} {STRATEGY_TYPE} "
                    f"with {FACTOR_COLUMN} - Mode: {MODE} - Timeframe: {TIMEFRAME} - Initial Period):"
                )
                print(data_table)
                title = (
                    f'Initial Backtest Sharpe Ratio (Trans Window: {trans_win}) - {CURRENT_ASSET}, {TIMEFRAME}, '
                    f'{TRADE_STYLE} {STRATEGY_TYPE}, {FACTOR_ENDPOINT}, Mode: {MODE}, Net of Fees'
                )
                plot_heatmap(data_table, title, TIMEFRAME, f'heatmap_trans_{trans_win}.png', offset=timeframe_offset)
                
                # Add plateau analysis for transformation mode
                if ENABLE_PLATEAU_DETECTION:
                    print(f"\n🔍 PLATEAU ANALYSIS (Transformation Window: {trans_win})...")
                    print("=" * 60)
                    
                    plateau_results = add_plateau_analysis_to_single_mode(
                        result_df[result_df['transformation_window'] == trans_win], 
                        CURRENT_ASSET, 
                        {
                            'ASSET': CURRENT_ASSET,
                            'STRATEGY_TYPE': STRATEGY_TYPE,
                            'TRADE_STYLE': TRADE_STYLE,
                            'MODE': MODE,
                            'TIMEFRAME': TIMEFRAME,
                            'TRANSFORMATION': TRANSFORMATION,
                            'TRANSFORMATION_WINDOW_LIST': [trans_win]
                        },
                        sharpe_threshold=PLATEAU_SHARPE_THRESHOLD,
                        stability_threshold=PLATEAU_STABILITY_THRESHOLD,
                        stability_windows=PLATEAU_STABILITY_WINDOWS,
                        window_weights=PLATEAU_WINDOW_WEIGHTS
                    )
                    
                    if plateau_results and plateau_results['plateaus']:
                        print(plateau_results['recommendation'])
                    else:
                        print("❌ No stable plateaus found. Consider adjusting thresholds or expanding parameter space.")
        else:
            data_table = result_df.pivot(index='window', columns='threshold', values='sr')
            print(
                f"\nSharpe Ratio Heatmap Data ({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - Mode: {MODE} - "
                f"Timeframe: {TIMEFRAME} - Initial Period):"
            )
            print(data_table)
            title = (
                f'Initial Backtest Sharpe Ratio - {CURRENT_ASSET}, {TIMEFRAME}, {TRADE_STYLE} {STRATEGY_TYPE}, '
                f'{FACTOR_ENDPOINT}, Mode: {MODE}, Net of Fees'
            )
            plot_heatmap(data_table, title, TIMEFRAME, 'heatmap.png', offset=timeframe_offset)
            
            # Add plateau analysis for standard mode
            if ENABLE_PLATEAU_DETECTION:
                print(f"\n🔍 RUNNING AUTOMATED PLATEAU DETECTION...")
                print("=" * 60)
                
                plateau_results = add_plateau_analysis_to_single_mode(
                    result_df, 
                    CURRENT_ASSET, 
                    {
                        'ASSET': CURRENT_ASSET,
                        'STRATEGY_TYPE': STRATEGY_TYPE,
                        'TRADE_STYLE': TRADE_STYLE,
                        'MODE': MODE,
                        'TIMEFRAME': TIMEFRAME,
                        'TRANSFORMATION': TRANSFORMATION,
                        'TRANSFORMATION_WINDOW_LIST': TRANSFORMATION_WINDOW_LIST
                    },
                    sharpe_threshold=PLATEAU_SHARPE_THRESHOLD,
                    stability_threshold=PLATEAU_STABILITY_THRESHOLD,
                    stability_windows=PLATEAU_STABILITY_WINDOWS,
                    window_weights=PLATEAU_WINDOW_WEIGHTS
                )
                
                # Display plateau recommendation if found
                if plateau_results and plateau_results['plateaus']:
                    print(plateau_results['recommendation'])
                else:
                    print("❌ No stable plateaus found. Consider adjusting thresholds or expanding parameter space.")

        # Extract plateau scores and variance if available
        plateau_scores = {}
        plateau_variances = {}
        if ENABLE_PLATEAU_DETECTION and 'plateau_results' in locals() and plateau_results and plateau_results.get('ranking_df') is not None:
            ranking_df = plateau_results['ranking_df']
            for _, row in ranking_df.iterrows():
                key = (int(row['Window']), float(row['Threshold']))
                plateau_scores[key] = row['Combined_Score']
                plateau_variances[key] = row['Variance']
            
            # Also extract variance for ALL strategies from the full variance map
            if 'plateau_results' in locals() and plateau_results and 'heatmap_data' in plateau_results:
                # Get the variance map from plateau analysis
                try:
                    from .backtest_plateau_single_mode import SingleModePlateauDetector
                    detector = SingleModePlateauDetector(
                        sharpe_threshold=PLATEAU_SHARPE_THRESHOLD,
                        stability_threshold=PLATEAU_STABILITY_THRESHOLD,
                        stability_windows=PLATEAU_STABILITY_WINDOWS,
                        window_weights=PLATEAU_WINDOW_WEIGHTS
                    )
                    
                    # Calculate variance for the entire heatmap
                    heatmap_array = plateau_results['heatmap_data'].values
                    variance_map = detector._calculate_stability(heatmap_array)
                    
                    # Calculate plateau scores for ALL strategies (not just threshold-filtered ones)
                    print("📊 Calculating plateau scores for all strategies...")
                    strategies_found = 0
                    strategies_missing = 0
                    
                    # Debug: Check what parameters are available in heatmap vs result_df
                    heatmap_windows = set(plateau_results['heatmap_data'].index)
                    heatmap_thresholds = set(plateau_results['heatmap_data'].columns)
                    result_windows = set(result_df['window'])
                    result_thresholds = set(result_df['threshold'])
                    
                    print(f"🔍 Heatmap parameters: {len(heatmap_windows)} windows, {len(heatmap_thresholds)} thresholds")
                    print(f"🔍 Result parameters: {len(result_windows)} windows, {len(result_thresholds)} thresholds")
                    
                    for _, row in result_df.iterrows():
                        try:
                            # Use .get_loc for more robust index finding
                            window_idx = plateau_results['heatmap_data'].index.get_loc(row['window'])
                            threshold_idx = plateau_results['heatmap_data'].columns.get_loc(row['threshold'])
                            
                            key = (int(row['window']), float(row['threshold']))
                            if key not in plateau_variances:
                                plateau_variances[key] = variance_map[window_idx, threshold_idx]
                                strategies_found += 1
                            
                            # Calculate plateau score for ALL strategies using the formula
                            sharpe = row['sr']
                            variance = plateau_variances[key]
                            plateau_score = sharpe * (1 - variance)
                            
                            # Store in the plateau_scores dictionary
                            plateau_scores[key] = plateau_score
                            
                        except (KeyError, ValueError) as e:
                            strategies_missing += 1
                            print(f"⚠️  Strategy {row['window']}, {row['threshold']} not in heatmap: {e}")
                            continue
                    
                    print(f"✅ Calculated variance for {strategies_found} additional strategies")
                    print(f"⚠️  Could not calculate variance for {strategies_missing} strategies")
                    
                except Exception as e:
                    print(f"⚠️  Could not calculate variance for all strategies: {e}")
                    import traceback
                    traceback.print_exc()
        
        # Add plateau score and variance columns to result_df if scores are available
        if plateau_scores:
            result_df['plateau_score'] = result_df.apply(
                lambda row: plateau_scores.get((row['window'], row['threshold']), np.nan), axis=1
            )
            result_df['variance'] = result_df.apply(
                lambda row: plateau_variances.get((row['window'], row['threshold']), np.nan), axis=1
            )
            # Format plateau scores and variance to 3 decimal places for better readability
            result_df['plateau_score'] = result_df['plateau_score'].round(3)
            result_df['variance'] = result_df['variance'].round(3)
            # Sort by plateau score if available, otherwise keep original order
            result_df_sorted = result_df.sort_values('plateau_score', ascending=False, na_position='last')
        else:
            result_df_sorted = result_df
        
        top_n = min(50, len(result_df_sorted))
        
        # Strategy selection loop - allows viewing multiple strategies
        sort_name = "Plateau Score"  # Default sorting
        while True:
            if plateau_scores:
                print(f"\nTop {top_n} Strategies (Initial Period {INITIAL_START_DATE} to {INITIAL_END_DATE}) - Sorted by {sort_name}:")
                print("📊 Plateau Score = Sharpe × (1 - Variance) | Lower Variance = More Stable Parameters | All Strategies Shown")
            else:
                print(f"\nTop {top_n} Strategies (Initial Period {INITIAL_START_DATE} to {INITIAL_END_DATE}):")
            columns_to_show = ['Strategy', 'window', 'threshold', 'trades', 'ar', 'sr', 'mdd', 'calmar']
            if 'plateau_score' in result_df_sorted.columns:
                columns_to_show.append('plateau_score')
            if 'variance' in result_df_sorted.columns:
                columns_to_show.append('variance')
            if TRANSFORMATION:
                columns_to_show.append('transformation_window')
            # Display table with reset index so row numbers match user selection
            display_df = result_df_sorted.head(top_n).reset_index(drop=True)
            print(display_df[columns_to_show])
            print(
                f"\nOptions:"
                f"\n  • Enter strategy number (0 to {top_n - 1}) to view PnL curve and walk-forward analysis"
                f"\n  • Enter 's' to change sorting criteria (Sharpe, Calmar, etc.)"
                f"\n  • Enter 'h' to view heatmap and plateau analysis again"
                f"\n  • Enter 'q' to quit"
            )
            print("Your choice:", end=" ")
            try:
                choice_input = input().strip()
                if choice_input.lower() == 'q':
                    print("👋 Exiting strategy analysis...")
                    break
                elif choice_input.lower() == 'h':
                    # Display heatmap and plateau analysis again
                    print(f"\n🔄 Displaying heatmap and plateau analysis again...\n")
                    print("=" * 60)
                    
                    # Show heatmap data again
                    print(f"Sharpe Ratio Heatmap Data ({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - "
                          f"Mode: {MODE} - Timeframe: {TIMEFRAME} - Initial Period):")
                    print(data_table)
                    
                    # Plot heatmap again
                    title = (
                        f'Initial Backtest Sharpe Ratio - {CURRENT_ASSET}, {TIMEFRAME}, {TRADE_STYLE} {STRATEGY_TYPE}, '
                        f'{FACTOR_ENDPOINT}, Mode: {MODE}, Net of Fees'
                    )
                    plot_heatmap(data_table, title, TIMEFRAME, 'heatmap.png', offset=timeframe_offset)
                    
                    # Show plateau analysis again if available
                    if ENABLE_PLATEAU_DETECTION and 'plateau_results' in locals() and plateau_results and plateau_results['plateaus']:
                        print(f"\n🔍 PLATEAU ANALYSIS SUMMARY:")
                        print("=" * 60)
                        print(plateau_results['recommendation'])
                        
                        # Display plateau visualization again if available
                        if plateau_results.get('num_plateaus', 0) > 0:
                            try:
                                from .backtest_plateau_single_mode import SingleModePlateauDetector
                                detector = SingleModePlateauDetector(
                                    sharpe_threshold=PLATEAU_SHARPE_THRESHOLD,
                                    stability_threshold=PLATEAU_STABILITY_THRESHOLD,
                                    stability_windows=PLATEAU_STABILITY_WINDOWS,
                                    window_weights=PLATEAU_WINDOW_WEIGHTS
                                )
                                detector._visualize_plateau_results(plateau_results, CURRENT_ASSET, {
                                    'ASSET': CURRENT_ASSET,
                                    'STRATEGY_TYPE': STRATEGY_TYPE,
                                    'TRADE_STYLE': TRADE_STYLE,
                                    'MODE': MODE,
                                    'TIMEFRAME': TIMEFRAME,
                                    'TRANSFORMATION': TRANSFORMATION,
                                    'TRANSFORMATION_WINDOW_LIST': TRANSFORMATION_WINDOW_LIST
                                })
                                print(f"   Plateau visualization displayed successfully!")
                            except Exception as e:
                                print(f"   Could not display plateau visualization: {e}")
                    else:
                        print(f"\n❌ No plateau analysis available.")
                    
                    print("=" * 60)
                    continue
                
                elif choice_input.lower() == 's':
                    # Sorting options
                    print(f"\n🔄 Sorting Options:")
                    print("=" * 40)
                    print("1. Plateau Score (current)")
                    print("2. Sharpe Ratio (SR)")
                    print("3. Calmar Ratio")
                    print("4. Annual Return (AR)")
                    print("5. Maximum Drawdown (MDD)")
                    print("6. Number of Trades")
                    print("7. Variance (stability)")
                    print("=" * 40)
                    
                    try:
                        sort_choice = input("Enter sorting option (1-7): ").strip()
                        sort_choice = int(sort_choice)
                        
                        if sort_choice == 1:
                            result_df_sorted = result_df.sort_values('plateau_score', ascending=False, na_position='last')
                            sort_name = "Plateau Score"
                        elif sort_choice == 2:
                            result_df_sorted = result_df.sort_values('sr', ascending=False, na_position='last')
                            sort_name = "Sharpe Ratio"
                        elif sort_choice == 3:
                            result_df_sorted = result_df.sort_values('calmar', ascending=False, na_position='last')
                            sort_name = "Calmar Ratio"
                        elif sort_choice == 4:
                            result_df_sorted = result_df.sort_values('ar', ascending=False, na_position='last')
                            sort_name = "Annual Return"
                        elif sort_choice == 5:
                            result_df_sorted = result_df.sort_values('mdd', ascending=True, na_position='last')  # Lower MDD is better
                            sort_name = "Maximum Drawdown (ascending)"
                        elif sort_choice == 6:
                            result_df_sorted = result_df.sort_values('trades', ascending=False, na_position='last')
                            sort_name = "Number of Trades"
                        elif sort_choice == 7:
                            result_df_sorted = result_df.sort_values('variance', ascending=True, na_position='last')  # Lower variance is better
                            sort_name = "Variance (ascending)"
                        else:
                            print("❌ Invalid choice. Keeping current sorting.")
                            continue
                        
                        print(f"✅ Sorted by: {sort_name}")
                        top_n = min(50, len(result_df_sorted))
                        # Update the sort_name for the header display
                        if sort_choice == 1:
                            sort_name = "Plateau Score"
                        elif sort_choice == 2:
                            sort_name = "Sharpe Ratio"
                        elif sort_choice == 3:
                            sort_name = "Calmar Ratio"
                        elif sort_choice == 4:
                            sort_name = "Annual Return"
                        elif sort_choice == 5:
                            sort_name = "Maximum Drawdown (ascending)"
                        elif sort_choice == 6:
                            sort_name = "Number of Trades"
                        elif sort_choice == 7:
                            sort_name = "Variance (ascending)"
                        continue  # Go back to display the newly sorted table
                        
                    except (ValueError, IndexError) as e:
                        print(f"❌ Invalid input: {e}")
                        continue
                
                choice = int(choice_input)
                if not (0 <= choice < top_n):
                    raise ValueError(f"Choice must be between 0 and {top_n - 1}")
            except ValueError as e:
                print(f"Invalid choice: {e}")
                continue

            transformation_window = None
            if TRANSFORMATION:
                print(f"Available transformation windows: {TRANSFORMATION_WINDOW_LIST}")
                try:
                    trans_input = input("Enter transformation window (or press Enter to use default): ")
                    transformation_window = (int(trans_input) if trans_input else
                                            display_df.iloc[choice]['transformation_window'])
                    if transformation_window <= 0:
                        raise ValueError("Transformation window must be positive")
                except ValueError as e:
                    print(f"Invalid transformation window: {e}")
                    continue

            chosen_row = display_df.iloc[choice]
            window, threshold = chosen_row['window'], chosen_row['threshold']
            key = (
                f"{TRADE_STYLE}_{STRATEGY_TYPE}_{FACTOR_COLUMN}_{MODE}_{window:.1f}_{threshold:.1f}_{transformation_window}"
                if TRANSFORMATION else
                f"{TRADE_STYLE}_{STRATEGY_TYPE}_{FACTOR_COLUMN}_{MODE}_{window:.1f}_{threshold:.1f}"
            )
            initial_chosen_df = backtest_dfs[key]

            # Perform walk-forward and plotting
            perform_walk_forward_and_plot(
                mode_choice, choice, top_n, result_df_sorted, initial_chosen_df, walk_forward_df, combined_df_full,
                initial_multi_factor_df, walk_forward_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics,
                window, threshold, transformation_window, timeframe_offset=timeframe_offset, current_asset=CURRENT_ASSET
            )
            
            # Ask if user wants to view another strategy
            print(f"\n{'='*60}")
            continue_choice = input("Would you like to view another strategy? (y/n): ").strip().lower()
            if continue_choice != 'y':
                print("👋 Finished analyzing strategies.")
                break

    elif mode_choice == 2:
        try:
            window = int(input("Enter window size (e.g., 15): "))
            if window <= 0:
                raise ValueError("Window size must be positive")
            threshold = float(input("Enter threshold (e.g., 1.3): "))
            transformation_window = None
            if TRANSFORMATION:
                transformation_window = int(input("Enter transformation window (e.g., 7): "))
                if transformation_window <= 0:
                    raise ValueError("Transformation window must be positive")
            result, initial_chosen_df = backtesting(
                initial_df, window, threshold, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
                TRANSFORMATION, transformation_window, MAKER_FEE, TAKER_FEE, TRADE_SIZE, 0, MODE, TIMEFRAME,
                multi_factor=MULTI_FACTOR, multi_factor_df=initial_multi_factor_df,
                multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                position_mode=POSITION_MODE
            )
            print(f"\nSingle Backtest Results ({INITIAL_START_DATE} to {INITIAL_END_DATE}):")
            print(f"Window: {result['window']}, Threshold: {result['threshold']}", end='')
            if TRANSFORMATION:
                print(f", Transformation Window: {result['transformation_window']}")
            else:
                print()
            print(f"Number of Trades: {result['trades']}")
            print(f"Annualized Return (AR, net): {result['ar']:.3f}")
            print(f"Sharpe Ratio (SR, net): {result['sr']:.3f}")
            print(f"Maximum Drawdown (MDD): {result['mdd']:.3f}")
            print(f"Calmar Ratio (net): {result['calmar']:.3f}")
        except Exception as e:
            print(f"Error in mode 2 backtest: {e}")
            exit()

        # Perform walk-forward and plotting
        perform_walk_forward_and_plot(
            mode_choice, None, None, None, initial_chosen_df, walk_forward_df, combined_df_full,
            initial_multi_factor_df, walk_forward_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics,
            window, threshold, transformation_window, timeframe_offset=timeframe_offset, current_asset=CURRENT_ASSET
        )

    elif mode_choice == 3:
        try:
            window_long = int(input("Enter long window size (e.g., 130): "))
            if window_long <= 0:
                raise ValueError("Long window size must be positive")
            threshold_long = float(input("Enter long threshold (e.g., -0.2): "))
            window_short = int(input("Enter short window size (e.g., 57): "))
            if window_short <= 0:
                raise ValueError("Short window size must be positive")
            threshold_short = float(input("Enter short threshold (e.g., 1.1): "))
            transformation_window = None
            if TRANSFORMATION:
                transformation_window = int(input("Enter transformation window (e.g., 7): "))
                if transformation_window <= 0:
                    raise ValueError("Transformation window must be positive")
            result, initial_chosen_df = backtesting(
                initial_df, window_long, threshold_long, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
                TRANSFORMATION, transformation_window, MAKER_FEE, TAKER_FEE, TRADE_SIZE, 0, MODE, TIMEFRAME,
                window_short=window_short, threshold_short=threshold_short,
                multi_factor=MULTI_FACTOR, multi_factor_df=initial_multi_factor_df,
                multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                position_mode=POSITION_MODE
            )
            print(f"\nCombined Long/Short Backtest Results ({INITIAL_START_DATE} to {INITIAL_END_DATE}):")
            print(f"Long Window: {window_long}, Long Threshold: {threshold_long}")
            print(f"Short Window: {window_short}, Short Threshold: {threshold_short}")
            if TRANSFORMATION:
                print(f"Transformation Window: {transformation_window}")
            print(f"Number of Trades: {result['trades']}")
            print(f"Annualized Return (AR, net): {result['ar']:.3f}")
            print(f"Sharpe Ratio (SR, net): {result['sr']:.3f}")
            print(f"Maximum Drawdown (MDD): {result['mdd']:.3f}")
            print(f"Calmar Ratio (net): {result['calmar']:.3f}")
        except Exception as e:
            print(f"Error in mode 3 backtest: {e}")
            exit()

        # Perform walk-forward and plotting
        perform_walk_forward_and_plot(
            mode_choice, None, None, None, initial_chosen_df, walk_forward_df, combined_df_full,
            initial_multi_factor_df, walk_forward_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics,
            window_long, threshold_long, transformation_window, window_short, threshold_short, timeframe_offset=timeframe_offset, current_asset=CURRENT_ASSET
        )

    elif mode_choice == 4:
        # Prepare configuration dictionary
        config = {
            'FACTOR_ENDPOINT': FACTOR_ENDPOINT,
            'FACTOR_COLUMN': FACTOR_COLUMN,
            'STRATEGY_TYPE': STRATEGY_TYPE,
            'TRADE_STYLE': TRADE_STYLE,
            'TRANSFORMATION': TRANSFORMATION,
            'TRANSFORMATION_WINDOW': TRANSFORMATION_WINDOW,
            'MODE': MODE,
            'TIMEFRAME': TIMEFRAME,
            'MULTI_FACTOR': MULTI_FACTOR,
            'MULTI_FACTOR_COLUMN_B': MULTI_FACTOR_COLUMN_B,
            'MULTI_FACTOR_CALC_TYPE': MULTI_FACTOR_CALC_TYPE,
            'INITIAL_START_DATE': INITIAL_START_DATE,
            'INITIAL_END_DATE': INITIAL_END_DATE,
            'WALK_FORWARD_START_DATE': WALK_FORWARD_START_DATE,
            'WALK_FORWARD_END_DATE': WALK_FORWARD_END_DATE,
            'MAKER_FEE': MAKER_FEE,
            'TAKER_FEE': TAKER_FEE,
            'TRADE_SIZE': TRADE_SIZE,
            'POSITION_MODE': POSITION_MODE
        }
        # Call Equity Curve Trading module
        perform_equity_curve_trading(
            initial_df, walk_forward_df, combined_df_full, initial_multi_factor_df,
            walk_forward_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics, config
        )

    elif mode_choice == 5:
        print("\n🔥 MULTI-TIMEFRAME SHARPE HEATMAP ANALYSIS")
        print("=" * 60)
        print("This mode will test ALL timeframes and offsets to find the best combinations!")
        print("It uses multiprocessing for speed and shows a comprehensive heatmap.")
        print("=" * 60)
        
        # Ask for fast mode option
        try:
            fast_choice = input("\nChoose analysis mode:\n1: Full analysis (accurate but slower)\n2: Fast analysis (quick screening)\nEnter choice (1 or 2): ").strip()
            if fast_choice not in ['1', '2']:
                raise ValueError("Choice must be 1 or 2")
            fast_mode = (fast_choice == '2')
        except ValueError as e:
            print(f"Invalid choice: {e}. Using full analysis.")
            fast_mode = False
        
        if fast_mode:
            print("\n⚡ Running in FAST MODE")
            print("   - Reduced parameter space for quick screening")
            print("   - Use this to identify promising timeframe/offset combinations")
        else:
            print("\n🔧 Running in FULL MODE")
            print("   - Complete parameter optimization for maximum accuracy")
            print("   - This may take longer but gives the most reliable results")
        
        print(f"\n🚀 Starting multi-timeframe analysis...")
        
        # Create configuration for multi-timeframe analysis
        config = {
            'FACTOR_ENDPOINT': FACTOR_ENDPOINT,
            'ASSET': ASSET,
            'TRADING_ASSET': TRADING_ASSET,
            'FACTOR_COLUMN': FACTOR_COLUMN,
            'INITIAL_START_DATE': INITIAL_START_DATE,
            'INITIAL_END_DATE': INITIAL_END_DATE,
            'WALK_FORWARD_START_DATE': WALK_FORWARD_START_DATE,
            'WALK_FORWARD_END_DATE': WALK_FORWARD_END_DATE,
            'ENABLE_DELAY': ENABLE_DELAY,
            'DELAY_TIME': DELAY_TIME,
            'FORCE_RESAMPLE_24H': FORCE_RESAMPLE_24H,
            'STRATEGY_TYPE': STRATEGY_TYPE,
            'TRADE_STYLE': TRADE_STYLE,
            'TRANSFORMATION': TRANSFORMATION,
            'MODE': MODE,
            'MAKER_FEE': MAKER_FEE,
            'TAKER_FEE': TAKER_FEE,
            'TRADE_SIZE': TRADE_SIZE,
            'WINDOW_LIST': WINDOW_LIST[::3] if fast_mode else WINDOW_LIST,  # Every 3rd for speed if fast mode
            'THRESHOLD_LIST': THRESHOLD_LIST[::2] if fast_mode else THRESHOLD_LIST  # Every 2nd for speed if fast mode
        }
        
        # Convert numpy arrays to Python lists for multiprocessing compatibility
        if hasattr(config['WINDOW_LIST'], 'tolist'):
            config['WINDOW_LIST'] = config['WINDOW_LIST'].tolist()
        else:
            config['WINDOW_LIST'] = list(config['WINDOW_LIST'])
            
        if hasattr(config['THRESHOLD_LIST'], 'tolist'):
            config['THRESHOLD_LIST'] = config['THRESHOLD_LIST'].tolist()
        else:
            config['THRESHOLD_LIST'] = list(config['THRESHOLD_LIST'])
        
        # Run the simple sharpe heatmap analysis with the config
        try:
            results_df = simple_sharpe_heatmap.main_with_config(fast_mode=fast_mode, config=config)
            if results_df is not None and len(results_df) > 0:
                print(f"\n✅ Multi-timeframe analysis completed successfully!")
                print(f"   Found {len(results_df)} valid timeframe/offset combinations")
                print(f"   Best combination: {results_df.loc[results_df['sharpe_ratio'].idxmax()]['timeframe']} offset {results_df.loc[results_df['sharpe_ratio'].idxmax()]['offset']}h")
                print(f"   Best Sharpe ratio: {results_df['sharpe_ratio'].max():.4f}")
            else:
                print("❌ No valid results from multi-timeframe analysis")
        except Exception as e:
            print(f"❌ Error during multi-timeframe analysis: {e}")
    
    elif mode_choice == 6:
        # Multi-Asset Full Optimization & Comparison
        from .backtest_multi_asset_optimization import run_multi_asset_optimization_comparison
        
        print("🔥 MULTI-ASSET FULL OPTIMIZATION & COMPARISON MODE")
        print("=" * 60)
        print("This mode will:")
        print("1. Run full optimization for all assets in parallel")
        print("2. Display combined results table with all assets")
        print("3. Show all heatmaps side by side")
        print("4. Allow you to select strategies from each asset")
        print("5. Create combined PnL curve for comparison")
        print("=" * 60)
        
        # Get asset list
        print(f"Available assets: {MULTI_ASSET_LIST}")
        try:
            asset_input = input("Enter assets to analyze (comma-separated, or press Enter for all): ").strip()
            if asset_input:
                selected_assets = [asset.strip().upper() for asset in asset_input.split(',')]
                # Validate assets
                invalid_assets = [asset for asset in selected_assets if asset not in MULTI_ASSET_LIST]
                if invalid_assets:
                    print(f"❌ Invalid assets: {invalid_assets}")
                    print(f"Available assets: {MULTI_ASSET_LIST}")
                    exit()
            else:
                selected_assets = MULTI_ASSET_LIST.copy()
        except Exception as e:
            print(f"Error in asset selection: {e}")
            exit()
        
        print(f"\n🎯 Running full optimization for {len(selected_assets)} assets: {', '.join(selected_assets)}")
        
        # Prepare configuration for multi-asset optimization (with same features as single-asset mode)
        config = {
            'WINDOW_LIST': WINDOW_LIST,
            'THRESHOLD_LIST': THRESHOLD_LIST,
            'TRANSFORMATION_WINDOW_LIST': TRANSFORMATION_WINDOW_LIST,
            'FACTOR_COLUMN': FACTOR_COLUMN,
            'STRATEGY_TYPE': STRATEGY_TYPE,
            'TRADE_STYLE': TRADE_STYLE,
            'TRANSFORMATION': TRANSFORMATION,
            'MODE': MODE,
            'MULTI_FACTOR': MULTI_FACTOR,
            'MULTI_FACTOR_ENDPOINT_B': MULTI_FACTOR_ENDPOINT_B,
            'MULTI_FACTOR_COLUMN_B': MULTI_FACTOR_COLUMN_B,
            'MULTI_FACTOR_CALC_TYPE': MULTI_FACTOR_CALC_TYPE,
            'MAKER_FEE': MAKER_FEE,
            'TAKER_FEE': TAKER_FEE,
            'TRADE_SIZE': TRADE_SIZE,
            'POSITION_MODE': POSITION_MODE,
            'TIMEFRAME': TIMEFRAME,
            'FACTOR_ENDPOINT': FACTOR_ENDPOINT,
            'INITIAL_START_DATE': INITIAL_START_DATE,
            'INITIAL_END_DATE': INITIAL_END_DATE,
            'WALK_FORWARD_START_DATE': WALK_FORWARD_START_DATE,
            'WALK_FORWARD_END_DATE': WALK_FORWARD_END_DATE,
            'timeframe_offset': timeframe_offset,
            # Add features that were missing in multi-asset mode
            'ENABLE_DELAY': ENABLE_DELAY,
            'DELAY_TIME': DELAY_TIME,
            'FORCE_RESAMPLE_24H': FORCE_RESAMPLE_24H,
            'TRANSFORMATION_WINDOW': TRANSFORMATION_WINDOW
        }
        
        # Run multi-asset optimization comparison
        run_multi_asset_optimization_comparison(
            selected_assets, initial_df, walk_forward_df, combined_df_full,
            initial_multi_factor_df, walk_forward_multi_factor_df, combined_multi_factor_df,
            initial_bnh_metrics, walk_forward_bnh_metrics, config
        )
    
    elif mode_choice == 7:
        # Cache Management Mode
        print("🗑️ CACHE MANAGEMENT MODE")
        print("=" * 50)
        print("Manage optimization and walk-forward caches")
        print("=" * 50)
        
        # Import cache management functions
        try:
            from .backtest_multi_asset_optimization import run_single_asset_optimization
        except ImportError:
            print("❌ Could not import cache management functions")
            return
        
        # Show cache management menu
        print("\nCache Management Options:")
        print("1: Show cache status")
        print("2: Clear optimization cache")
        print("3: Clear all caches")
        print("4: Return to main menu")
        
        try:
            cache_choice = int(input("Enter choice (1, 2, 3, or 4): "))
            
            if cache_choice == 1:
                # Show cache status
                print("\n📊 CACHE STATUS:")
                
                # Check optimization cache
                if hasattr(run_single_asset_optimization, 'opt_cache'):
                    opt_cache = run_single_asset_optimization.opt_cache
                    print(f"   Optimization cache: {len(opt_cache)} entries")
                    if opt_cache:
                        print("   Cached entries:")
                        for i, key in enumerate(list(opt_cache.keys())[:5]):  # Show first 5
                            print(f"     {i+1}. {key}")
                        if len(opt_cache) > 5:
                            print(f"     ... and {len(opt_cache) - 5} more")
                else:
                    print("   Optimization cache: Not initialized")
                
                print("\n💡 Tip: Cache persists until you restart Python session")
                
            elif cache_choice == 2:
                # Clear optimization cache
                if hasattr(run_single_asset_optimization, 'opt_cache'):
                    cache_size = len(run_single_asset_optimization.opt_cache)
                    run_single_asset_optimization.opt_cache.clear()
                    print(f"✅ Cleared optimization cache ({cache_size} entries)")
                else:
                    print("ℹ️ No optimization cache to clear")
                    
            elif cache_choice == 3:
                # Clear all caches
                cleared = []
                
                # Clear optimization cache
                if hasattr(run_single_asset_optimization, 'opt_cache'):
                    cache_size = len(run_single_asset_optimization.opt_cache)
                    run_single_asset_optimization.opt_cache.clear()
                    cleared.append(f"Optimization cache ({cache_size} entries)")
                
                if cleared:
                    print(f"✅ Cleared: {', '.join(cleared)}")
                else:
                    print("ℹ️ No caches found to clear")
                    
            elif cache_choice == 4:
                print("↩️ Returning to main menu...")
                return  # Return to main menu
                
            else:
                print("❌ Invalid choice")
                
        except ValueError:
            print("❌ Invalid input. Please enter a number.")
        
        print("\n" + "="*50)
        print("Cache management completed!")
    
    elif mode_choice == 8:
        # Load Saved Multi-Asset Results Mode
        print("📂 LOAD SAVED MULTI-ASSET RESULTS MODE")
        print("=" * 60)
        print("Resume previous multi-asset optimization sessions")
        print("=" * 60)
        
        # Import storage functions
        try:
            from .backtest_multi_asset_storage import show_saved_results_menu, load_multi_asset_results
            from .backtest_multi_asset_optimization import create_combined_pnl_comparison
        except ImportError as e:
            print(f"❌ Could not import storage functions: {e}")
            return
        
        # Show saved results menu
        session_path = show_saved_results_menu()
        
        if session_path:
            try:
                # Load the saved results
                all_results, data_dict, config, metadata, selected_strategies = load_multi_asset_results(session_path)
                
                if not all_results:
                    print("❌ No results loaded")
                    return
                
                print("\n🎯 LOADED SESSION MENU")
                print("=" * 40)
                print("1: View combined results table")
                print("2: View individual asset heatmaps")
                print("3: Interactive asset details (view strategies 0-49)")
                print("4: Select strategies and create PnL comparison")
                print("5: Generate web gallery")
                if selected_strategies:
                    print("6: View saved strategy comparison")
                print("Q: Quit")
                
                while True:
                    choice = input(f"\nEnter choice: ").strip().upper()
                    
                    if choice == '1':
                        # Show combined results table
                        from .backtest_multi_asset_core import display_combined_results_table
                        display_combined_results_table(all_results, config)
                    
                    elif choice == '2':
                        # Show heatmaps for individual assets (simple view)
                        print("\n📊 SELECT ASSET FOR HEATMAP:")
                        assets = list(all_results.keys())
                        for i, asset in enumerate(assets):
                            print(f"{i+1}: {asset}")
                        
                        try:
                            asset_choice = int(input(f"Enter asset number (1-{len(assets)}): ")) - 1
                            if 0 <= asset_choice < len(assets):
                                selected_asset = assets[asset_choice]
                                results_df = all_results[selected_asset]['results']
                                
                                # Create and plot heatmap
                                data_table = results_df.pivot(index='window', columns='threshold', values='sr')
                                title = f'Sharpe Ratio Heatmap - {selected_asset} (Loaded Session)'
                                plot_heatmap(data_table, title, config.get('TIMEFRAME', '24h'), 
                                           f'loaded_heatmap_{selected_asset}.png')
                                print(f"✅ Heatmap displayed for {selected_asset}")
                            else:
                                print("❌ Invalid asset number")
                        except ValueError:
                            print("❌ Invalid input")
                    
                    elif choice == '3':
                        # Full interactive asset details (view strategies 0-49)
                        print("\n📊 INTERACTIVE ASSET DETAILS")
                        print("=" * 50)
                        
                        # Use the full asset detail view that includes strategy selection
                        from .backtest_multi_asset_optimization import _view_individual_asset_details
                        _view_individual_asset_details(all_results, config, data_dict)
                    
                    elif choice == '4':
                        # Strategy selection and PnL comparison
                        print("\n🎯 INTERACTIVE STRATEGY SELECTION")
                        print("=" * 50)
                        
                        # Use the existing interactive strategy selection
                        from .backtest_multi_asset_optimization import interactive_strategy_selection
                        # Note: We need some placeholder DataFrames for walk-forward (they won't be used in loaded mode)
                        placeholder_df = pd.DataFrame()
                        
                        interactive_strategy_selection(
                            all_results, placeholder_df, placeholder_df, placeholder_df,
                            {}, {}, config, data_dict
                        )
                    
                    elif choice == '5':
                        # Generate web gallery
                        print("\n🌐 GENERATING WEB GALLERY...")
                        from .backtest_multi_asset_optimization import _generate_all_heatmaps_html
                        _generate_all_heatmaps_html(all_results, config, list(all_results.keys()))
                    
                    elif choice == '6' and selected_strategies:
                        # View saved strategy comparison
                        print("\n📈 SAVED STRATEGY COMPARISON")
                        print("=" * 40)
                        for asset, strategy_info in selected_strategies.items():
                            print(f"{asset}: Strategy {strategy_info['index']} "
                                  f"(Window: {strategy_info['window']}, Threshold: {strategy_info['threshold']}, "
                                  f"SR: {strategy_info['sr']:.3f})")
                        
                        # Recreate the PnL comparison with saved strategies
                        print("\n📈 Recreating PnL comparison...")
                        # This would need to be implemented to recreate the saved strategy comparison
                        
                    elif choice.upper() == 'Q':
                        print("👋 Exiting loaded session")
                        break
                    
                    else:
                        print("❌ Invalid choice")
                        
            except Exception as e:
                print(f"❌ Error loading session: {e}")
        else:
            print("👋 No session selected")