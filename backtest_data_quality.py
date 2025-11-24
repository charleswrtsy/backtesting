import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def check_data_quality(df, timeframe, start_date, end_date):
    """
    Check data quality and completeness.
    
    Parameters:
    df: DataFrame with timestamp index
    timeframe: '1h' or '24h'
    start_date: Start date to check from
    end_date: End date to check to
    
    Returns:
    dict: Dictionary containing quality check results
    """
    results = {}
    
    # Convert dates to datetime if they're strings
    start_date = pd.to_datetime(start_date)
    end_date = pd.to_datetime(end_date)
    
    # 1. Check date range coverage
    results['date_range'] = {
        'expected_start': start_date,
        'actual_start': df.index.min(),
        'expected_end': end_date,
        'actual_end': df.index.max(),
        'start_matches': df.index.min() <= start_date,
        'end_matches': df.index.max() >= end_date
    }
    
    # 2. Generate expected timestamps
    if timeframe == '1h':
        expected_timestamps = pd.date_range(start=start_date, end=end_date, freq='h')
    else:  # '24h'
        expected_timestamps = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # 3. Check for missing timestamps
    actual_timestamps = df.index
    missing_timestamps = expected_timestamps.difference(actual_timestamps)
    
    results['missing_data'] = {
        'total_expected': len(expected_timestamps),
        'total_actual': len(actual_timestamps),
        'missing_count': len(missing_timestamps),
        'missing_percentage': (len(missing_timestamps) / len(expected_timestamps)) * 100,
        'missing_timestamps': missing_timestamps.tolist()
    }
    
    # 4. Check for duplicates
    duplicates = df.index.duplicated()
    results['duplicates'] = {
        'count': duplicates.sum(),
        'timestamps': df.index[duplicates].tolist()
    }
    
    # 5. Check for null values
    null_counts = df.isnull().sum()
    results['null_values'] = {
        'counts': null_counts.to_dict(),
        'percentage': (null_counts / len(df) * 100).to_dict()
    }
    
    # 6. Check for price gaps
    df_sorted = df.sort_index()
    price_changes = df_sorted['price'].pct_change().abs()
    large_changes = price_changes[price_changes > 0.1]  # 10% changes
    results['price_gaps'] = {
        'count': len(large_changes),
        'timestamps': large_changes.index.tolist(),
        'changes': large_changes.values.tolist()
    }
    
    # 7. Check for zero or negative prices
    invalid_prices = df[df['price'] <= 0]
    results['invalid_prices'] = {
        'count': len(invalid_prices),
        'timestamps': invalid_prices.index.tolist()
    }
    
    return results

def print_quality_report(results):
    """Print a formatted data quality report."""
    print("\n=== Data Quality Report ===")
    
    print("\n1. Date Range Coverage:")
    print(f"Expected: {results['date_range']['expected_start']} to {results['date_range']['expected_end']}")
    print(f"Actual: {results['date_range']['actual_start']} to {results['date_range']['actual_end']}")
    
    print("\n2. Missing Data:")
    print(f"Expected periods: {results['missing_data']['total_expected']}")
    print(f"Actual periods: {results['missing_data']['total_actual']}")
    print(f"Missing periods: {results['missing_data']['missing_count']}")
    print(f"Missing percentage: {results['missing_data']['missing_percentage']:.2f}%")
    if results['missing_data']['missing_count'] > 0:
        print("\nFirst 5 missing timestamps:")
        for ts in results['missing_data']['missing_timestamps'][:5]:
            print(f"- {ts}")
        if results['missing_data']['missing_count'] > 5:
            print(f"... and {results['missing_data']['missing_count'] - 5} more")
    
    print("\n3. Duplicates:")
    print(f"Duplicate timestamps: {results['duplicates']['count']}")
    
    print("\n4. Null Values:")
    print("Null counts per column:")
    for col, count in results['null_values']['counts'].items():
        if count > 0:
            print(f"- {col}: {count} ({results['null_values']['percentage'][col]:.2f}%)")
    
    print("\n5. Large Price Changes (>10%):")
    print(f"Count: {results['price_gaps']['count']}")
    if results['price_gaps']['count'] > 0:
        print("\nFirst 5 large changes:")
        for ts, change in zip(results['price_gaps']['timestamps'][:5], 
                            results['price_gaps']['changes'][:5]):
            print(f"- {ts}: {change*100:.2f}%")
    
    print("\n6. Invalid Prices (<=0):")
    print(f"Count: {results['invalid_prices']['count']}")
    
def check_and_report(filename, timeframe, start_date, end_date):
    """Load data, perform quality checks, and print report."""
    try:
        df = pd.read_csv(filename, index_col='timestamp', parse_dates=True)
        results = check_data_quality(df, timeframe, start_date, end_date)
        print_quality_report(results)
        return results
    except Exception as e:
        print(f"Error processing file {filename}: {e}")
        return None

def track_forward_fill_changes(original_df, filled_df):
    """
    Track changes made by forward fill operation.
    
    Parameters:
    original_df: Original DataFrame with missing values
    filled_df: DataFrame after forward fill
    
    Returns:
    dict: Statistics about the forward fill operation
    """
    # Find where values were filled
    filled_mask = original_df.isna() & filled_df.notna()
    
    # Get the filled values and their previous valid values
    filled_periods = []
    for col in filled_df.columns:
        if col in original_df.columns:
            # Find sequences of filled values
            is_filled = filled_mask[col]
            if not is_filled.any():
                continue
                
            # Get the runs of consecutive fills
            fill_start = None
            current_value = None
            for idx, (is_fill, value) in enumerate(zip(is_filled, filled_df[col])):
                if is_fill and fill_start is None:
                    fill_start = idx
                    current_value = value
                elif not is_fill and fill_start is not None:
                    filled_periods.append({
                        'column': col,
                        'start_time': filled_df.index[fill_start],
                        'end_time': filled_df.index[idx-1],
                        'duration': idx - fill_start,
                        'filled_value': current_value
                    })
                    fill_start = None
                    
            # Handle case where fill extends to end of dataframe
            if fill_start is not None:
                filled_periods.append({
                    'column': col,
                    'start_time': filled_df.index[fill_start],
                    'end_time': filled_df.index[-1],
                    'duration': len(filled_df) - fill_start,
                    'filled_value': current_value
                })
    
    return {
        'total_fills': filled_mask.sum().sum(),
        'fills_by_column': {col: filled_mask[col].sum() for col in filled_mask.columns},
        'fill_periods': filled_periods,
        'max_fill_duration': max([p['duration'] for p in filled_periods]) if filled_periods else 0,
        'avg_fill_duration': np.mean([p['duration'] for p in filled_periods]) if filled_periods else 0
    }

def print_forward_fill_report(fill_stats):
    """Print a formatted report of forward fill operations."""
    print("\n=== Forward Fill Report ===")
    print(f"\nTotal filled values: {fill_stats['total_fills']}")
    
    print("\nFills by column:")
    for col, count in fill_stats['fills_by_column'].items():
        print(f"- {col}: {count} fills")
    
    print(f"\nLongest fill duration: {fill_stats['max_fill_duration']} periods")
    print(f"Average fill duration: {fill_stats['avg_fill_duration']:.2f} periods")
    
    print("\nSignificant fill periods (>24 periods):")
    long_fills = [p for p in fill_stats['fill_periods'] if p['duration'] > 24]
    for period in long_fills:
        print(f"\nColumn: {period['column']}")
        print(f"Duration: {period['duration']} periods")
        print(f"From: {period['start_time']} to {period['end_time']}")
        print(f"Filled value: {period['filled_value']:.6f}")

if __name__ == "__main__":
    # Example usage
    filename = "indicators_sopr_BTC_1h.csv"  # Replace with your filename
    timeframe = "1h"
    start_date = "2020-01-01"
    end_date = "2023-12-31"
    check_and_report(filename, timeframe, start_date, end_date) 