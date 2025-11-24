import pandas as pd
import numpy as np
from typing import Tuple, List, Optional

def validate_timeframe(timeframe: str) -> Tuple[bool, str, int]:
    """
    Validate if the timeframe is supported and return timeframe info.
    
    Parameters:
    timeframe: String like '1h', '2h', '3h', '4h', '6h', '8h', '12h', '24h'
    
    Returns:
    tuple: (is_valid, error_message, hours_interval)
    """
    if not isinstance(timeframe, str):
        return False, "Timeframe must be a string", 0
    
    if not timeframe.endswith('h'):
        return False, "Timeframe must end with 'h' (e.g., '2h', '4h')", 0
    
    try:
        hours = int(timeframe[:-1])
    except ValueError:
        return False, "Invalid timeframe format. Use format like '2h', '4h'", 0
    
    # Check if it's a valid divisor of 24 (for daily alignment)
    if 24 % hours != 0:
        return False, f"Timeframe {timeframe} is not a valid divisor of 24 hours", 0
    
    if hours < 1 or hours > 24:
        return False, "Timeframe must be between 1h and 24h", 0
    
    return True, "Valid timeframe", hours

def get_supported_timeframes() -> List[str]:
    """Return list of supported timeframes."""
    return ['1h', '2h', '3h', '4h', '6h', '8h', '12h', '24h']

def get_possible_offsets(hours_interval: int) -> List[int]:
    """
    Get possible starting hour offsets for a given timeframe.
    
    For 2h: [0, 1] (can start at 00:00 or 01:00)
    For 3h: [0, 1, 2] (can start at 00:00, 01:00, or 02:00)
    For 4h: [0, 1, 2, 3] etc.
    For 24h: [0, 1, 2, ..., 23] (can start at any hour)
    
    Parameters:
    hours_interval: Number of hours in the interval
    
    Returns:
    List of possible offset hours
    """
    if hours_interval == 24:
        # For 24h, allow any hour of the day as starting point
        return list(range(24))
    else:
        # For other timeframes, offsets are limited by the interval
        return list(range(hours_interval))

def resample_1h_to_timeframe(df: pd.DataFrame, target_timeframe: str, offset_hours: int = 0) -> pd.DataFrame:
    """
    Resample 1h data to target timeframe by selecting specific timestamps.
    
    For 24h data, this accounts for Glassnode's labeling convention where:
    - 1h data at 23:00 corresponds to 24h data at 00:00 (next day)
    
    Parameters:
    df: DataFrame with 1h data (must have datetime index)
    target_timeframe: Target timeframe (e.g., '2h', '4h', '6h', '24h')
    offset_hours: Starting hour offset (0 means start at 00:00, 1 means start at 01:00, etc.)
    
    Returns:
    Resampled DataFrame with data at the target timeframe intervals
    """
    # Validate timeframe
    is_valid, error_msg, hours_interval = validate_timeframe(target_timeframe)
    if not is_valid:
        raise ValueError(f"Invalid timeframe: {error_msg}")
    
    # If it's already 1h and target is 1h, return as is
    if hours_interval == 1:
        return df.copy()
    
    # Validate offset
    if offset_hours < 0 or offset_hours >= hours_interval:
        raise ValueError(f"Offset must be between 0 and {hours_interval-1} for {target_timeframe}")
    
    # Make a copy to avoid modifying original
    df_copy = df.copy()
    
    # Ensure index is datetime
    if not isinstance(df_copy.index, pd.DatetimeIndex):
        df_copy.index = pd.to_datetime(df_copy.index)
    
    # Sort by index to ensure chronological order
    df_copy = df_copy.sort_index()
    
    # Special handling for 24h to match Glassnode's convention
    if hours_interval == 24:
        # For 24h data, Glassnode's convention is:
        # - 24h data labeled at date D corresponds to 1h data from D 23:00
        # - So we need to select 1h data at (23 + offset_hours) % 24
        actual_hour_to_select = (23 + offset_hours) % 24
        mask = df_copy.index.hour == actual_hour_to_select
        resampled_df = df_copy[mask].copy()
        
        # Adjust timestamps to match Glassnode's 24h labeling convention
        # For 24h data labeled at date D, we use 1h data from D 23:00 but keep the same DATE
        # We need to set all timestamps to 00:00 of the SAME date, not next day
        resampled_df.index = resampled_df.index.normalize()  # Set time to 00:00:00
        
        print(f"24h Glassnode convention: Using 1h data from {actual_hour_to_select:02d}:00, labeled as same day 00:00")
    else:
        # For other timeframes, use the standard logic
        # We want timestamps where (hour - offset_hours) % hours_interval == 0
        mask = (df_copy.index.hour - offset_hours) % hours_interval == 0
        resampled_df = df_copy[mask].copy()
    
    print(f"Resampled from {len(df_copy)} 1h records to {len(resampled_df)} {target_timeframe} records (offset: {offset_hours}h)")
    print(f"Original date range: {df_copy.index.min()} to {df_copy.index.max()}")
    print(f"Resampled date range: {resampled_df.index.min()} to {resampled_df.index.max()}")
    
    if len(resampled_df) == 0:
        print(f"Warning: No data found for {target_timeframe} with offset {offset_hours}h")
        print(f"Available hours in data: {sorted(df_copy.index.hour.unique())}")
    
    return resampled_df

def preview_resampling_timestamps(df: pd.DataFrame, target_timeframe: str, offset_hours: int = 0, preview_days: int = 3) -> None:
    """
    Preview what timestamps would be selected for resampling.
    
    Parameters:
    df: DataFrame with 1h data
    target_timeframe: Target timeframe (e.g., '2h', '4h')
    offset_hours: Starting hour offset
    preview_days: Number of days to show in preview
    """
    # Validate timeframe
    is_valid, error_msg, hours_interval = validate_timeframe(target_timeframe)
    if not is_valid:
        print(f"Invalid timeframe: {error_msg}")
        return
    
    if hours_interval == 1:
        print("No resampling needed for 1h timeframe")
        return
    
    # Get a subset of data for preview
    df_subset = df.head(24 * preview_days)  # First N days
    
    if len(df_subset) == 0:
        print("No data available for preview")
        return
    
    # Ensure datetime index
    if not isinstance(df_subset.index, pd.DatetimeIndex):
        df_subset.index = pd.to_datetime(df_subset.index)
    
    # Show original timestamps
    print(f"\nPreview: Resampling to {target_timeframe} with {offset_hours}h offset")
    print(f"Hours interval: {hours_interval}")
    print(f"\nFirst {min(24, len(df_subset))} original 1h timestamps:")
    for i, ts in enumerate(df_subset.index[:24]):
        hour = ts.hour
        selected = (hour - offset_hours) % hours_interval == 0
        status = "✓ SELECTED" if selected else "  skipped"
        print(f"{ts.strftime('%Y-%m-%d %H:%M')} (hour {hour:2d}) {status}")
    
    # Show what would be selected
    mask = (df_subset.index.hour - offset_hours) % hours_interval == 0
    selected_timestamps = df_subset[mask].index
    
    print(f"\nSelected timestamps for {target_timeframe} (first {min(12, len(selected_timestamps))}):")
    for ts in selected_timestamps[:12]:
        print(f"{ts.strftime('%Y-%m-%d %H:%M')} (hour {ts.hour})")
    
    print(f"\nTotal selected: {len(selected_timestamps)} out of {len(df_subset)} original timestamps")
    
def detect_current_timeframe(df: pd.DataFrame) -> str:
    """
    Detect the current timeframe of the data based on timestamp intervals.
    
    Parameters:
    df: DataFrame with datetime index
    
    Returns:
    Detected timeframe string (e.g., '1h', '24h')
    """
    if len(df) < 2:
        return 'unknown'
    
    # Calculate the most common time difference
    time_diffs = df.index.to_series().diff().dropna()
    most_common_diff = time_diffs.mode().iloc[0] if len(time_diffs) > 0 else pd.Timedelta(hours=1)
    
    # Convert to hours
    hours = most_common_diff.total_seconds() / 3600
    
    # Round to nearest integer
    hours_rounded = round(hours)
    
    if hours_rounded == 24:
        return '24h'
    elif hours_rounded == 1:
        return '1h'
    else:
        return f'{hours_rounded}h'

def calculate_periods_per_year(timeframe: str) -> int:
    """
    Calculate number of periods per year for a given timeframe.
    
    Parameters:
    timeframe: Timeframe string (e.g., '1h', '2h', '24h')
    
    Returns:
    Number of periods per year
    """
    is_valid, error_msg, hours_interval = validate_timeframe(timeframe)
    if not is_valid:
        raise ValueError(f"Invalid timeframe: {error_msg}")
    
    if hours_interval == 24:
        return 365  # Daily
    else:
        return 8760 // hours_interval  # Hourly based

def compare_24h_data_sources(df_original_24h: pd.DataFrame, df_resampled_24h: pd.DataFrame, 
                           tolerance: float = 1e-6) -> dict:
    """
    Compare original 24h data with resampled 24h data to validate resampling logic.
    
    Parameters:
    df_original_24h: DataFrame with original 24h data
    df_resampled_24h: DataFrame with 24h data resampled from 1h
    tolerance: Tolerance for numerical comparison
    
    Returns:
    Dictionary with comparison results
    """
    results = {
        'timestamps_match': False,
        'price_match': False,
        'value_match': False,
        'differences': {},
        'summary': ''
    }
    
    # Ensure both DataFrames have datetime indexes
    if not isinstance(df_original_24h.index, pd.DatetimeIndex):
        df_original_24h.index = pd.to_datetime(df_original_24h.index)
    if not isinstance(df_resampled_24h.index, pd.DatetimeIndex):
        df_resampled_24h.index = pd.to_datetime(df_resampled_24h.index)
    
    # Find common timestamps
    common_timestamps = df_original_24h.index.intersection(df_resampled_24h.index)
    
    if len(common_timestamps) == 0:
        results['summary'] = "No common timestamps found between datasets"
        return results
    
    # Compare on common timestamps
    df_orig_common = df_original_24h.loc[common_timestamps]
    df_resamp_common = df_resampled_24h.loc[common_timestamps]
    
    # Check timestamp alignment
    results['timestamps_match'] = len(common_timestamps) >= min(len(df_original_24h), len(df_resampled_24h)) * 0.9
    
    # Compare price column if it exists
    if 'price' in df_orig_common.columns and 'price' in df_resamp_common.columns:
        price_diff = (df_orig_common['price'] - df_resamp_common['price']).abs()
        max_price_diff = price_diff.max()
        results['price_match'] = max_price_diff < tolerance
        results['differences']['max_price_diff'] = max_price_diff
        results['differences']['mean_price_diff'] = price_diff.mean()
    
    # Compare value column if it exists
    value_cols = [col for col in df_orig_common.columns if col in ['value', 'factor']]
    for col in value_cols:
        if col in df_resamp_common.columns:
            value_diff = (df_orig_common[col] - df_resamp_common[col]).abs()
            max_value_diff = value_diff.max()
            results['value_match'] = max_value_diff < tolerance
            results['differences'][f'max_{col}_diff'] = max_value_diff
            results['differences'][f'mean_{col}_diff'] = value_diff.mean()
    
    # Generate summary
    total_matches = sum([results['timestamps_match'], results['price_match'], results['value_match']])
    results['summary'] = f"Comparison: {total_matches}/3 checks passed. Common periods: {len(common_timestamps)}"
    
    return results

def validate_24h_resampling(df_1h: pd.DataFrame, offset_hours: int = 0, 
                          compare_columns: List[str] = None) -> pd.DataFrame:
    """
    Validate 24h resampling by showing what timestamps and values would be selected.
    
    Parameters:
    df_1h: DataFrame with 1h data
    offset_hours: Starting hour offset for 24h resampling
    compare_columns: List of columns to include in validation output
    
    Returns:
    DataFrame showing selected 24h data points
    """
    if compare_columns is None:
        compare_columns = ['price', 'value']
    
    # Show which 1h timestamps will be selected before resampling
    actual_hour_to_select = (23 + offset_hours) % 24
    print(f"24h Resampling Validation (offset: {offset_hours}h)")
    print("=" * 60)
    print(f"Glassnode 24h convention: Will select 1h data from {actual_hour_to_select:02d}:00 hours")
    print(f"Selected 1h timestamps will be relabeled as 00:00 of next day")
    
    # Resample to 24h
    df_24h_resampled = resample_1h_to_timeframe(df_1h, '24h', offset_hours)
    
    # Show selected timestamps and values
    validation_data = []
    for ts in df_24h_resampled.index[:10]:  # Show first 10 days
        row_data = {'timestamp': ts, 'hour': ts.hour}
        for col in compare_columns:
            if col in df_24h_resampled.columns:
                row_data[col] = df_24h_resampled.loc[ts, col]
        validation_data.append(row_data)
    
    validation_df = pd.DataFrame(validation_data)
    
    print(f"\nResulting 24h timestamps (first 10):")
    print(validation_df.to_string(index=False))
    print(f"\nTotal 24h periods: {len(df_24h_resampled)}")
    print(f"All timestamps should show hour: 0 (Glassnode 24h convention)")
    
    return df_24h_resampled

if __name__ == "__main__":
    # Example usage and testing
    print("Supported timeframes:", get_supported_timeframes())
    
    # Test validation
    test_timeframes = ['1h', '2h', '3h', '4h', '5h', '6h', '8h', '12h', '24h', '48h']
    for tf in test_timeframes:
        is_valid, msg, hours = validate_timeframe(tf)
        print(f"{tf}: {'✓' if is_valid else '✗'} {msg} (hours: {hours})")
    
    # Test offset calculation
    for hours in [2, 3, 4, 6]:
        offsets = get_possible_offsets(hours)
        print(f"{hours}h timeframe possible offsets: {offsets}") 