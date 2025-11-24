"""
🚀 Simple Glassnode Data Fetcher
Based on working get_batch_data_glassnode 3.py but with full feature support

Features:
- Daily (24h) and hourly (1h) metrics
- Two modes: continuous (5 days) vs first_run (2100 days)
- Proper timestamp formatting
- Subfield support for dictionary metrics
- Simple, reliable operation
"""

from config_glassnode import API_KEY
import time
import pandas as pd
import datetime
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import StringIO
import threading

# ============================================================================
# TIMING CONFIGURATION - EASY TO MODIFY
# ============================================================================

# Daily strategy timing
DAILY_HOUR = 8          # Hour to run daily strategies (0-23)
DAILY_MINUTE_END = 20    # Run until this minute (0-59)

# Hourly strategy timing  
HOURLY_MINUTE_END = 20   # Run until this minute every hour (0-59)

# Execution timing
SCHEDULE_SECOND = 0      # Second to trigger execution (0-59)

# ============================================================================
# METRICS CONFIGURATION
# ============================================================================

# Daily strategies (24h resolution) - Run at 08:00-08:15
DAILY_METRICS = [
    # Strategy #2: Unrealized Profit More 155
    {'name': 'indicators/unrealized_profit_more_155', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #3: Options 25 Delta Skew 1 Month (BTC)
    {'name': 'derivatives/options_25delta_skew_1_month', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #4: Market MVRV More 155
    {'name': 'market/mvrv_more_155', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #5: Reserve Risk
    {'name': 'indicators/reserve_risk', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #6: Supply Balance 100-1k
    {'name': 'addresses/supply_balance_100_1k', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #7: Transfer Volume Profit Relative
    {'name': 'transactions/transfers_volume_profit_relative', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #8: RHODL Ratio
    {'name': 'indicators/rhodl_ratio', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #9: Unrealized Profit Less 155
    {'name': 'indicators/unrealized_profit_less_155', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #11: Seller Exhaustion Constant
    {'name': 'indicators/seller_exhaustion_constant', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #12: Options ATM Implied Volatility 1 Month
    {'name': 'derivatives/options_atm_implied_volatility_1_month', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #13: Options Volume Put Call Ratio
    {'name': 'derivatives/options_volume_put_call_ratio', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #14: Mining Thermocap
    {'name': 'mining/thermocap', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #15: Supply Active 1w 1m
    {'name': 'supply/active_1w_1m', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # Strategy #16: Futures Open Interest
    {'name': 'derivatives/futures_open_interest_cash_margin_sum', 'asset': 'BTC', 'exchange': 'binance', 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    
    # ETH strategies
    {'name': 'derivatives/options_25delta_skew_1_week', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    {'name': 'derivatives/options_25delta_skew_1_month', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    {'name': 'derivatives/options_25delta_skew_3_months', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
    {'name': 'derivatives/options_25delta_skew_6_months', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '24h', 'strategy_type': 'daily'},
]

# Hourly strategies (1h resolution) - Run every hour at 00:00-00:15
HOURLY_METRICS = [
    # Strategy #18: MVRV Breakdown by Wallet Size (< 0.001 BTC)
    {'name': 'breakdowns/mvrv_by_wallet_size', 'asset': 'BTC', 'exchange': None, 'subfield': 'less_0001', 'resolution': '1h', 'strategy_type': 'hourly'},
    
    # Strategy #19: UTXO Loss Count
    {'name': 'blockchain/utxo_loss_count', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'},
    
    # Strategy #20 #21 : Hodler Net Position Change
    {'name': 'indicators/hodler_net_position_change', 'asset': 'BTC', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'},

    # Strategy eth_5 : options_25delta_skew_1_week
    {'name': 'derivatives/options_25delta_skew_1_week', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'},

    # Strategy eth_6 : options_25delta_skew_1_month
    {'name': 'derivatives/options_25delta_skew_1_month', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'},

    # Strategy eth_7 : options_25delta_skew_3_months
    {'name': 'derivatives/options_25delta_skew_3_months', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'},

    # Strategy eth_8 : options_25delta_skew_6_months
    {'name': 'derivatives/options_25delta_skew_6_months', 'asset': 'ETH', 'exchange': None, 'subfield': '', 'resolution': '1h', 'strategy_type': 'hourly'}
]

# ============================================================================
# OTHER CONFIGURATION
# ============================================================================

# Mode configuration
CONTINUOUS_MODE_DAYS = 5      # For ongoing updates
FIRST_RUN_MODE_DAYS = 2100    # For initial collection

# Session for connection reuse
session = requests.Session()

# Thread lock for synchronized printing
print_lock = threading.Lock()

def sync_print(*args, **kwargs):
    """Thread-safe printing function"""
    with print_lock:
        print(*args, **kwargs)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def generate_filename(metric_name, asset, resolution, subfield=''):
    """Generate filename following get_data_glassnode pattern"""
    metric_name_cleaned = metric_name.replace('/', '_')
    subfield_cleaned = subfield.replace('%', '_percent') if subfield else ''
    
    if subfield_cleaned:
        return f"{metric_name_cleaned}_{subfield_cleaned}_{asset}_{resolution}.csv"
    else:
        return f"{metric_name_cleaned}_{asset}_{resolution}.csv"

def get_metric_data(metric_name, asset, exchange, resolution, subfield='', days=5):
    """Fetch metric data from Glassnode API"""
    
    # Calculate time range
    since_date = (datetime.datetime.now() - datetime.timedelta(days=days)).strftime("%d-%m-%Y")
    date_object = datetime.datetime.strptime(since_date, "%d-%m-%Y")
    since = int(date_object.timestamp())
    until = int(time.time())

    # Build API request
    url_value = f"https://api.glassnode.com/v1/metrics/{metric_name}"
    params = {"a": asset, "s": since, "u": until, "api_key": API_KEY, "i": resolution}
    if exchange:
        params["e"] = exchange

    # Get metric data with timeout and detailed error handling
    start_time = time.time()
    try:
        res_value = session.get(url_value, params=params, timeout=120)
        
        if res_value.status_code != 200:
            raise ValueError(f"HTTP {res_value.status_code}: {res_value.text}")
        
        data = res_value.json()
    except requests.exceptions.Timeout:
        raise
    except requests.exceptions.RequestException as e:
        raise
    except ValueError as e:
        raise ValueError(f"Failed to parse JSON for {metric_name}: {e}")

    # Get price data
    url_price = "https://api.glassnode.com/v1/metrics/market/price_usd_close"
    price_params = {"a": asset, "s": since, "u": until, "api_key": API_KEY, "i": resolution}
    try:
        res_price = session.get(url_price, params=price_params, timeout=120)
        
        if res_price.status_code != 200:
            raise ValueError(f"Price API HTTP {res_price.status_code}: {res_price.text}")
        
        price_data = pd.read_json(StringIO(res_price.text), convert_dates=['t'])
    except Exception as e:
        raise

    # Process metric data
    if subfield:
        # Dictionary-based metric (e.g., wallet size breakdowns)
        df_value = pd.DataFrame([
            {
                't': pd.to_datetime(item['t'], unit='s'),
                'value': item['o'][subfield]
            } for item in data if 'o' in item and subfield in item['o']
        ])
        if df_value.empty:
            raise ValueError(f"No data with subfield '{subfield}' for {metric_name}")
    else:
        # Scalar metric
        df_value = pd.read_json(StringIO(res_value.text), convert_dates=['t'])
        if 'v' not in df_value.columns:
            raise ValueError(f"No 'v' field in data for {metric_name}")

    # Merge with price data
    df_merged = pd.merge(df_value, price_data, how='inner', on='t')
    
    df_merged = df_merged.rename(columns={'v_x': 'value', 'v_y': 'price'} if not subfield else {'v': 'price'})
    
    return df_merged

def fetch_metric(metric, current_time_str, days):
    """Fetch and save a single metric"""
    try:
        metric_name = metric['name']
        asset = metric['asset']
        exchange = metric['exchange']
        subfield = metric.get('subfield', '')
        resolution = metric['resolution']

        # Get data from API
        df = get_metric_data(metric_name, asset, exchange, resolution, subfield, days)

        # Prepare DataFrame with proper timestamp format
        df_new = pd.DataFrame()
        
        # Format timestamps based on resolution
        if resolution == '24h':
            # Daily: Use date only for daily data
            df_new['timestamp'] = pd.to_datetime(df['t']).dt.strftime('%Y-%m-%d 00:00:00')
        else:
            # Hourly: Use full datetime
            df_new['timestamp'] = pd.to_datetime(df['t']).dt.strftime('%Y-%m-%d %H:%M:%S')
            
        df_new['price'] = df['price']
        df_new['value'] = df['value']
        df_new['fetch_time'] = current_time_str

        # Generate filename
        filename = generate_filename(metric_name, asset, resolution, subfield)

        # Save data (merge with existing)
        try:
            df_old = pd.read_csv(filename)
            # Ensure timestamp format consistency
            if resolution == '24h':
                df_old['timestamp'] = pd.to_datetime(df_old['timestamp']).dt.strftime('%Y-%m-%d 00:00:00')
            else:
                df_old['timestamp'] = pd.to_datetime(df_old['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
                
            # Check for new data
            old_timestamps = set(df_old['timestamp'])
            new_timestamps = set(df_new['timestamp'])
            
            # Check for changed values in existing timestamps (before deduplication)
            # Skip expensive change detection for large datasets (First Run mode)
            changed_timestamps = []
            change_details = []
            if len(old_timestamps & new_timestamps) > 1000:  # Large dataset, skip detailed change detection
                sync_print(f"⚡ Optimized processing for large dataset ({len(old_timestamps & new_timestamps)} existing timestamps)")
            else:
                for timestamp in old_timestamps & new_timestamps:  # Common timestamps
                    old_row = df_old[df_old['timestamp'] == timestamp].iloc[0]
                    new_row = df_new[df_new['timestamp'] == timestamp].iloc[0]
                    
                    # Use percentage-based change detection (0.01% threshold)
                    old_value = old_row['value']
                    new_value = new_row['value']
                    
                    if old_value == 0:
                        # Handle zero case: any non-zero new value is a change
                        value_changed = new_value != 0
                    else:
                        # Calculate percentage change
                        percent_change = abs((new_value - old_value) / old_value) * 100
                        value_changed = percent_change > 0.01  # 0.01% threshold
                    
                    # Check if value changed (price changes ignored)
                    if value_changed:
                        changed_timestamps.append(timestamp)
                        # Calculate percentage change for display
                        if old_value == 0:
                            display_percent = "∞%" if new_value != 0 else "0%"
                        else:
                            display_percent = f"{((new_value - old_value) / old_value) * 100:+.2f}%"
                        
                        change_info = {
                            'timestamp': timestamp,
                            'old_value': old_value,
                            'new_value': new_value,
                            'percent_change': display_percent
                        }
                        change_details.append(change_info)
            
            if new_timestamps - old_timestamps:
                # Merge and save
                df_combined = pd.concat([df_old, df_new]).drop_duplicates(subset=['timestamp']).reset_index(drop=True)
                # Sort by timestamp to maintain chronological order
                df_combined['timestamp'] = pd.to_datetime(df_combined['timestamp'])
                df_combined = df_combined.sort_values('timestamp').reset_index(drop=True)
                # Convert timestamp back to string format
                if resolution == '24h':
                    df_combined['timestamp'] = df_combined['timestamp'].dt.strftime('%Y-%m-%d 00:00:00')
                else:
                    df_combined['timestamp'] = df_combined['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
                df_combined.to_csv(filename, index=False)
                
                # Return structured data for summary table
                if changed_timestamps:
                    # Sort changes by timestamp (latest first) and return latest for summary
                    sorted_changes = sorted(change_details, key=lambda x: x['timestamp'], reverse=True)
                    return {
                        'status': 'new_data_with_changes',
                        'filename': filename,
                        'metric': metric,
                        'changes': sorted_changes[:1],  # Only latest change for summary
                        'change_count': len(changed_timestamps)
                    }, None
                else:
                    return {
                        'status': 'new_data',
                        'filename': filename, 
                        'metric': metric,
                        'changes': [],
                        'change_count': 0
                    }, None
            else:
                # No new timestamps
                if changed_timestamps:
                    # Sort changes by timestamp (latest first) and return latest for summary
                    sorted_changes = sorted(change_details, key=lambda x: x['timestamp'], reverse=True)
                    return {
                        'status': 'values_changed',
                        'filename': filename,
                        'metric': metric,
                        'changes': sorted_changes[:1],  # Only latest change for summary
                        'change_count': len(changed_timestamps)
                    }, None
                else:
                    return {
                        'status': 'no_change',
                        'filename': filename,
                        'metric': metric, 
                        'changes': [],
                        'change_count': 0
                    }, None
                
        except FileNotFoundError:
            # Create new file
            df_new.to_csv(filename, index=False)
            return {
                'status': 'new_file',
                'filename': filename,
                'metric': metric,
                'changes': [],
                'change_count': 0
            }, None
        
    except Exception as e:
        filename = generate_filename(metric['name'], metric['asset'], metric['resolution'], metric.get('subfield', ''))
        return {
            'status': 'error',
            'filename': filename,
            'metric': metric,
            'error': str(e),
            'changes': [],
            'change_count': 0
        }, None

def select_mode():
    """Interactive mode selection"""
    print("\n📋 SELECT FETCH MODE:")
    print("1. 🔄 Continuous Mode - Fetch past 5 days (for ongoing updates)")
    print("2. 🚀 First Run Mode - Fetch past 2100 days (for initial collection)")
    print()
    
    while True:
        try:
            choice = input("Enter your choice (1 or 2): ").strip()
            if choice == "1":
                return "continuous", CONTINUOUS_MODE_DAYS
            elif choice == "2":
                return "first_run", FIRST_RUN_MODE_DAYS
            else:
                print("❌ Please enter 1 or 2")
        except (KeyboardInterrupt, EOFError):
            print("\n👋 Goodbye!")
            exit(0)

def should_run_daily(current_time):
    """Check if daily strategies should run"""
    return current_time.hour == DAILY_HOUR and current_time.minute < DAILY_MINUTE_END

def should_run_hourly(current_time):
    """Check if hourly strategies should run"""
    return current_time.minute < HOURLY_MINUTE_END

def display_fetch_summary(results, strategy_type, current_time_str):
    """Display organized summary of fetch results"""
    print(f"\n📊 {strategy_type.upper()} FETCH SUMMARY - {current_time_str}")
    print("=" * 120)
    
    # Column headers
    print(f"   {'ENDPOINT NAME':<62} | {'STATUS':<12} | {'CHANGE':<25} | {'COUNT':<5}")
    print("-" * 120)
    
    # Process results
    for result_data, _ in results:
        metric = result_data['metric']
        status = result_data['status']
        changes = result_data['changes']
        change_count = result_data['change_count']
        
        # Format metric name for display
        metric_display = metric['name'].replace('/', '_')
        subfield_str = f"[{metric.get('subfield', '')}]" if metric.get('subfield', '') else ""
        asset_str = f"({metric['asset']})"
        
        full_name = f"{metric_display}{subfield_str} {asset_str}"
        name_col = f"{full_name:<60}"
        
        # Status icons and text
        if status == 'new_data_with_changes':
            status_col = f"✅📝 NEW+CHG   "
            if changes:
                change_col = f"{changes[0]['percent_change']:<25}"
            else:
                change_col = f"{'(details missing)':<25}"
            count_col = f"{change_count:<5}"
        elif status == 'new_data':
            status_col = f"✅ NEW       "
            change_col = f"{'No changes':<25}"
            count_col = f"{'0':<5}"
        elif status == 'values_changed':
            status_col = f"🔄 CHANGED   "
            if changes:
                change_col = f"{changes[0]['percent_change']:<25}"
            else:
                change_col = f"{'(details missing)':<25}"
            count_col = f"{change_count:<5}"
        elif status == 'no_change':
            status_col = f"⏭️ NO CHANGE "
            change_col = f"{'No changes':<25}"
            count_col = f"{'0':<5}"
        elif status == 'new_file':
            status_col = f"🆕 CREATED   "
            change_col = f"{'New file created':<25}"
            count_col = f"{'0':<5}"
        elif status == 'error':
            status_col = f"❌ ERROR     "
            change_col = f"{'See logs for details':<25}"
            count_col = f"{'0':<5}"
        else:
            status_col = f"❓ UNKNOWN   "
            change_col = f"{'Unknown status':<25}"
            count_col = f"{'0':<5}"
        
        print(f"   {name_col} | {status_col} | {change_col} | {count_col}")
    
    print("=" * 120)

# ============================================================================
# STATUS DASHBOARD
# ============================================================================

def display_endpoint_status(current_time_str, is_daily_run=False, is_hourly_run=False):
    """Display compact endpoint status dashboard with minimal RAM usage"""
    print(f"\n📊 ENDPOINT STATUS DASHBOARD - {current_time_str}")
    print("=" * 100)
    
    # Determine what's running
    if is_daily_run and is_hourly_run:
        running_info = "🌅📅 DAILY + HOURLY STRATEGIES - Running now"
    elif is_daily_run:
        running_info = "🌅 DAILY STRATEGIES - Running now"
    elif is_hourly_run:
        running_info = "⏰ HOURLY STRATEGIES - Running now"
    else:
        running_info = "💤 No strategies running"
    
    print(f"{running_info}")
    print("-" * 100)
    
    # Column headers
    print(f"   {'ENDPOINT NAME':<62} | {'LAST DATA':<20} | {'FETCH TIME':<10}")
    print("-" * 100)
    
    # Process all endpoints with minimal memory usage
    daily_count = len(DAILY_METRICS)
    hourly_count = len(HOURLY_METRICS)
    
    all_metrics = []
    if is_daily_run:  # Show daily metrics when daily strategies are running
        all_metrics.extend([(m, "🌅") for m in DAILY_METRICS])
    if is_hourly_run:  # Show hourly metrics when hourly strategies are running
        all_metrics.extend([(m, "⏰") for m in HOURLY_METRICS])
    
    # Display each endpoint status (one line per endpoint)
    for metric, type_icon in all_metrics:
        filename = generate_filename(metric['name'], metric['asset'], metric['resolution'], metric.get('subfield', ''))
        
        try:
            # Read only the last row for minimal RAM usage
            df = pd.read_csv(filename, usecols=['timestamp', 'fetch_time'])
            if not df.empty:
                last_data = df['timestamp'].iloc[-1]
                last_fetch = df['fetch_time'].iloc[-1]
                # Extract just time from fetch_time for compact display
                try:
                    fetch_time_obj = pd.to_datetime(last_fetch)
                    fetch_display = fetch_time_obj.strftime('%H:%M:%S')
                except:
                    fetch_display = last_fetch[-8:] if len(last_fetch) >= 8 else last_fetch
                status = "🟢"
            else:
                last_data = "No data"
                fetch_display = "Never"
                status = "🟡"
        except FileNotFoundError:
            last_data = "Missing"
            fetch_display = "Never"  
            status = "🔴"
        except Exception:
            last_data = "Error"
            fetch_display = "Error"
            status = "🟠"
        
        # Format metric name for display with proper alignment
        metric_display = metric['name'].replace('/', '_')
        subfield_str = f"[{metric.get('subfield', '')}]" if metric.get('subfield', '') else ""
        asset_str = f"({metric['asset']})"
        
        # Create aligned display with fixed column widths
        full_name = f"{metric_display}{subfield_str} {asset_str}"
        name_col = f"{full_name:<60}"  # 60 chars for name column
        data_col = f"{last_data:<20}"   # 20 chars for data column
        fetch_col = f"{fetch_display:<10}" # 10 chars for fetch time
        
        print(f"{status} {type_icon} {name_col} | {data_col} | {fetch_col}")
    
    print("=" * 100)

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    print("🚀 Simple Glassnode Data Fetcher")
    print("=" * 50)
    
    # Select mode
    mode, days = select_mode()
    
    print(f"\n📅 Mode: {mode.title()}")
    print(f"📊 Fetching past {days} days of data")
    print(f"📈 Daily metrics: {len(DAILY_METRICS)}")
    print(f"⏰ Hourly metrics: {len(HOURLY_METRICS)}")
    
    if mode == "first_run":
        # First run: Execute immediately for all strategies
        print("\n🚀 FIRST RUN MODE: Fetching all data immediately...")
        current_time_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Display dashboard before first run (shows all endpoints)
        display_endpoint_status(current_time_str, is_daily_run=True, is_hourly_run=True)
        
        print("\n📊 Fetching daily strategies...")
        print(f"Processing {len(DAILY_METRICS)} daily metrics...")
        print("🔄 Submitting tasks to thread pool...")
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_metric, metric, current_time_str, days): metric for metric in DAILY_METRICS}
            print(f"✅ {len(futures)} tasks submitted to thread pool")
            print("⏳ Waiting for task completion...")
            
            # Collect results for summary
            completed = 0
            results = []
            for future in as_completed(futures):
                completed += 1
                print(f"⏳ [{completed}/{len(DAILY_METRICS)}] Processing...")
                try:
                    # Add timeout to prevent indefinite hanging
                    result, df_tail = future.result(timeout=300)  # 5 minute timeout
                    results.append((result, df_tail))
                except TimeoutError:
                    metric_info = futures[future]
                    error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                    results.append(({
                        'status': 'error',
                        'filename': error_name,
                        'metric': metric_info,
                        'error': 'Timeout - Task took longer than 5 minutes',
                        'changes': [],
                        'change_count': 0
                    }, None))
                except Exception as e:
                    metric_info = futures[future]
                    error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                    results.append(({
                        'status': 'error',
                        'filename': error_name,
                        'metric': metric_info,
                        'error': str(e),
                        'changes': [],
                        'change_count': 0
                    }, None))
            
            # Display organized summary
            display_fetch_summary(results, "Daily", current_time_str)
        
        print("\n⏰ Fetching hourly strategies...")
        print(f"Processing {len(HOURLY_METRICS)} hourly metrics...")
        print("🔄 Submitting tasks to thread pool...")
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_metric, metric, current_time_str, days): metric for metric in HOURLY_METRICS}
            print(f"✅ {len(futures)} tasks submitted to thread pool")
            print("⏳ Waiting for task completion...")
            
            # Collect results for summary
            completed = 0
            results = []
            for future in as_completed(futures):
                completed += 1
                print(f"⏳ [{completed}/{len(HOURLY_METRICS)}] Processing...")
                try:
                    # Add timeout to prevent indefinite hanging
                    result, df_tail = future.result(timeout=300)  # 5 minute timeout
                    results.append((result, df_tail))
                except TimeoutError:
                    metric_info = futures[future]
                    error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                    results.append(({
                        'status': 'error',
                        'filename': error_name,
                        'metric': metric_info,
                        'error': 'Timeout - Task took longer than 5 minutes',
                        'changes': [],
                        'change_count': 0
                    }, None))
                except Exception as e:
                    metric_info = futures[future]
                    error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                    results.append(({
                        'status': 'error',
                        'filename': error_name,
                        'metric': metric_info,
                        'error': str(e),
                        'changes': [],
                        'change_count': 0
                    }, None))
            
            # Display organized summary
            display_fetch_summary(results, "Hourly", current_time_str)
        
        print("\n✅ First run completed! Use Continuous Mode for ongoing updates.")
        
    else:
        # Continuous mode: Run on schedule
        print("\n🔄 CONTINUOUS MODE: Running on schedule...")
        print(f"📅 Daily strategies: {DAILY_HOUR:02d}:00-{DAILY_HOUR:02d}:{DAILY_MINUTE_END-1:02d} every day (at :{SCHEDULE_SECOND:02d} seconds)")
        print(f"⏰ Hourly strategies: 00-{HOURLY_MINUTE_END-1:02d} minutes every hour (at :{SCHEDULE_SECOND:02d} seconds)")
        print("-" * 50)
        
        while True:
            current_time = datetime.datetime.now()
            current_time_str = current_time.strftime('%Y-%m-%d %H:%M:%S')
            
            # Check daily strategies
            if should_run_daily(current_time):
                if current_time.second == SCHEDULE_SECOND:
                    # Check if hourly strategies also run at this time
                    is_hourly_too = should_run_hourly(current_time)
                    display_endpoint_status(current_time_str, is_daily_run=True, is_hourly_run=is_hourly_too)
                    
                    print(f"\n🌅 Daily strategies at {current_time_str}")
                    print(f"Processing {len(DAILY_METRICS)} daily metrics...")
                    with ThreadPoolExecutor(max_workers=5) as executor:
                        futures = {executor.submit(fetch_metric, metric, current_time_str, days): metric for metric in DAILY_METRICS}
                        
                        # Collect results for summary
                        completed = 0
                        results = []
                        for future in as_completed(futures):
                            completed += 1
                            print(f"⏳ [{completed}/{len(DAILY_METRICS)}] Processing...")
                            try:
                                result, df_tail = future.result(timeout=300)  # 5 minute timeout
                                results.append((result, df_tail))
                            except TimeoutError:
                                metric_info = futures[future]
                                error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                                results.append(({
                                    'status': 'error',
                                    'filename': error_name,
                                    'metric': metric_info,
                                    'error': 'Timeout',
                                    'changes': [],
                                    'change_count': 0
                                }, None))
                            except Exception as e:
                                metric_info = futures[future]
                                error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                                results.append(({
                                    'status': 'error',
                                    'filename': error_name,
                                    'metric': metric_info,
                                    'error': str(e),
                                    'changes': [],
                                    'change_count': 0
                                }, None))
                        
                        # Display organized summary
                        display_fetch_summary(results, "Daily", current_time_str)
                    time.sleep(1)
                else:
                    time.sleep(0.1)
            
            # Check hourly strategies  
            if should_run_hourly(current_time):
                if current_time.second == SCHEDULE_SECOND:
                    # Only show dashboard if daily strategies didn't already run
                    if not should_run_daily(current_time):
                        display_endpoint_status(current_time_str, is_daily_run=False, is_hourly_run=True)
                    
                    print(f"\n⏰ Hourly strategies at {current_time_str}")
                    print(f"Processing {len(HOURLY_METRICS)} hourly metrics...")
                    with ThreadPoolExecutor(max_workers=5) as executor:
                        futures = {executor.submit(fetch_metric, metric, current_time_str, days): metric for metric in HOURLY_METRICS}
                        
                        # Collect results for summary
                        completed = 0
                        results = []
                        for future in as_completed(futures):
                            completed += 1
                            print(f"⏳ [{completed}/{len(HOURLY_METRICS)}] Processing...")
                            try:
                                result, df_tail = future.result(timeout=300)  # 5 minute timeout
                                results.append((result, df_tail))
                            except TimeoutError:
                                metric_info = futures[future]
                                error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                                results.append(({
                                    'status': 'error',
                                    'filename': error_name,
                                    'metric': metric_info,
                                    'error': 'Timeout',
                                    'changes': [],
                                    'change_count': 0
                                }, None))
                            except Exception as e:
                                metric_info = futures[future]
                                error_name = generate_filename(metric_info['name'], metric_info['asset'], metric_info['resolution'], metric_info.get('subfield', ''))
                                results.append(({
                                    'status': 'error',
                                    'filename': error_name,
                                    'metric': metric_info,
                                    'error': str(e),
                                    'changes': [],
                                    'change_count': 0
                                }, None))
                        
                        # Display organized summary
                        display_fetch_summary(results, "Hourly", current_time_str)
                    time.sleep(1)
                else:
                    time.sleep(0.1)
            else:
                time.sleep(60)  # Sleep when not in execution window

if __name__ == "__main__":
    main() 