import numpy as np
import pandas as pd

def calculate_z_score(temp_df, factor_column, window, mode):
    """Calculate z-score based on the specified mode."""
    # Check for NaN values in factor data
    factor_data = temp_df[factor_column]
    nan_count = factor_data.isna().sum()
    if nan_count > 0:
        print(f"⚠️  INFO: Found {nan_count} NaN values in factor data ({nan_count/len(factor_data)*100:.1f}%)")

    if mode == 'zscore':
        temp_df['ma'] = temp_df[factor_column].rolling(window, min_periods=window).mean()
        temp_df['sd'] = temp_df[factor_column].rolling(window, min_periods=window).std()
        temp_df['z_score'] = (temp_df[factor_column] - temp_df['ma']) / (temp_df['sd'] + 1e-6)
        
    elif mode == 'robust':
        temp_df['median'] = temp_df[factor_column].rolling(window, min_periods=window).median()
        temp_df['IQR'] = temp_df[factor_column].rolling(window, min_periods=window).quantile(0.75) - temp_df[factor_column].rolling(window, min_periods=window).quantile(0.25)
        temp_df['z_score'] = (temp_df[factor_column] - temp_df['median']) / (temp_df['IQR'] + 1e-6)
        
    elif mode == 'robust_2':
        temp_df['median'] = temp_df[factor_column].rolling(window, min_periods=window).median()
        temp_df['mad'] = temp_df[factor_column].rolling(window, min_periods=window).apply(
            lambda x: np.median(np.abs(x - np.median(x))), raw=True)
        temp_df['z_score'] = (temp_df[factor_column] - temp_df['median']) / (temp_df['mad'] * 1.4826 + 1e-6)
        
    elif mode == 'raw':
        temp_df['z_score'] = temp_df[factor_column]
        
    elif mode == 'rsi':
        # Calculate RSI based on the factor column
        delta = temp_df[factor_column].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        avg_gain = gain.rolling(window, min_periods=window).mean()
        avg_loss = loss.rolling(window, min_periods=window).mean()
        
        rs = avg_gain / (avg_loss + 1e-6)  # Avoid division by zero
        temp_df['z_score'] = 100 - (100 / (1 + rs))  # RSI formula
        
    elif mode == 'macd':
        # Calculate MACD
        fast_window = window
        slow_window = window * 2  # Default ratio
        signal_window = 9  # Standard MACD signal line window
        
        ema_fast = temp_df[factor_column].ewm(span=fast_window, adjust=False, min_periods=fast_window).mean()
        ema_slow = temp_df[factor_column].ewm(span=slow_window, adjust=False, min_periods=slow_window).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=signal_window, adjust=False, min_periods=signal_window).mean()
        temp_df['z_score'] = macd - signal  # MACD histogram
        # Store factor_column for trade style logic
        temp_df['factor_column'] = temp_df[factor_column]
        
    elif mode == 'percentile':
        # Calculate rolling percentile ranks
        def rolling_percentile_rank(series):
            clean_series = series.dropna()
            if len(clean_series) < 2:
                return 0.5
            current_value = clean_series.iloc[-1]
            ranks = rankdata(clean_series, method='average')
            current_rank = ranks[-1]
            percentile = (current_rank - 1) / (len(clean_series) - 1)
            return max(0.0, min(1.0, percentile))
        
        # Calculate rolling percentile ranks (0 to 1 range)
        percentile_ranks = temp_df[factor_column].rolling(window, min_periods=max(2, window//2)).apply(
            rolling_percentile_rank, raw=False)
        
        # Fill any remaining NaNs with 0.5 (median)
        temp_df['z_score'] = percentile_ranks.fillna(0.5)
        
    elif mode == 'percentile_centered':
        # Calculate rolling percentile ranks
        def rolling_percentile_rank(series):
            clean_series = series.dropna()
            if len(clean_series) < 2:
                return 0.5
            current_value = clean_series.iloc[-1]
            ranks = rankdata(clean_series, method='average')
            current_rank = ranks[-1]
            percentile = (current_rank - 1) / (len(clean_series) - 1)
            return max(0.0, min(1.0, percentile))
        
        # Calculate rolling percentile ranks
        percentile_ranks = temp_df[factor_column].rolling(window, min_periods=max(2, window//2)).apply(
            rolling_percentile_rank, raw=False)
        
        # Convert to centered scale (-1 to +1) and fill NaNs
        percentile_ranks = percentile_ranks.fillna(0.5)
        temp_df['z_score'] = (percentile_ranks - 0.5) * 2  # Convert to -1 to +1 range
        
    elif mode == 'maDiff':
        # Calculate moving average and relative difference
        temp_df['ma'] = temp_df[factor_column].rolling(window, min_periods=window).mean()
        temp_df['z_score'] = (temp_df[factor_column] / temp_df['ma']) - 1.0
        
    else:
        raise ValueError(f"Invalid mode: {mode}")
    
    # Final validation and debugging (matches mode.py logic)
    z_score_data = temp_df['z_score']
    nan_count = z_score_data.isna().sum()
    
    # Only show NaN warning once per asset, not for every parameter combination
    if nan_count > 0 and not hasattr(calculate_z_score, '_nan_warning_shown'):
        print(f"⚠️  WARNING: Found {nan_count} NaN values in z_score results ({nan_count/len(z_score_data)*100:.1f}%)")
        calculate_z_score._nan_warning_shown = True
    
    return temp_df