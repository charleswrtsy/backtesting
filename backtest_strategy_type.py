import numpy as np

def apply_strategy_type(temp_df, long_condition, short_condition, strategy_type):
    """Apply position logic based on strategy type."""
    
    # Handle NaN conditions (when indicators are not yet calculated)
    # NaN in long_condition or short_condition should result in position 0
    long_condition = long_condition.fillna(False)
    short_condition = short_condition.fillna(False)
    
    if strategy_type == '01':  # Long-only
        temp_df['pos'] = np.where(long_condition, 1, 0)
    elif strategy_type == '02':  # Short-only
        temp_df['pos'] = np.where(short_condition, -1, 0)
    elif strategy_type == '03':  # Long-short
        temp_df['pos'] = np.where(long_condition, 1, np.where(short_condition, -1, 0))
    elif strategy_type == '04':  # Long-Long
        temp_df['pos'] = np.where(long_condition, 1, np.where(short_condition, 1, 0))
    else:
        raise ValueError("Invalid strategy_type. Must be '01', '02', '03', or '04'.")
    return temp_df