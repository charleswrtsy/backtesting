# This file makes 'backtest' a package 

# Core modules
from .backtest_main import main as backtest_main
from .backtest_multi_asset import run_multi_asset_backtests
from .backtest_multi_asset_optimization import run_multi_asset_optimization_comparison

# Storage modules (for persistent results)
from .backtest_multi_asset_storage import (
    save_multi_asset_results, load_multi_asset_results, 
    list_saved_results, show_saved_results_menu
)