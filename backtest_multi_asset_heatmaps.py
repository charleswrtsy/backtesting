"""
Multi-Asset Backtesting - Heatmap Module

This module contains all heatmap generation and viewing functionality,
including single asset, comparison, and navigation modes.
"""

import pandas as pd
import matplotlib.pyplot as plt
from backtest.backtest_heatmap import plot_heatmap


def create_multi_asset_heatmaps(all_results, config):
    """Create interactive heatmap viewer with navigation and comparison features."""
    print("\n📊 Creating interactive multi-asset heatmap viewer...")
    
    assets = list(all_results.keys())
    n_assets = len(assets)
    
    if n_assets == 0:
        print("❌ No assets to display")
        return
    
    print(f"✅ Loaded {n_assets} assets: {', '.join(assets)}")
    print("\n🎯 INTERACTIVE HEATMAP VIEWER")
    print("=" * 60)
    print("Options:")
    print("1: View single asset heatmap (full size, same as single-asset mode)")
    print("2: Compare two assets side-by-side")
    print("3: Navigate through all assets with next/previous")
    print("4: Skip heatmap viewing...")
    print("5: Generate all heatmaps & create scrollable web page 🌐")
    print("=" * 60)
    
    try:
        view_choice = int(input("Choose viewing option (1, 2, 3, 4, or 5): "))
        
        if view_choice == 1:
            # Single asset full-size view
            _show_single_asset_heatmap_menu(all_results, config, assets)
            print("\n✅ Single asset heatmap viewing completed!")
            
        elif view_choice == 2:
            # Side-by-side comparison
            _show_comparison_heatmaps(all_results, config, assets)
            print("\n✅ Side-by-side comparison completed!")
            
        elif view_choice == 3:
            # Navigation mode
            _show_navigation_heatmaps(all_results, config, assets)
            print("\n✅ Navigation mode completed!")
            
        elif view_choice == 4:
            print("⏭️ Skipping heatmap viewing...")
            print("📊 Proceeding directly to next options.")
            
        elif view_choice == 5:
            # Import here to avoid circular imports
            from .backtest_multi_asset_html import generate_all_heatmaps_html
            generate_all_heatmaps_html(all_results, config, assets)
            print("\n✅ Web gallery generation completed!")
            print("📂 You can now browse the heatmaps in your browser.")
            
        else:
            print("❌ Invalid choice, skipping heatmap viewing...")
            
    except ValueError:
        print("❌ Invalid input, skipping heatmap viewing...")


def _show_single_asset_heatmap_menu(all_results, config, assets):
    """Show menu to select single asset for full-size heatmap."""
    print(f"\n📊 SELECT ASSET FOR FULL-SIZE HEATMAP:")
    for i, asset in enumerate(assets):
        results_df = all_results[asset]['results']
        best_sr = results_df['sr'].max() if len(results_df) > 0 else 0
        print(f"   {i+1}: {asset:<6} (Best SR: {best_sr:.3f})")
    
    try:
        choice = int(input(f"Enter asset number (1-{len(assets)}): ")) - 1
        if 0 <= choice < len(assets):
            selected_asset = assets[choice]
            _create_single_asset_heatmap(all_results[selected_asset], selected_asset, config)
        else:
            print("❌ Invalid choice")
    except ValueError:
        print("❌ Invalid input")


def _show_comparison_heatmaps(all_results, config, assets):
    """Show two assets side-by-side for comparison."""
    if len(assets) < 2:
        print("❌ Need at least 2 assets for comparison")
        return
    
    print(f"\n🔄 SELECT TWO ASSETS FOR COMPARISON:")
    for i, asset in enumerate(assets):
        results_df = all_results[asset]['results']
        best_sr = results_df['sr'].max() if len(results_df) > 0 else 0
        print(f"   {i+1}: {asset:<6} (Best SR: {best_sr:.3f})")
    
    try:
        choice1 = int(input(f"Enter first asset number (1-{len(assets)}): ")) - 1
        choice2 = int(input(f"Enter second asset number (1-{len(assets)}): ")) - 1
        
        if 0 <= choice1 < len(assets) and 0 <= choice2 < len(assets) and choice1 != choice2:
            asset1, asset2 = assets[choice1], assets[choice2]
            _create_comparison_heatmaps(all_results[asset1], all_results[asset2], asset1, asset2, config)
        else:
            print("❌ Invalid choices or same asset selected twice")
    except ValueError:
        print("❌ Invalid input")


def _show_navigation_heatmaps(all_results, config, assets):
    """Navigate through all assets with next/previous."""
    current_index = 0
    
    while True:
        current_asset = assets[current_index]
        print(f"\n📊 Showing heatmap for {current_asset} ({current_index + 1}/{len(assets)})")
        
        # Show current heatmap
        _create_single_asset_heatmap(all_results[current_asset], current_asset, config)
        
        print(f"\n🧭 NAVIGATION:")
        print(f"   Current: {current_asset} ({current_index + 1}/{len(assets)})")
        print(f"   n: Next asset")
        print(f"   p: Previous asset") 
        print(f"   g: Go to specific asset")
        print(f"   q: Quit navigation")
        
        try:
            nav_choice = input("Enter navigation choice (n/p/g/q): ").strip().lower()
            
            if nav_choice == 'n':
                current_index = (current_index + 1) % len(assets)
            elif nav_choice == 'p':
                current_index = (current_index - 1) % len(assets)
            elif nav_choice == 'g':
                for i, asset in enumerate(assets):
                    print(f"   {i+1}: {asset}")
                choice = int(input(f"Enter asset number (1-{len(assets)}): ")) - 1
                if 0 <= choice < len(assets):
                    current_index = choice
                else:
                    print("❌ Invalid choice")
            elif nav_choice == 'q':
                print("✅ Exiting navigation mode")
                break
            else:
                print("❌ Invalid choice")
                
        except ValueError:
            print("❌ Invalid input")


def _create_single_asset_heatmap(asset_results, asset_name, config):
    """Create full-size heatmap for single asset (same format as single-asset mode)."""
    results_df = asset_results['results']
    
    if len(results_df) == 0:
        print(f"❌ No data for {asset_name}")
        return
    
    # Create heatmap data (same logic as single-asset mode)
    if config['TRANSFORMATION']:
        # Use first transformation window for simplicity
        trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
        filtered_df = results_df[results_df['transformation_window'] == trans_win]
        if len(filtered_df) > 0:
            data_table = filtered_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
            title = (
                f'Multi-Asset Heatmap (Trans Window: {trans_win}) - {asset_name}, {config["TIMEFRAME"]}, '
                f'{config["TRADE_STYLE"]} {config["STRATEGY_TYPE"]}, {config["FACTOR_ENDPOINT"]}, '
                f'Mode: {config["MODE"]}, Net of Fees'
            )
            print(f"\n📊 {asset_name} - Sharpe Ratio Heatmap Data:")
            print(data_table)
            plot_heatmap(data_table, title, config['TIMEFRAME'])
        else:
            print(f"❌ No data for {asset_name} with transformation window {trans_win}")
    else:
        data_table = results_df.pivot_table(
            index='window', columns='threshold', values='sr', aggfunc='mean'
        )
        title = (
            f'Multi-Asset Heatmap - {asset_name}, {config["TIMEFRAME"]}, '
            f'{config["TRADE_STYLE"]} {config["STRATEGY_TYPE"]}, {config["FACTOR_ENDPOINT"]}, '
            f'Mode: {config["MODE"]}, Net of Fees'
        )
        
        print(f"\n📊 {asset_name} - Sharpe Ratio Heatmap Data:")
        print(data_table)
        plot_heatmap(data_table, title, config['TIMEFRAME'])


def _create_comparison_heatmaps(asset1_results, asset2_results, asset1_name, asset2_name, config):
    """Create side-by-side comparison heatmaps for two assets."""
    print(f"\n📊 Creating comparison heatmaps: {asset1_name} vs {asset2_name}")
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 8))
    
    for i, (asset_results, asset_name, ax) in enumerate([
        (asset1_results, asset1_name, ax1),
        (asset2_results, asset2_name, ax2)
    ]):
        results_df = asset_results['results']
        
        if len(results_df) == 0:
            ax.text(0.5, 0.5, f"No data for {asset_name}", 
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title(f"{asset_name} - No Data")
            continue
        
        # Create pivot table for heatmap
        if config['TRANSFORMATION']:
            trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
            filtered_df = results_df[results_df['transformation_window'] == trans_win]
            if len(filtered_df) > 0:
                data_table = filtered_df.pivot_table(
                    index='window', columns='threshold', values='sr', aggfunc='mean'
                )
            else:
                ax.text(0.5, 0.5, f"No data for {asset_name}\nwith trans window {trans_win}", 
                       ha='center', va='center', transform=ax.transAxes)
                ax.set_title(f"{asset_name} - No Data")
                continue
        else:
            data_table = results_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
        
        # Create heatmap
        im = ax.imshow(data_table.values, cmap='RdYlGn', aspect='auto')
        
        # Set labels
        ax.set_xticks(range(len(data_table.columns)))
        ax.set_xticklabels([f"{x:.1f}" for x in data_table.columns])
        ax.set_yticks(range(len(data_table.index)))
        ax.set_yticklabels([f"{int(y)}" for y in data_table.index])
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Sharpe Ratio')
        
        # Set title and labels
        best_sr = results_df['sr'].max()
        ax.set_title(f"{asset_name} - Sharpe Ratio Heatmap\nBest SR: {best_sr:.3f}")
        ax.set_xlabel('Threshold')
        ax.set_ylabel('Window')
        
        # Add text annotations for values
        for i in range(len(data_table.index)):
            for j in range(len(data_table.columns)):
                text = ax.text(j, i, f"{data_table.iloc[i, j]:.2f}",
                             ha="center", va="center", color="black", fontsize=8)
    
    plt.tight_layout()
    plt.suptitle(f"Multi-Asset Heatmap Comparison: {asset1_name} vs {asset2_name}", 
                 fontsize=16, y=0.98)
    
    try:
        plt.show()
    except Exception as e:
        print(f"Error displaying comparison heatmaps: {e}")
        plt.savefig(f'comparison_heatmap_{asset1_name}_vs_{asset2_name}.png', dpi=300, bbox_inches='tight')
        print(f"Comparison heatmap saved as comparison_heatmap_{asset1_name}_vs_{asset2_name}.png")
    
    plt.close()


def save_asset_heatmap_image(asset_results, asset_name, config, output_dir):
    """Save heatmap as image file for web gallery."""
    import os
    
    results_df = asset_results['results']
    
    if len(results_df) == 0:
        print(f"      ⚠️ No data for {asset_name}, skipping...")
        return None
    
    # Create heatmap data
    if config['TRANSFORMATION']:
        trans_win = config['TRANSFORMATION_WINDOW_LIST'][0]
        filtered_df = results_df[results_df['transformation_window'] == trans_win]
        if len(filtered_df) > 0:
            data_table = filtered_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
            title_suffix = f" (Trans Window: {trans_win})"
        else:
            print(f"      ⚠️ No transformation data for {asset_name}, skipping...")
            return None
    else:
        data_table = results_df.pivot_table(
            index='window', columns='threshold', values='sr', aggfunc='mean'
        )
        title_suffix = ""
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Create heatmap
    im = ax.imshow(data_table.values, cmap='RdYlGn', aspect='auto')
    
    # Set labels
    ax.set_xticks(range(len(data_table.columns)))
    ax.set_xticklabels([f"{x:.1f}" for x in data_table.columns])
    ax.set_yticks(range(len(data_table.index)))
    ax.set_yticklabels([f"{int(y)}" for y in data_table.index])
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Sharpe Ratio', fontsize=12)
    
    # Get best strategy info
    best_result = results_df.iloc[0]
    best_sr = best_result['sr']
    best_window = best_result['window']
    best_threshold = best_result['threshold']
    
    # Set title
    title = (f"{asset_name} - Sharpe Ratio Heatmap{title_suffix}\n"
             f"Best: Window={best_window:.0f}, Threshold={best_threshold:.1f}, SR={best_sr:.3f}")
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel('Threshold', fontsize=12)
    ax.set_ylabel('Window', fontsize=12)
    
    # Add text annotations for values (smaller font for web)
    for i in range(len(data_table.index)):
        for j in range(len(data_table.columns)):
            text = ax.text(j, i, f"{data_table.iloc[i, j]:.2f}",
                         ha="center", va="center", color="black", fontsize=7)
    
    # Save image
    image_filename = f"heatmap_{asset_name.lower()}.png"
    image_path = os.path.join(output_dir, image_filename)
    plt.savefig(image_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"      ✅ Saved: {image_filename}")
    return image_path 