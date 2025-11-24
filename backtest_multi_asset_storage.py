"""
Multi-Asset Backtesting - Persistent Storage Module

This module handles saving and loading of multi-asset optimization results
to allow resuming sessions without re-running expensive computations.
"""

import os
import pickle
import json
import pandas as pd
from datetime import datetime
import gzip
import shutil


def create_results_directory(config=None):
    """Create a descriptive timestamped directory for storing results."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_dir = "saved_results"
    
    # Create descriptive name from config
    if config:
        # Clean endpoint name
        endpoint = config.get('FACTOR_ENDPOINT', 'unknown').replace('/', '_').replace('\\', '_')
        column = config.get('FACTOR_COLUMN', 'value')
        mode = config.get('MODE', 'zscore')
        timeframe = config.get('TIMEFRAME', '24h')
        strategy_type = config.get('STRATEGY_TYPE', '01')
        trade_style = config.get('TRADE_STYLE', 'momentum')
        
        # Create descriptive name: endpoint_column_mode_timeframe_strategy_timestamp
        session_name = f"{endpoint}_{column}_{mode}_{timeframe}_{trade_style}{strategy_type}_{timestamp}"
    else:
        session_name = f"multi_asset_{timestamp}"
    
    results_dir = os.path.join(base_dir, session_name)
    
    os.makedirs(results_dir, exist_ok=True)
    os.makedirs(os.path.join(results_dir, "optimization"), exist_ok=True)
    os.makedirs(os.path.join(results_dir, "best_strategies"), exist_ok=True)
    os.makedirs(os.path.join(results_dir, "data"), exist_ok=True)
    
    return results_dir


def save_multi_asset_results(all_results, data_dict, config, assets, selected_strategies=None):
    """
    Save complete multi-asset optimization results to disk.
    
    Args:
        all_results: Dict of optimization results per asset
        data_dict: Dict of price/indicator data per asset
        config: Configuration dictionary
        assets: List of asset names
        selected_strategies: Dict of selected strategies per asset (optional)
    
    Returns:
        str: Path to saved results directory
    """
    print("\n💾 SAVING MULTI-ASSET RESULTS...")
    print("=" * 50)
    
    results_dir = create_results_directory(config)
    
    # 1. Save configuration
    config_path = os.path.join(results_dir, "config.json")
    # Convert numpy arrays to lists for JSON serialization
    config_json = config.copy()
    for key, value in config_json.items():
        if hasattr(value, 'tolist'):  # numpy array
            config_json[key] = value.tolist()
        elif hasattr(value, '__len__') and not isinstance(value, str):
            try:
                config_json[key] = list(value)
            except:
                config_json[key] = str(value)
    
    with open(config_path, 'w') as f:
        json.dump(config_json, f, indent=2, default=str)
    print(f"✅ Saved config: {os.path.basename(config_path)}")
    
    # 2. Save optimization results (all strategies per asset)
    total_strategies = 0
    for asset in assets:
        if asset in all_results and all_results[asset] is not None:
            asset_results = all_results[asset]
            
            # Save optimization results table
            opt_path = os.path.join(results_dir, "optimization", f"{asset}_results.csv")
            asset_results['results'].to_csv(opt_path, index=False)
            
            # Save best 50 strategies' full backtest data (compressed)
            best_strategies = asset_results['results'].head(50)
            best_data = {}
            
            for idx, row in best_strategies.iterrows():
                window, threshold = row['window'], row['threshold']
                strategy_key = f"momentum_01_value_zscore_{window:.1f}_{threshold:.1f}"
                
                if strategy_key in asset_results['backtest_dfs']:
                    best_data[f"strategy_{idx}"] = {
                        'params': {'window': window, 'threshold': threshold, 'sr': row['sr']},
                        'backtest_df': asset_results['backtest_dfs'][strategy_key]
                    }
            
            # Save compressed
            best_path = os.path.join(results_dir, "best_strategies", f"{asset}_best.pkl.gz")
            with gzip.open(best_path, 'wb') as f:
                pickle.dump(best_data, f)
            
            total_strategies += len(asset_results['results'])
            print(f"✅ Saved {asset}: {len(asset_results['results'])} strategies, top 50 detailed")
    
    # 3. Save essential data (for walk-forward analysis)
    data_summary = {}
    for asset in assets:
        if asset in data_dict:
            asset_data = data_dict[asset]
            
            # Save only essential dataframes (compressed)
            essential_data = {
                'initial_df': asset_data['initial_df'],
                'walk_forward_df': asset_data['walk_forward_df'],
                'combined_df_full': asset_data['combined_df_full'],
                'initial_bnh_metrics': asset_data['initial_bnh_metrics'],
                'walk_forward_bnh_metrics': asset_data['walk_forward_bnh_metrics'],
                # Add multi-factor DataFrames (may be None)
                'initial_multi_factor_df': asset_data.get('initial_multi_factor_df'),
                'walk_forward_multi_factor_df': asset_data.get('walk_forward_multi_factor_df'),
                'combined_multi_factor_df': asset_data.get('combined_multi_factor_df')
            }
            
            data_path = os.path.join(results_dir, "data", f"{asset}_data.pkl.gz")
            with gzip.open(data_path, 'wb') as f:
                pickle.dump(essential_data, f)
            
            data_summary[asset] = {
                'data_points': len(asset_data['combined_df_full']),
                'date_range': f"{asset_data['combined_df_full'].index[0]} to {asset_data['combined_df_full'].index[-1]}"
            }
    
    # 4. Save selected strategies (if any)
    if selected_strategies:
        selected_path = os.path.join(results_dir, "selected_strategies.json")
        with open(selected_path, 'w') as f:
            json.dump(selected_strategies, f, indent=2)
        print(f"✅ Saved selected strategies: {len(selected_strategies)} assets")
    
    # 5. Save metadata with configuration details
    metadata = {
        'timestamp': datetime.now().isoformat(),
        'assets': assets,
        'total_strategies': total_strategies,
        'data_summary': data_summary,
        'has_selected_strategies': selected_strategies is not None,
        # Add configuration details for easy identification
        'config_summary': {
            'endpoint': config.get('FACTOR_ENDPOINT', 'unknown'),
            'column': config.get('FACTOR_COLUMN', 'value'),
            'mode': config.get('MODE', 'zscore'),
            'timeframe': config.get('TIMEFRAME', '24h'),
            'strategy_type': config.get('STRATEGY_TYPE', '01'),
            'trade_style': config.get('TRADE_STYLE', 'momentum'),
            'transformation': config.get('TRANSFORMATION', ''),
            'multi_factor': config.get('MULTI_FACTOR', 'off'),
            'delay_enabled': config.get('ENABLE_DELAY', False),
            'delay_time': config.get('DELAY_TIME', 0)
        }
    }
    
    metadata_path = os.path.join(results_dir, "metadata.json")
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Calculate directory size
    total_size = get_directory_size(results_dir)
    
    print(f"✅ Saved complete results to: {results_dir}")
    print(f"📊 Total strategies saved: {total_strategies}")
    print(f"💾 Storage used: {total_size:.1f} MB")
    print(f"🎯 Access this session anytime with: Load Results > {os.path.basename(results_dir)}")
    
    return results_dir


def list_saved_results():
    """List all saved multi-asset results."""
    base_dir = "saved_results"
    if not os.path.exists(base_dir):
        return []
    
    saved_sessions = []
    for item in os.listdir(base_dir):
        session_path = os.path.join(base_dir, item)
        if os.path.isdir(session_path) and (item.startswith('multi_asset_') or '_' in item):
            metadata_path = os.path.join(session_path, "metadata.json")
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                size_mb = get_directory_size(session_path)
                
                saved_sessions.append({
                    'name': item,
                    'path': session_path,
                    'timestamp': metadata['timestamp'],
                    'assets': metadata['assets'],
                    'total_strategies': metadata['total_strategies'],
                    'size_mb': size_mb,
                    'has_selected': metadata.get('has_selected_strategies', False),
                    'config_summary': metadata.get('config_summary', {})
                })
    
    # Sort by timestamp (newest first)
    saved_sessions.sort(key=lambda x: x['timestamp'], reverse=True)
    return saved_sessions


def load_multi_asset_results(session_path):
    """
    Load saved multi-asset optimization results.
    
    Args:
        session_path: Path to saved results directory
    
    Returns:
        tuple: (all_results, data_dict, config, metadata, selected_strategies)
    """
    print(f"\n📂 LOADING SAVED RESULTS: {os.path.basename(session_path)}")
    print("=" * 60)
    
    # Load metadata
    metadata_path = os.path.join(session_path, "metadata.json")
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
    
    # Load config
    config_path = os.path.join(session_path, "config.json")
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Load optimization results
    all_results = {}
    opt_dir = os.path.join(session_path, "optimization")
    best_dir = os.path.join(session_path, "best_strategies")
    
    for asset in metadata['assets']:
        opt_file = os.path.join(opt_dir, f"{asset}_results.csv")
        best_file = os.path.join(best_dir, f"{asset}_best.pkl.gz")
        
        if os.path.exists(opt_file):
            # Load optimization results
            results_df = pd.read_csv(opt_file)
            
            # Load best strategies' backtest data
            backtest_dfs = {}
            if os.path.exists(best_file):
                with gzip.open(best_file, 'rb') as f:
                    best_data = pickle.load(f)
                
                for strategy_id, strategy_data in best_data.items():
                    params = strategy_data['params']
                    window, threshold = params['window'], params['threshold']
                    key = f"momentum_01_value_zscore_{window:.1f}_{threshold:.1f}"
                    backtest_dfs[key] = strategy_data['backtest_df']
            
            all_results[asset] = {
                'results': results_df,
                'backtest_dfs': backtest_dfs
            }
            print(f"✅ Loaded {asset}: {len(results_df)} strategies, {len(backtest_dfs)} detailed")
    
    # Load data
    data_dict = {}
    data_dir = os.path.join(session_path, "data")
    
    for asset in metadata['assets']:
        data_file = os.path.join(data_dir, f"{asset}_data.pkl.gz")
        if os.path.exists(data_file):
            with gzip.open(data_file, 'rb') as f:
                data_dict[asset] = pickle.load(f)
    
    # Load selected strategies (if any)
    selected_strategies = None
    selected_path = os.path.join(session_path, "selected_strategies.json")
    if os.path.exists(selected_path):
        with open(selected_path, 'r') as f:
            selected_strategies = json.load(f)
    
    print(f"📊 Loaded {len(all_results)} assets with {metadata['total_strategies']} total strategies")
    print(f"💾 Session size: {get_directory_size(session_path):.1f} MB")
    
    return all_results, data_dict, config, metadata, selected_strategies


def get_directory_size(path):
    """Calculate directory size in MB."""
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            try:
                total_size += os.path.getsize(filepath)
            except OSError:
                pass
    return total_size / (1024 * 1024)  # Convert to MB


def delete_saved_results(session_path):
    """Delete a saved results session."""
    if os.path.exists(session_path):
        shutil.rmtree(session_path)
        print(f"🗑️ Deleted session: {os.path.basename(session_path)}")
        return True
    return False


def parse_session_name(session_name):
    """Parse session name to extract configuration details."""
    try:
        # Format: endpoint_column_mode_timeframe_tradestylestrategy_timestamp
        # Example: market_price_usd_close_value_zscore_24h_momentum01_20250728_153920
        parts = session_name.split('_')
        
        if len(parts) >= 6:
            # Find timestamp (last 2 parts: date_time)
            if len(parts[-1]) == 6 and len(parts[-2]) == 8:  # HHMMSS and YYYYMMDD
                config_parts = parts[:-2]  # Remove timestamp
                
                if len(config_parts) >= 5:
                    # Extract components
                    endpoint = '_'.join(config_parts[:-4])  # Everything before last 4 parts
                    column = config_parts[-4]
                    mode = config_parts[-3]
                    timeframe = config_parts[-2]
                    strategy_part = config_parts[-1]
                    
                    # Extract trade style and strategy type from last part
                    # momentum01 -> momentum, 01
                    if strategy_part.endswith(('01', '02', '03', '04')):
                        trade_style = strategy_part[:-2]
                        strategy_type = strategy_part[-2:]
                    else:
                        trade_style = strategy_part
                        strategy_type = '??'
                    
                    return {
                        'endpoint': endpoint.replace('_', '/'),
                        'column': column,
                        'mode': mode,
                        'timeframe': timeframe,
                        'trade_style': trade_style,
                        'strategy_type': strategy_type
                    }
    except:
        pass
    
    return None


def show_saved_results_menu():
    """Show interactive menu for saved results."""
    saved_sessions = list_saved_results()
    
    if not saved_sessions:
        print("📭 No saved results found")
        print("💡 Run a multi-asset optimization first to create saved results")
        return None
    
    print("\n💾 SAVED MULTI-ASSET RESULTS")
    print("=" * 50)
    
    for i, session in enumerate(saved_sessions):
        timestamp = datetime.fromisoformat(session['timestamp'])
        formatted_time = timestamp.strftime('%Y-%m-%d %H:%M')
        
        session_name = session['name']
        
        print(f"{i+1:2d}. {session_name}")
        print(f"    📅 {formatted_time}")
        
        # Show configuration details (prefer metadata over name parsing)
        config_details = session.get('config_summary', {})
        if not config_details:
            # Fallback to parsing session name for older sessions
            config_details = parse_session_name(session_name)
        
        if config_details:
            endpoint = config_details.get('endpoint', 'unknown')
            column = config_details.get('column', 'value')
            mode = config_details.get('mode', 'zscore')
            timeframe = config_details.get('timeframe', '24h')
            trade_style = config_details.get('trade_style', 'momentum')
            strategy_type = config_details.get('strategy_type', '01')
            
            print(f"    📈 {endpoint} → {column} → {mode}")
            print(f"    ⏰ {timeframe} | {trade_style}{strategy_type}", end='')
            
            # Add additional indicators
            if config_details.get('transformation'):
                print(f" | Trans: {config_details['transformation']}", end='')
            if config_details.get('multi_factor') == 'on':
                print(f" | Multi-Factor", end='')
            if config_details.get('delay_enabled'):
                print(f" | Delay: {config_details.get('delay_time', 0)}min", end='')
            print()
        
        print(f"    🎯 {len(session['assets'])} assets: {', '.join(session['assets'][:3])}{' ...' if len(session['assets']) > 3 else ''}")
        print(f"    📊 {session['total_strategies']} strategies | 💾 {session['size_mb']:.1f} MB")
        if session['has_selected']:
            print(f"    ✅ Has selected strategies")
        print()
    
    print("Options:")
    print("L: Load a session")
    print("D: Delete a session") 
    print("Q: Quit")
    
    choice = input("\nEnter choice: ").strip().upper()
    
    if choice == 'L':
        session_num = input(f"Enter session number (1-{len(saved_sessions)}): ").strip()
        try:
            session_idx = int(session_num) - 1
            if 0 <= session_idx < len(saved_sessions):
                return saved_sessions[session_idx]['path']
            else:
                print("❌ Invalid session number")
        except ValueError:
            print("❌ Invalid input")
    
    elif choice == 'D':
        session_num = input(f"Enter session number to delete (1-{len(saved_sessions)}): ").strip()
        try:
            session_idx = int(session_num) - 1
            if 0 <= session_idx < len(saved_sessions):
                session = saved_sessions[session_idx]
                confirm = input(f"Delete '{session['name']}'? (y/N): ").strip().lower()
                if confirm == 'y':
                    delete_saved_results(session['path'])
                    return show_saved_results_menu()  # Show menu again
            else:
                print("❌ Invalid session number")
        except ValueError:
            print("❌ Invalid input")
    
    return None 