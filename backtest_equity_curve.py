import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from backtest.backtest_core import backtesting
from backtest.backtest_timeframe_resampler import calculate_periods_per_year

def perform_equity_curve_trading(initial_df, walk_forward_df, combined_df_full, initial_multi_factor_df,
                                walk_forward_multi_factor_df, initial_bnh_metrics, walk_forward_bnh_metrics,
                                config):
    """Perform Equity Curve Trading backtest and plotting."""
    # Extract configuration parameters
    FACTOR_ENDPOINT = config.get('FACTOR_ENDPOINT', 'Unknown')  # Fallback if not provided
    FACTOR_COLUMN = config['FACTOR_COLUMN']
    STRATEGY_TYPE = config['STRATEGY_TYPE']
    TRADE_STYLE = config['TRADE_STYLE']
    TRANSFORMATION = config['TRANSFORMATION']
    TRANSFORMATION_WINDOW = config['TRANSFORMATION_WINDOW']
    MODE = config['MODE']
    TIMEFRAME = config['TIMEFRAME']
    MULTI_FACTOR = config['MULTI_FACTOR']
    MULTI_FACTOR_COLUMN_B = config['MULTI_FACTOR_COLUMN_B']
    MULTI_FACTOR_CALC_TYPE = config['MULTI_FACTOR_CALC_TYPE']
    INITIAL_START_DATE = config['INITIAL_START_DATE']
    INITIAL_END_DATE = config['INITIAL_END_DATE']
    WALK_FORWARD_START_DATE = config['WALK_FORWARD_START_DATE']
    WALK_FORWARD_END_DATE = config['WALK_FORWARD_END_DATE']
    MAKER_FEE = config['MAKER_FEE']
    TAKER_FEE = config['TAKER_FEE']
    TRADE_SIZE = config['TRADE_SIZE']
    POSITION_MODE = config['POSITION_MODE']

    # Prompt for ECT sub-mode
    print("Choose Equity Curve Trading mode:")
    print("1: Single backtest")
    print("2: Combined long/short strategy with separate windows/thresholds")
    try:
        ect_choice = int(input("Enter mode (1 or 2): "))
        if ect_choice not in [1, 2]:
            raise ValueError("Mode must be 1 or 2")
    except ValueError as e:
        print(f"Invalid ECT mode choice: {e}")
        exit()

    window_long = None
    threshold_long = None
    window_short = None
    threshold_short = None

    if ect_choice == 1:
        try:
            window_long = int(input("Enter window size (e.g., 15): "))
            if window_long <= 0:
                raise ValueError("Window size must be positive")
            threshold_long = float(input("Enter threshold (e.g., 1.3): "))
        except ValueError as e:
            print(f"Invalid input: {e}")
            exit()
    else:  # ect_choice == 2
        try:
            window_long = int(input("Enter long window size (e.g., 130): "))
            if window_long <= 0:
                raise ValueError("Long window size must be positive")
            threshold_long = float(input("Enter long threshold (e.g., -0.2): "))
            window_short = int(input("Enter short window size (e.g., 57): "))
            if window_short <= 0:
                raise ValueError("Short window size must be positive")
            threshold_short = float(input("Enter short threshold (e.g., 1.1): "))
        except ValueError as e:
            print(f"Invalid input: {e}")
            exit()

    # Run initial backtest
    try:
        initial_result, initial_strategy_df = backtesting(
            initial_df, window_long, threshold_long, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
            TRANSFORMATION, TRANSFORMATION_WINDOW, MAKER_FEE, TAKER_FEE, TRADE_SIZE, 0, MODE, TIMEFRAME,
            window_short=window_short, threshold_short=threshold_short,
            multi_factor=MULTI_FACTOR, multi_factor_df=initial_multi_factor_df,
            multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
            position_mode=POSITION_MODE
        )
    except Exception as e:
        print(f"Error in Equity Curve Trading initial backtest: {e}")
        exit()

    # Prepare walk-forward DataFrame
    walk_forward_df_fresh = walk_forward_df.copy()
    walk_forward_df_fresh[FACTOR_COLUMN] = walk_forward_df_fresh[FACTOR_COLUMN].ffill().bfill()
    walk_forward_df_fresh['chg'] = walk_forward_df_fresh['price'].pct_change().fillna(0)

    # Run walk-forward backtest
    initial_end_cumu = initial_strategy_df['cumu'].iloc[-1] if not initial_strategy_df.empty else 0
    try:
        walk_forward_result, walk_forward_strategy_df = backtesting(
            walk_forward_df_fresh, window_long, threshold_long, FACTOR_COLUMN, STRATEGY_TYPE, TRADE_STYLE,
            TRANSFORMATION, TRANSFORMATION_WINDOW, MAKER_FEE, TAKER_FEE, TRADE_SIZE, initial_end_cumu, MODE, TIMEFRAME,
            window_short=window_short, threshold_short=threshold_short,
            multi_factor=MULTI_FACTOR, multi_factor_df=walk_forward_multi_factor_df,
            multi_factor_column=MULTI_FACTOR_COLUMN_B, multi_factor_calc_type=MULTI_FACTOR_CALC_TYPE,
            position_mode=POSITION_MODE
        )
    except Exception as e:
        print(f"Error in Equity Curve Trading walk-forward backtest: {e}")
        exit()

    # Combine initial and walk-forward results
    combined_strategy_df = pd.concat([initial_strategy_df, walk_forward_strategy_df])
    combined_strategy_df = combined_strategy_df.join(combined_df_full['btc_pnl'], how='left')

    # Equity Curve Trading with SMA windows
    sma_windows = [7, 10, 14, 21, 30, 40, 50]
    for sma_window in sma_windows:
        # Calculate SMA of strategy PnL
        combined_strategy_df['pnl_sma'] = combined_strategy_df['cumu'].rolling(window=sma_window, min_periods=sma_window).mean()

        # Apply ECT filter: long when strategy signals long and PnL > SMA, short when strategy signals short and PnL < SMA
        ect_df = combined_strategy_df.copy()
        ect_df['ect_pos'] = np.where((ect_df['pos'] == 1) & (ect_df['cumu'] > ect_df['pnl_sma']), 1,  # Long
                                    np.where((ect_df['pos'] == -1) & (ect_df['cumu'] < ect_df['pnl_sma']), -1, 0))  # Short

        # Recalculate trades and PnL for ECT
        ect_df['ect_pos_prev'] = ect_df['ect_pos'].shift(1).fillna(0)
        ect_df['ect_trade'] = np.where(ect_df['ect_pos'] != ect_df['ect_pos_prev'], 1, 0)
        ect_df['ect_fee_usdt'] = np.where(ect_df['ect_trade'] == 1, TAKER_FEE * TRADE_SIZE * ect_df['price'], 0)
        ect_df['ect_gross_pnl'] = ect_df['ect_pos'].shift(1) * ect_df['chg']
        ect_df['ect_fee_return'] = ect_df['ect_fee_usdt'].shift(1) / (TRADE_SIZE * ect_df['price'].shift(1))
        ect_df['ect_net_pnl'] = ect_df['ect_gross_pnl'] - ect_df['ect_fee_return'].fillna(0)
        ect_df['ect_cumu'] = ect_df['ect_net_pnl'].cumsum()

        # Calculate ECT metrics for initial period
        initial_ect_df = ect_df.loc[pd.to_datetime(ect_df.index) <= pd.to_datetime(INITIAL_END_DATE)]
        calc_df = initial_ect_df.dropna()
        periods_per_year = calculate_periods_per_year(TIMEFRAME)
        initial_ect_ar = round(calc_df['ect_net_pnl'].mean() * periods_per_year, 3) if len(calc_df) > 0 else np.nan
        initial_ect_sr = round(calc_df['ect_net_pnl'].mean() / calc_df['ect_net_pnl'].std() * np.sqrt(periods_per_year), 3) if len(
            calc_df) > 0 and calc_df['ect_net_pnl'].std() > 0 else np.nan
        initial_ect_mdd = (calc_df['ect_cumu'].cummax() - calc_df['ect_cumu']).max() if len(calc_df) > 0 else np.nan
        initial_ect_calmar = round(initial_ect_ar / abs(initial_ect_mdd), 3) if initial_ect_mdd != 0 and not np.isnan(initial_ect_ar) and not np.isnan(initial_ect_mdd) else np.nan
        initial_ect_num_trades = calc_df['ect_trade'].sum()

        # Calculate ECT metrics for walk-forward period
        walk_forward_ect_df = ect_df.loc[pd.to_datetime(ect_df.index) > pd.to_datetime(INITIAL_END_DATE)]
        calc_df = walk_forward_ect_df.dropna()
        walk_forward_ect_ar = round(calc_df['ect_net_pnl'].mean() * periods_per_year, 3) if len(calc_df) > 0 else np.nan
        walk_forward_ect_sr = round(calc_df['ect_net_pnl'].mean() / calc_df['ect_net_pnl'].std() * np.sqrt(periods_per_year), 3) if len(
            calc_df) > 0 and calc_df['ect_net_pnl'].std() > 0 else np.nan
        walk_forward_ect_mdd = (calc_df['ect_cumu'].cummax() - calc_df['ect_cumu']).max() if len(calc_df) > 0 else np.nan
        walk_forward_ect_calmar = round(walk_forward_ect_ar / abs(walk_forward_ect_mdd), 3) if walk_forward_ect_mdd != 0 and not np.isnan(walk_forward_ect_ar) and not np.isnan(walk_forward_ect_mdd) else np.nan
        walk_forward_ect_num_trades = calc_df['ect_trade'].sum()

        # Plotting: Combined PnL and position
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), height_ratios=[3, 1], sharex=True)
        title = (
            f"{FACTOR_ENDPOINT} Equity Curve Trading: {MODE} {TRADE_STYLE} {STRATEGY_TYPE}, SMA Window: {sma_window}, "
            f"Window={window_long}, Threshold={threshold_long}"
            if ect_choice == 1 else
            f"{FACTOR_ENDPOINT} Equity Curve Trading: {MODE} {TRADE_STYLE} {STRATEGY_TYPE} Long/Short, SMA Window: {sma_window}, "
            f"Long W={window_long}, T={threshold_long}, Short W={window_short}, T={threshold_short}")
        if TRANSFORMATION:
            title += f", Trans={TRANSFORMATION}, Trans Window={TRANSFORMATION_WINDOW}"
        if MULTI_FACTOR == 'on':
            title += f", Multi-Factor={MULTI_FACTOR_COLUMN_B} ({MULTI_FACTOR_CALC_TYPE})"

        initial_strategy_label = (
            f"Initial AR: {initial_result['ar']:.3f}, SR: {initial_result['sr']:.3f}, "
            f"CR: {initial_result['calmar']:.3f}, MDD: {initial_result['mdd']:.3f}, Trades: {initial_result['trades']}"
        )
        walk_forward_strategy_label = (
            f"Walk-Forward AR: {walk_forward_result['ar']:.3f}, SR: {walk_forward_result['sr']:.3f}, "
            f"CR: {walk_forward_result['calmar']:.3f}, MDD: {walk_forward_result['mdd']:.3f}, "
            f"Trades: {walk_forward_result['trades']}"
        )
        initial_ect_label = (
            f"Initial AR: {initial_ect_ar:.3f}, SR: {initial_ect_sr:.3f}, "
            f"CR: {initial_ect_calmar:.3f}, MDD: {initial_ect_mdd:.3f}, Trades: {initial_ect_num_trades}"
        )
        walk_forward_ect_label = (
            f"Walk-Forward AR: {walk_forward_ect_ar:.3f}, SR: {walk_forward_ect_sr:.3f}, "
            f"CR: {walk_forward_ect_calmar:.3f}, MDD: {walk_forward_ect_mdd:.3f}, "
            f"Trades: {walk_forward_ect_num_trades}"
        )
        initial_bnh_ar, initial_bnh_sr, initial_bnh_mdd, initial_bnh_trades = initial_bnh_metrics
        walk_forward_bnh_ar, walk_forward_bnh_sr, walk_forward_bnh_mdd, walk_forward_bnh_trades = walk_forward_bnh_metrics
        initial_bnh_label = (
            f"Initial AR: {initial_bnh_ar:.3f}, SR: {initial_bnh_sr:.3f}, "
            f"MDD: {initial_bnh_mdd:.3f}, Trades: {initial_bnh_trades}"
        )
        walk_forward_bnh_label = (
            f"Walk-Forward AR: {walk_forward_bnh_ar:.3f}, SR: {walk_forward_bnh_sr:.3f}, "
            f"MDD: {walk_forward_bnh_mdd:.3f}, Trades: {walk_forward_bnh_trades}"
        )

        ax1.plot(combined_df_full.index, combined_df_full['btc_pnl'],
                 label=f"Buy and Hold PnL ({initial_bnh_label})\n{' ':>10}({walk_forward_bnh_label})", color='red')
        ax1.plot(combined_strategy_df.index, combined_strategy_df['cumu'],
                 label=f"Strategy PnL ({initial_strategy_label})\n{' ':>10}({walk_forward_strategy_label})", color='blue')
        ax1.plot(ect_df.index, ect_df['ect_cumu'],
                 label=f"ECT Strategy PnL ({initial_ect_label})\n{' ':>10}({walk_forward_ect_label})", color='green')
        ax1.plot(combined_strategy_df.index, combined_strategy_df['pnl_sma'], label=f'Strategy PnL SMA ({sma_window})', color='orange', linestyle='--')
        ax1.axvline(x=pd.to_datetime(INITIAL_END_DATE), color='gray', linestyle='--', label='Walk-Forward Start')
        ax1.set_title(title)
        ax1.set_ylabel('Cumulative Return')
        ax1.legend()
        ax1.grid(True)

        ax2.step(ect_df.index, ect_df['pos'], where='post', label='Strategy Position', color='blue')
        ax2.step(ect_df.index, ect_df['ect_pos'], where='post', label='ECT Position', color='green')
        ax2.set_ylim(-1.5, 1.5)
        ax2.set_ylabel('Position (1=Long, -1=Short, 0=Neutral)')
        ax2.set_xlabel('Date')
        ax2.legend()
        ax2.grid(True)

        plt.tight_layout()
        try:
            plt.show()
        except Exception as e:
            print(f"Error displaying plot for SMA window {sma_window}: {e}")
            plt.savefig(f'ect_combined_sma_{sma_window}.png')
            print(f"Plot saved as ect_combined_sma_{sma_window}.png")
        plt.close()

        # Print ECT metrics
        print(f"\nEquity Curve Trading Results (SMA Window: {sma_window}):")
        print(f"Initial Period ({INITIAL_START_DATE} to {INITIAL_END_DATE}):")
        print(f"Number of Trades: {initial_ect_num_trades}")
        print(f"Annualized Return (AR, net): {initial_ect_ar:.3f}")
        print(f"Sharpe Ratio (SR, net): {initial_ect_sr:.3f}")
        print(f"Maximum Drawdown (MDD): {initial_ect_mdd:.3f}")
        print(f"Calmar Ratio (net): {initial_ect_calmar:.3f}")
        print(f"Walk-Forward Period ({WALK_FORWARD_START_DATE} to {WALK_FORWARD_END_DATE}):")
        print(f"Number of Trades: {walk_forward_ect_num_trades}")
        print(f"Annualized Return (AR, net): {walk_forward_ect_ar:.3f}")
        print(f"Sharpe Ratio (SR, net): {walk_forward_ect_sr:.3f}")
        print(f"Maximum Drawdown (MDD): {walk_forward_ect_mdd:.3f}")
        print(f"Calmar Ratio (net): {walk_forward_ect_calmar:.3f}")