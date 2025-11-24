import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from .backtest_core import backtesting
from .backtest_heatmap import plot_heatmap
from .backtest_timeframe_resampler import calculate_periods_per_year

def perform_walk_forward_and_plot(mode_choice, choice, top_n, result_df, initial_chosen_df, walk_forward_df,
                                 combined_df_full, initial_multi_factor_df, walk_forward_multi_factor_df,
                                 initial_bnh_metrics, walk_forward_bnh_metrics, window, threshold,
                                 transformation_window, window_short=None, threshold_short=None, timeframe_offset=0, current_asset=None):
    """Perform walk-forward backtesting and plot results."""
    from .backtest_main import (
    ASSET, STRATEGY_TYPE, TRADE_STYLE, TRANSFORMATION, MODE, TIMEFRAME, FACTOR_ENDPOINT,
    FACTOR_COLUMN, MULTI_FACTOR, MULTI_FACTOR_COLUMN_B, MULTI_FACTOR_CALC_TYPE,
    MAKER_FEE, TAKER_FEE, TRADE_SIZE, WINDOW_LIST, THRESHOLD_LIST, TRANSFORMATION_WINDOW_LIST, POSITION_MODE,
    INITIAL_END_DATE, WALK_FORWARD_START_DATE, WALK_FORWARD_END_DATE
 )
    
    # Use current_asset if provided (for multi-asset mode), otherwise use global ASSET
    CURRENT_ASSET = current_asset if current_asset is not None else ASSET

    try:
        # Prepare walk-forward DataFrame
        walk_forward_df_fresh = walk_forward_df.copy()
        walk_forward_df_fresh[FACTOR_COLUMN] = walk_forward_df_fresh[FACTOR_COLUMN].ffill().bfill()
        walk_forward_df_fresh['chg'] = walk_forward_df_fresh['price'].pct_change().fillna(0)

        initial_end_cumu = initial_chosen_df['cumu'].iloc[-1] if not initial_chosen_df.empty else 0
        
        # Convert window to integer to avoid min_periods error
        window_int = int(window)
        
        walk_forward_result, walk_forward_df = backtesting(
            walk_forward_df_fresh, window_int, threshold, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
            TRANSFORMATION, transformation_window, MAKER_FEE, TAKER_FEE, TRADE_SIZE, initial_end_cumu,
            MODE, TIMEFRAME, window_short=window_short, threshold_short=threshold_short,
            multi_factor=MULTI_FACTOR, multi_factor_df=walk_forward_multi_factor_df,
            multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
            position_mode=POSITION_MODE
        )

        # Combine initial and walk-forward results
        combined_pnl = pd.concat([initial_chosen_df[['cumu']], walk_forward_df[['cumu']]])
        combined_df = pd.concat([initial_chosen_df, walk_forward_df]).join(combined_df_full['btc_pnl'], how='left')
        if combined_df.empty or 'cumu' not in combined_df.columns or 'pos' not in combined_df.columns:
            raise ValueError("Combined DataFrame is empty or missing required columns")

        # Calculate initial period metrics
        initial_df = combined_df.loc[pd.to_datetime(combined_df.index) <= pd.to_datetime(INITIAL_END_DATE)]
        calc_df = initial_df.dropna()
        periods_per_year = calculate_periods_per_year(TIMEFRAME)
        initial_ar = round(calc_df['net_pnl'].mean() * periods_per_year, 3) if len(calc_df) > 0 else np.nan
        initial_sr = round(calc_df['net_pnl'].mean() / calc_df['net_pnl'].std() * np.sqrt(periods_per_year), 3) if len(
            calc_df) > 0 and calc_df['net_pnl'].std() > 0 else np.nan
        initial_mdd = (calc_df['cumu'].cummax() - calc_df['cumu']).max() if len(calc_df) > 0 else np.nan
        initial_calmar = round(initial_ar / abs(initial_mdd), 3) if initial_mdd != 0 and not np.isnan(initial_ar) and not np.isnan(initial_mdd) else np.nan
        initial_num_trades = calc_df['trade'].sum()

        # Calculate position statistics for initial period
        initial_total = len(initial_df)
        initial_long = len(initial_df[initial_df['pos'] == 1])
        initial_short = len(initial_df[initial_df['pos'] == -1])
        initial_neutral = len(initial_df[initial_df['pos'] == 0])
        initial_long_pct = (initial_long / initial_total * 100) if initial_total > 0 else 0
        initial_short_pct = (initial_short / initial_total * 100) if initial_total > 0 else 0
        initial_neutral_pct = (initial_neutral / initial_total * 100) if initial_total > 0 else 0

        # Calculate position statistics for walk-forward period
        walk_forward_df = combined_df.loc[pd.to_datetime(combined_df.index) > pd.to_datetime(INITIAL_END_DATE)]
        wf_total = len(walk_forward_df)
        wf_long = len(walk_forward_df[walk_forward_df['pos'] == 1])
        wf_short = len(walk_forward_df[walk_forward_df['pos'] == -1])
        wf_neutral = len(walk_forward_df[walk_forward_df['pos'] == 0])
        wf_long_pct = (wf_long / wf_total * 100) if wf_total > 0 else 0
        wf_short_pct = (wf_short / wf_total * 100) if wf_total > 0 else 0
        wf_neutral_pct = (wf_neutral / wf_total * 100) if wf_total > 0 else 0

        # Position statistics text
        pos_stats = (
            f"Position Statistics:\n"
            f"Initial: Total={initial_total}, "
            f"Long={initial_long}({initial_long_pct:.1f}%), "
            f"Short={initial_short}({initial_short_pct:.1f}%), "
            f"Neutral={initial_neutral}({initial_neutral_pct:.1f}%)\n"
            f"Walk-Forward: Total={wf_total}, "
            f"Long={wf_long}({wf_long_pct:.1f}%), "
            f"Short={wf_short}({wf_short_pct:.1f}%), "
            f"Neutral={wf_neutral}({wf_neutral_pct:.1f}%)"
        )

        # Plot PnL curve
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), height_ratios=[3, 1], sharex=True)
        title = (
            f"{FACTOR_ENDPOINT} {FACTOR_COLUMN} PnL Curve: {MODE} {TRADE_STYLE} {STRATEGY_TYPE}, "
            f"Window={window}, Threshold={threshold}"
            if mode_choice in [1, 2] else
            f"{FACTOR_ENDPOINT} {FACTOR_COLUMN} PnL Curve: {MODE} {TRADE_STYLE} {STRATEGY_TYPE} Long/Short, "
            f"Long W={window}, T={threshold}, Short W={window_short}, T={threshold_short}")
        if TRANSFORMATION:
            title += f", Trans={TRANSFORMATION}, Trans Window={transformation_window}"
        if MULTI_FACTOR == 'on':
            title += f", Multi-Factor={MULTI_FACTOR_COLUMN_B} ({MULTI_FACTOR_CALC_TYPE})"
        
        ax1.set_title(title)

        initial_bnh_ar, initial_bnh_sr, initial_bnh_mdd, initial_bnh_trades = initial_bnh_metrics
        walk_forward_bnh_ar, walk_forward_bnh_sr, walk_forward_bnh_mdd, walk_forward_bnh_trades = walk_forward_bnh_metrics

        initial_strategy_label = (
            f"Initial AR: {initial_ar:.3f}, SR: {initial_sr:.3f}, "
            f"CR: {initial_calmar:.3f}, MDD: {initial_mdd:.3f}, Trades: {initial_num_trades}"
        )
        walk_forward_strategy_label = (
            f"Walk-Forward AR: {walk_forward_result['ar']:.3f}, SR: {walk_forward_result['sr']:.3f}, "
            f"CR: {walk_forward_result['calmar']:.3f}, MDD: {walk_forward_result['mdd']:.3f}, "
            f"Trades: {walk_forward_result['trades']}"
        )
        ax1.plot(combined_df.index, combined_df['cumu'],
                 label=f"Strategy PnL ({initial_strategy_label})\n{' ':>10}({walk_forward_strategy_label})",
                 color='blue')

        initial_bnh_label = (
            f"Initial AR: {initial_bnh_ar:.3f}, SR: {initial_bnh_sr:.3f}, MDD: {initial_bnh_mdd:.3f}, "
            f"Trades: {initial_bnh_trades}"
        )
        walk_forward_bnh_label = (
            f"Walk-Forward AR: {walk_forward_bnh_ar:.3f}, SR: {walk_forward_bnh_sr:.3f}, "
            f"MDD: {walk_forward_bnh_mdd:.3f}, Trades: {walk_forward_bnh_trades}"
        )
        ax1.plot(combined_df.index, combined_df['btc_pnl'],
                 label=f"{CURRENT_ASSET} BNH PnL ({initial_bnh_label})\n{' ':>10}({walk_forward_bnh_label})",
                 color='red')
        ax1.axvline(x=pd.to_datetime(INITIAL_END_DATE), color='gray', linestyle='--', label='Walk-Forward Start')
        ax1.set_ylabel('Cumulative Return')
        ax1.legend()
        ax1.grid(True)

        # Add position statistics text box
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.3)
        ax1.text(0.98, 0.02, pos_stats, transform=ax1.transAxes, fontsize=8,
                verticalalignment='bottom', horizontalalignment='right',
                bbox=props)

        ax2.step(combined_df.index, combined_df['pos'], where='post', color='green',
                 label='Position (1=Long, -1=Short, 0=Neutral)')
        ax2.set_ylim(-1.5, 1.5)
        ax2.set_ylabel('Position')
        ax2.set_xlabel('Date')
        ax2.legend()
        ax2.grid(True)

        plt.tight_layout()
        try:
            plt.show()
        except Exception as e:
            print(f"Error displaying plot: {e}")
            plt.savefig(f'pnl_curve_mode_{mode_choice}.png')
            print(f"Plot saved as pnl_curve_mode_{mode_choice}.png")
        plt.close()

        # Walk-forward optimization for mode 1
        if mode_choice == 1:
            walk_forward_result_list = []
            try:
                if TRANSFORMATION:
                    for trans_win in TRANSFORMATION_WINDOW_LIST:
                        for window in WINDOW_LIST:
                            for threshold in THRESHOLD_LIST:
                                result, _ = backtesting(
                                    walk_forward_df_fresh, window, threshold, FACTOR_COLUMN, STRATEGY_TYPE,
                                    TRADE_STYLE, TRANSFORMATION, trans_win, MAKER_FEE, TAKER_FEE, TRADE_SIZE,
                                    initial_end_cumu, MODE, TIMEFRAME, multi_factor=MULTI_FACTOR,
                                    multi_factor_df=walk_forward_multi_factor_df,
                                    multi_factor_column=MULTI_FACTOR_COLUMN_B,
                                    multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                                    position_mode=POSITION_MODE
                                )
                                walk_forward_result_list.append(result)
                else:
                    for window in WINDOW_LIST:
                        for threshold in THRESHOLD_LIST:
                            result, _ = backtesting(
                                walk_forward_df_fresh, window, threshold, FACTOR_COLUMN, STRATEGY_TYPE,
                                TRADE_STYLE, TRANSFORMATION, None, MAKER_FEE, TAKER_FEE, TRADE_SIZE,
                                initial_end_cumu, MODE, TIMEFRAME, multi_factor=MULTI_FACTOR,
                                multi_factor_df=walk_forward_multi_factor_df,
                                multi_factor_column=MULTI_FACTOR_COLUMN_B,
                                multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
                                position_mode=POSITION_MODE
                            )
                            walk_forward_result_list.append(result)
            except Exception as e:
                print(f"Error during mode 1 walk-forward backtesting: {e}")
                exit()

            walk_forward_result_df = pd.DataFrame(walk_forward_result_list)
            walk_forward_result_df['Strategy'] = (
                walk_forward_result_df['trade_style'] + " " + walk_forward_result_df['strategy_type'] + " (" +
                walk_forward_result_df['factor'] + " - " + MODE + ")"
            )
            if TRANSFORMATION:
                columns_to_show = ['Strategy', 'window', 'threshold', 'transformation_window', 'trades', 'ar', 'sr',
                                  'mdd', 'calmar']
                for trans_win in TRANSFORMATION_WINDOW_LIST:
                    trans_df = walk_forward_result_df[walk_forward_result_df['transformation_window'] == trans_win]
                    trans_df = trans_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
                    top_n_trans = min(40, len(trans_df))
                    print(
                        f"\nTop {top_n_trans} Walk-Forward Strategies for Transformation Window {trans_win} "
                        f"({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - Mode: {MODE} - "
                        f"Timeframe: {TIMEFRAME} - Walk-Forward Period {WALK_FORWARD_START_DATE} to "
                        f"{WALK_FORWARD_END_DATE}):"
                    )
                    print(trans_df.head(top_n_trans)[columns_to_show])
            walk_forward_result_df = walk_forward_result_df.sort_values(by='sr', ascending=False).reset_index(drop=True)
            print(
                f"\nAll Walk-Forward Ranked Strategies ({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - "
                f"Mode: {MODE} - Timeframe: {TIMEFRAME} - Walk-Forward Period {WALK_FORWARD_START_DATE} to "
                f"{WALK_FORWARD_END_DATE}):"
            )
            print(f"📊 Your selected strategy: Window={window}, Threshold={threshold}")
            print("   (Look for these values in the results below to see how your strategy performed)")
            print(walk_forward_result_df.head(10))

            if TRANSFORMATION:
                for trans_win in TRANSFORMATION_WINDOW_LIST:
                    data_table = walk_forward_result_df[
                        walk_forward_result_df['transformation_window'] == trans_win
                    ].pivot(index='window', columns='threshold', values='sr')
                    print(
                        f"\nSharpe Ratio Heatmap Data (Transformation Window: {trans_win}, {TRADE_STYLE} "
                        f"{STRATEGY_TYPE} with {FACTOR_COLUMN} - Mode: {MODE} - Timeframe: {TIMEFRAME} - "
                        f"Walk-Forward Period {WALK_FORWARD_START_DATE} to {WALK_FORWARD_END_DATE}):"
                    )
                    print(data_table)
                    title = (
                        f'Walk-Forward Sharpe Ratio (Trans Window: {trans_win}) - {CURRENT_ASSET}, {TIMEFRAME}, '
                        f'{TRADE_STYLE} {STRATEGY_TYPE}, {FACTOR_ENDPOINT}, Mode: {MODE}, Net of Fees'
                    )
                    plot_heatmap(data_table, title, TIMEFRAME, f'walk_forward_heatmap_trans_{trans_win}.png', offset=timeframe_offset)
            else:
                data_table = walk_forward_result_df.pivot(index='window', columns='threshold', values='sr')
                print(
                    f"\nSharpe Ratio Heatmap Data ({TRADE_STYLE} {STRATEGY_TYPE} with {FACTOR_COLUMN} - "
                    f"Mode: {MODE} - Timeframe: {TIMEFRAME} - Walk-Forward Period {WALK_FORWARD_START_DATE} to "
                    f"{WALK_FORWARD_END_DATE}):"
                )
                print(data_table)
                title = (
                    f'Walk-Forward Sharpe Ratio - {CURRENT_ASSET}, {TIMEFRAME}, {TRADE_STYLE} {STRATEGY_TYPE}, '
                    f'{FACTOR_ENDPOINT}, Mode: {MODE}, Net of Fees'
                )
                plot_heatmap(data_table, title, TIMEFRAME, 'walk_forward_heatmap.png', offset=timeframe_offset)

        # Print walk-forward results
        print(f"\nWalk-Forward Results ({WALK_FORWARD_START_DATE} to {WALK_FORWARD_END_DATE}):")
        print(f"Number of Trades: {walk_forward_result['trades']}")
        print(f"Annualized Return (AR, net): {walk_forward_result['ar']:.3f}")
        print(f"Sharpe Ratio (SR, net): {walk_forward_result['sr']:.3f}")
        print(f"Maximum Drawdown (MDD): {walk_forward_result['mdd']:.3f}")
        print(f"Calmar Ratio (net): {walk_forward_result['calmar']:.3f}")
        print(f"\n{CURRENT_ASSET} BNH Walk-Forward Results ({WALK_FORWARD_START_DATE} to {WALK_FORWARD_END_DATE}):")
        print(f"Number of Trades: {walk_forward_bnh_trades}")
        print(f"Annualized Return (AR): {walk_forward_bnh_ar:.3f}")
        print(f"Sharpe Ratio (SR): {walk_forward_bnh_sr:.3f}")
        print(f"Maximum Drawdown (MDD): {walk_forward_bnh_mdd:.3f}")

    except Exception as e:
        print(f"Error during walk-forward or plotting: {e}")