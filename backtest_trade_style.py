def apply_trade_style(temp_df, window, threshold, trade_style, mode='zscore', buy_threshold=None, sell_threshold=None):
    """Apply trade style conditions (momentum or reversion)."""
    if mode == 'macd':
        # For MACD, use window (fast MA) and threshold (slow MA) as scalars
        fast_window = int(window)
        slow_window = int(threshold)
        ma_fast = temp_df['factor_column'].rolling(window=fast_window, min_periods=fast_window).mean()
        ma_slow = temp_df['factor_column'].rolling(window=slow_window, min_periods=slow_window).mean()
        
        if trade_style == 'momentum':
            long_condition = ma_fast > ma_slow  # Fast MA > Slow MA
            short_condition = ma_fast < ma_slow  # Fast MA < Slow MA
        elif trade_style == 'reversion':
            long_condition = ma_fast < ma_slow  # Fast MA < Slow MA
            short_condition = ma_fast > ma_slow  # Fast MA > Slow MA
        else:
            raise ValueError("Invalid trade_style. Must be 'momentum' or 'reversion'.")
    elif mode == 'rsi' and buy_threshold is not None and sell_threshold is not None:
        if trade_style == 'reversion':
            long_condition = temp_df['z_score'] < buy_threshold  # e.g., RSI < 30
            short_condition = temp_df['z_score'] > sell_threshold  # e.g., RSI > 70
        elif trade_style == 'momentum':
            long_condition = temp_df['z_score'] > buy_threshold  # e.g., RSI > 70
            short_condition = temp_df['z_score'] < sell_threshold  # e.g., RSI < 30
        else:
            raise ValueError("Invalid trade_style. Must be 'momentum' or 'reversion'.")
    elif mode == 'percentile':
        # For percentile mode (0-1 range), threshold is percentile rank
        if trade_style == 'momentum':
            # High percentile = strong signal for momentum
            long_condition = temp_df['z_score'] > threshold  # e.g., above 80th percentile
            short_condition = temp_df['z_score'] < (1 - threshold)  # e.g., below 20th percentile
        elif trade_style == 'reversion':
            # High percentile = overbought, revert by going short
            long_condition = temp_df['z_score'] < (1 - threshold)  # e.g., below 20th percentile (oversold)
            short_condition = temp_df['z_score'] > threshold  # e.g., above 80th percentile (overbought)
        else:
            raise ValueError("Invalid trade_style. Must be 'momentum' or 'reversion'.")
    elif mode == 'percentile_centered':
        # For percentile_centered mode (-1 to +1 range), threshold is centered percentile
        if trade_style == 'momentum':
            long_condition = temp_df['z_score'] > threshold  # e.g., above +0.6 (80th percentile)
            short_condition = temp_df['z_score'] < -threshold  # e.g., below -0.6 (20th percentile)
        elif trade_style == 'reversion':
            long_condition = temp_df['z_score'] < -threshold  # e.g., below -0.6 (oversold)
            short_condition = temp_df['z_score'] > threshold  # e.g., above +0.6 (overbought)
        else:
            raise ValueError("Invalid trade_style. Must be 'momentum' or 'reversion'.")
    else:
        # Default logic for zscore, robust, robust_2, raw, maDiff modes
        if trade_style == 'momentum':
            long_condition = temp_df['z_score'] > threshold
            short_condition = temp_df['z_score'] < -threshold
        elif trade_style == 'reversion':
            long_condition = temp_df['z_score'] < -threshold
            short_condition = temp_df['z_score'] > threshold
        else:
            raise ValueError("Invalid trade_style. Must be 'momentum' or 'reversion'.")
    return long_condition, short_condition