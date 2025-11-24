import pandas as pd
import numpy as np
from .backtest_strategy_type import apply_strategy_type
from .backtest_trade_style import apply_trade_style
from .backtest_transformation import apply_transformation
from .backtest_mode import calculate_z_score
from .backtest_multi_factor import apply_multi_factor
from .backtest_timeframe_resampler import calculate_periods_per_year

def backtesting(df, window, threshold, factor_column, strategy_type, trade_style, transformations,
                transformation_window, maker_fee, taker_fee, trade_size, prev_cumu, mode, timeframe,
                window_short=None, threshold_short=None, multi_factor='off', multi_factor_df=None,
                multi_factor_column=None, multi_factor_calc_type=None, position_mode='threshold'):
    """Perform backtest for a given set of parameters."""
    temp_df = df[['price', 'chg', factor_column]].copy()

    # Apply multi-factor calculation
    temp_df = apply_multi_factor(temp_df, factor_column, multi_factor_df, multi_factor_column, multi_factor_calc_type)

    # Apply transformations
    temp_df = apply_transformation(temp_df, factor_column, transformations, transformation_window)

    if mode != 'macd':
        # Calculate z-score for non-MACD modes
        temp_df = calculate_z_score(temp_df, factor_column, window, mode)
    else:
        # For MACD, store factor_column for trade style logic
        temp_df['factor_column'] = temp_df[factor_column]

    # Apply trade style
    long_condition, short_condition = apply_trade_style(
        temp_df, window, threshold, trade_style, mode=mode,
        buy_threshold=threshold if mode == 'rsi' else None,
        sell_threshold=threshold if mode == 'rsi' else None
    )

    # Apply combined long/short strategy if specified
    if window_short is not None and threshold_short is not None:
        temp_df['ma_short'] = temp_df[factor_column].rolling(window_short, min_periods=window_short).mean()
        temp_df['sd_short'] = temp_df[factor_column].rolling(window_short, min_periods=window_short).std()
        temp_df['z_score_short'] = (temp_df[factor_column] - temp_df['ma_short']) / (temp_df['sd_short'] + 1e-6)
        if trade_style == 'reversion':
            long_condition = temp_df['z_score'] < -threshold
            short_condition = temp_df['z_score_short'] > threshold_short
        elif trade_style == 'momentum':
            long_condition = temp_df['z_score'] > threshold
            short_condition = temp_df['z_score_short'] < -threshold_short
        temp_df['pos'] = np.where(
            long_condition & short_condition, 0,
            np.where(long_condition, 1, np.where(short_condition, -1, 0))
        )
    else:
        # Apply strategy type or dynamic position mode
        if position_mode == 'dynamic':
            # Dynamic position sizing based on signal strength
            z_score = temp_df['z_score']
            
            # Normalize signal to appropriate range for position sizing
            if 'percentile_centered' in mode or (z_score.min() >= -1 and z_score.max() <= 1):
                # Already in -1 to +1 range (percentile_centered)
                normalized_signal = z_score
            elif 'percentile' in mode or (z_score.min() >= 0 and z_score.max() <= 1):
                # Convert 0-1 range to -1 to +1 range
                normalized_signal = (z_score - 0.5) * 2
            elif mode == 'rsi':
                # Convert RSI (0-100) to -1 to +1 range
                normalized_signal = (z_score - 50) / 50
            else:
                # For z-score, robust modes: clip and normalize
                max_z = 2.0  # Configurable clipping threshold
                clipped_z = np.clip(z_score, -max_z, max_z)
                normalized_signal = clipped_z / max_z
            
            # Apply strategy-specific position logic
            if strategy_type == '01':  # Long-only
                # Convert -1,+1 to 0,1 range (only long positions)
                temp_df['pos'] = (normalized_signal + 1) / 2
            elif strategy_type == '02':  # Short-only  
                # For percentile mode (0-1 range), only short when signal > 0.5
                if 'percentile' in mode and not 'percentile_centered' in mode:
                    # Use raw percentile (0-1) for short-only logic
                    raw_percentile = temp_df['z_score']
                    if trade_style == 'reversion':
                        # High percentile = large short, only trade when > 0.5
                        temp_df['pos'] = np.where(raw_percentile > 0.5, 
                                                -(raw_percentile - 0.5) * 2,  # Scale 0.5-1.0 to 0 to -1
                                                0)  # No position when < 0.5
                    else:  # momentum
                        # High percentile = small short, low percentile = large short
                        temp_df['pos'] = np.where(raw_percentile > 0.5,
                                                -(1 - raw_percentile) * 2,  # Scale 0.5-1.0 to -1 to 0
                                                0)  # No position when < 0.5
                else:
                    # For other modes, use normalized signal approach
                    if trade_style == 'reversion':
                        temp_df['pos'] = -(normalized_signal + 1) / 2
                    else:  # momentum
                        inverted_signal = -normalized_signal
                        temp_df['pos'] = (inverted_signal - 1) / 2
            elif strategy_type == '03':  # Long-short
                # Keep -1 to +1 range (full long-short)
                temp_df['pos'] = normalized_signal
            elif strategy_type == '04':  # Long-Long (always long, varying size)
                # Convert to 0 to 1 range using absolute value
                temp_df['pos'] = np.abs(normalized_signal)
            else:
                raise ValueError("Invalid strategy_type. Must be '01', '02', '03', or '04'.")
        else:
            # Traditional threshold-based binary positions
            temp_df = apply_strategy_type(temp_df, long_condition, short_condition, strategy_type)

    # Calculate trades and fees
    temp_df['pos_prev'] = temp_df['pos'].shift(1).fillna(0)
    temp_df['trade'] = np.where(temp_df['pos'] != temp_df['pos_prev'], 1, 0)
    # Calculate if it's a complete reversal (from -1 to 1 or 1 to -1)
    temp_df['is_reversal'] = np.abs(temp_df['pos'] - temp_df['pos_prev']) == 2
    # Apply double fees for complete reversals
    temp_df['fee_usdt'] = np.where(
        temp_df['trade'] == 1,
        np.where(
            temp_df['is_reversal'],
            taker_fee * 2 * trade_size * temp_df['price'],  # Double fee for reversals
            taker_fee * trade_size * temp_df['price']  # Normal fee for other trades
        ),
        0
    )

    # Calculate P&L
    temp_df['gross_pnl'] = temp_df['pos'].shift(1) * temp_df['chg']
    temp_df['fee_return'] = temp_df['fee_usdt'].shift(1) / (trade_size * temp_df['price'].shift(1))
    temp_df['net_pnl'] = temp_df['gross_pnl'] - temp_df['fee_return'].fillna(0)
    temp_df['cumu'] = temp_df['net_pnl'].cumsum() + prev_cumu

    # Calculate metrics
    calc_df = temp_df.dropna()
    periods_per_year = calculate_periods_per_year(timeframe)
    
    ar = round(calc_df['net_pnl'].mean() * periods_per_year, 3) if len(calc_df) > 0 else np.nan
    sr = round(calc_df['net_pnl'].mean() / calc_df['net_pnl'].std() * np.sqrt(periods_per_year), 3) if len(
        calc_df) > 0 and calc_df['net_pnl'].std() > 0 else np.nan
    mdd = (calc_df['cumu'].cummax() - calc_df['cumu']).max() if len(calc_df) > 0 else np.nan
    calmar = round(ar / abs(mdd), 3) if mdd != 0 and not np.isnan(ar) and not np.isnan(mdd) else np.nan
    num_trades = calc_df['trade'].sum()

    return pd.Series([window, threshold, strategy_type, trade_style, factor_column, num_trades, ar, sr, mdd, calmar,
                      transformation_window],
                     index=['window', 'threshold', 'strategy_type', 'trade_style', 'factor', 'trades', 'ar', 'sr',
                            'mdd', 'calmar', 'transformation_window']), temp_df