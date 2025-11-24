import numpy as np
import logging
from .backtest_timeframe_resampler import calculate_periods_per_year

def calculate_bnh_metrics(df, timeframe):
    """Calculate Buy-and-Hold metrics."""
    periods_per_year = calculate_periods_per_year(timeframe)
    temp_df = df[['price', 'chg']].copy()
    temp_df['pos'] = 1
    temp_df['gross_pnl'] = temp_df['pos'].shift(1) * temp_df['chg']
    temp_df['net_pnl'] = temp_df['gross_pnl']
    temp_df['cumu'] = temp_df['net_pnl'].cumsum()
    calc_df = temp_df.dropna()
    
    ar = round(calc_df['net_pnl'].mean() * periods_per_year, 3) if len(calc_df) > 0 else np.nan
    sr = round(calc_df['net_pnl'].mean() / calc_df['net_pnl'].std() * np.sqrt(periods_per_year), 3) if len(
        calc_df) > 0 and calc_df['net_pnl'].std() > 0 else np.nan
    mdd = (calc_df['cumu'].cummax() - calc_df['cumu']).max() if len(calc_df) > 0 else np.nan
    num_trades = 1
    return ar, sr, mdd, num_trades