"""
Plateau Detection Integration for Single-Asset Mode

This module adds plateau detection to your single-asset backtesting workflow.
Simply import and call the functions to add automated plateau analysis.
"""

import numpy as np
import pandas as pd
from scipy import ndimage

class SingleModePlateauDetector:
    """Plateau detector specifically for single-asset backtesting mode."""
    
    def __init__(self, sharpe_threshold=0.8, stability_threshold=0.1, 
                 stability_windows=None, window_weights=None):
        self.sharpe_threshold = sharpe_threshold
        self.stability_threshold = stability_threshold
        
        # Default stability windows and weights (optimized for 39×40 grid)
        self.stability_windows = stability_windows or [3, 5, 7]
        self.window_weights = window_weights or {3: 0.45, 5: 0.35, 7: 0.20}
        
        # Validate weights sum to 1.0
        if abs(sum(self.window_weights.values()) - 1.0) > 0.001:
            raise ValueError(f"Window weights must sum to 1.0, got {sum(self.window_weights.values())}")
    
    def analyze_single_asset_results(self, result_df, asset_name, config):
        """
        Analyze single-asset optimization results for plateaus.
        
        Args:
            result_df: DataFrame with optimization results (from Mode 1)
            asset_name: Name of the asset (e.g., 'BTC')
            config: Configuration dictionary with strategy details
        
        Returns:
            Dictionary with plateau analysis results
        """
        print(f"\nPLATEAU ANALYSIS: {asset_name}")
        print("=" * 50)
        
        if len(result_df) == 0:
            print(f"❌ No results to analyze")
            return None
        
        # Create heatmap data (same as your existing system)
        if config.get('TRANSFORMATION'):
            # Handle transformation case
            trans_win = config.get('TRANSFORMATION_WINDOW_LIST', [1])[0]
            filtered_df = result_df[result_df['transformation_window'] == trans_win]
            if len(filtered_df) == 0:
                filtered_df = result_df
        else:
            filtered_df = result_df
        
        # Create pivot table for heatmap
        try:
            data_table = filtered_df.pivot_table(
                index='window', columns='threshold', values='sr', aggfunc='mean'
            )
        except Exception as e:
            print(f"❌ Error creating heatmap data: {e}")
            return None
        
        print(f"📊 Heatmap dimensions: {data_table.shape}")
        print(f"🎯 Sharpe range: {data_table.min().min():.2f} to {data_table.max().max():.2f}")
        
        # Run plateau detection
        plateau_results = self.detect_plateaus_from_heatmap(data_table, asset_name, config)
        
        return plateau_results
    
    def detect_plateaus_from_heatmap(self, data_table, asset_name, config):
        """Detect plateaus from heatmap data table."""
        
        # Convert to numpy array and handle NaN values properly
        heatmap_array = data_table.values
        original_nan_mask = np.isnan(heatmap_array)
        
        # For plateau detection, we should exclude NaN areas completely
        # rather than filling them with artificial values
        # NaN areas represent parameter combinations with insufficient data
        
        # For now, keep NaN as a very low value that won't be considered for plateaus
        # This preserves the original data structure while excluding invalid areas
        heatmap_array = np.nan_to_num(heatmap_array, nan=-10.0)  # Very low Sharpe that won't pass threshold
        
        print(f"\nStep 1: Performance filtering (Sharpe ≥ {self.sharpe_threshold})")
        
        # Step 1: Filter high performance regions
        high_perf_mask = heatmap_array >= self.sharpe_threshold
        high_perf_count = np.sum(high_perf_mask)
        total_count = heatmap_array.size
        
        print(f"   High-performing cells: {high_perf_count}/{total_count} ({high_perf_count/total_count*100:.1f}%)")
        
        if high_perf_count == 0:
            print(f"❌ No cells above Sharpe threshold {self.sharpe_threshold}")
            print(f"💡 Try lowering the threshold or expanding parameter space")
            return {
                'plateaus': [],
                'recommendation': f"Lower Sharpe threshold (currently {self.sharpe_threshold})"
            }
        
        print(f"\nStep 2: Calculating local variance")
        print(f"   Using windows: {self.stability_windows}")
        print(f"   Weights: {dict(zip(self.stability_windows, [self.window_weights[w] for w in self.stability_windows]))}")
        
        # Debug: Show data characteristics
        print(f"   Data shape: {heatmap_array.shape}")
        print(f"   Data range: {heatmap_array.min():.3f} to {heatmap_array.max():.3f}")
        print(f"   Original NaN areas: {original_nan_mask.sum()} cells (invalid parameter combinations)")
        print(f"   NaN areas excluded from plateau detection (set to -10.0)")
        print(f"   Valid data cells: {(~original_nan_mask).sum()}")
        print(f"   Final NaN count: {np.isnan(heatmap_array).sum()}")
        print(f"   Inf count: {np.isinf(heatmap_array).sum()}")
        
        # Step 2: Calculate local variance (lower values = more stable)
        variance_map = self._calculate_stability(heatmap_array)
        
        # Debug: Show variance map characteristics
        print(f"   Variance range: {variance_map.min():.3f} to {variance_map.max():.3f}")
        print(f"   Variance NaN count: {np.isnan(variance_map).sum()}")
        print(f"   Variance Inf count: {np.isinf(variance_map).sum()}")
        
        # IMPROVED: Show variance distribution to help identify good regions
        valid_variance = variance_map[variance_map > 0]
        if len(valid_variance) > 0:
            print(f"   Variance percentiles: 25%={np.percentile(valid_variance, 25):.3f}, "
                  f"50%={np.percentile(valid_variance, 50):.3f}, "
                  f"75%={np.percentile(valid_variance, 75):.3f}, "
                  f"95%={np.percentile(valid_variance, 95):.3f}")
            
            # Show how many cells fall into different stability categories
            low_var = np.sum(valid_variance <= 0.05)  # Very stable
            med_var = np.sum((valid_variance > 0.05) & (valid_variance <= 0.15))  # Moderately stable
            high_var = np.sum(valid_variance > 0.15)  # Less stable
            
            print(f"   Stability breakdown: Very stable (≤0.05): {low_var}, "
                  f"Moderate (0.05-0.15): {med_var}, Less stable (>0.15): {high_var}")
        
        print(f"\nStep 3: Identifying plateaus (variance ≤ {self.stability_threshold})")
        
        # Step 3: Identify plateaus (lower variance = more stable)
        stability_mask = variance_map <= self.stability_threshold
        plateau_mask = high_perf_mask & stability_mask
        
        # Use connected component labeling
        labeled_plateaus, num_plateaus = ndimage.label(plateau_mask)
        
        print(f"   Found {num_plateaus} stable plateaus")
        
        if num_plateaus == 0:
            print(f"❌ No stable plateaus found")
            print(f"💡 Try increasing stability threshold or expanding parameter space")
            return {
                'plateaus': [],
                'recommendation': f"Increase stability threshold (currently {self.stability_threshold})"
            }
        
        print(f"\nStep 4: Analyzing plateau characteristics")
        
        # Step 4: Analyze each plateau
        plateaus = self._analyze_plateaus(labeled_plateaus, heatmap_array, data_table, config)
        
        # Generate recommendation
        best_plateau = plateaus[0] if plateaus else None
        # Create final recommendation - show top parameter rankings instead
        if best_plateau:
            # Use the ALREADY FILTERED data that passed both Sharpe and variance thresholds
            # plateau_mask = high_perf_mask & stability_mask (from Step 3)
            plateau_coords = np.where(plateau_mask)
            plateau_sharpes = heatmap_array[plateau_coords]
            plateau_variances = variance_map[plateau_coords]
            plateau_windows = data_table.index.values[plateau_coords[0]]
            plateau_thresholds = data_table.columns.values[plateau_coords[1]]
            
            # Calculate combined score for each VALID parameter (already filtered)
            combined_scores = plateau_sharpes * (1 - plateau_variances)
            
            # Create ranking DataFrame
            ranking_data = []
            for i in range(len(plateau_sharpes)):
                ranking_data.append({
                    'Window': plateau_windows[i],
                    'Threshold': plateau_thresholds[i],
                    'Sharpe': plateau_sharpes[i],
                    'Variance': plateau_variances[i],
                    'Combined_Score': combined_scores[i]
                })
            
            ranking_df = pd.DataFrame(ranking_data)
            ranking_df = ranking_df.sort_values('Combined_Score', ascending=False)
            
            # Show top parameter rankings instead of plateau recommendation
            print(f"\nTOP PARAMETER RANKINGS (by Combined Score)")
            print("=" * 80)
            print("Rank | Window | Threshold | Sharpe | Variance | Score")
            print("-" * 80)
            
            # Show top 20 parameters
            for i, (_, row) in enumerate(ranking_df.head(20).iterrows()):
                print(f"{i+1:2d}.  | {row['Window']:6.0f} | {row['Threshold']:9.1f} | {row['Sharpe']:6.2f} | {row['Variance']:8.3f} | {row['Combined_Score']:5.2f}")
            
            print("-" * 80)
            print("SCORING: Combined_Score = Sharpe × (1 - Variance)")
            print("HIGHER SCORE = Better Risk-Adjusted Performance")
            print("Lower Variance = More Stable Parameters")
            print("Higher Sharpe = Better Returns")
            print(f"\nTotal Valid Parameters (Passed Filters): {len(ranking_df)}")
            
            # Show best plateau info briefly
            print(f"\nBEST PLATEAU SUMMARY:")
            print(f"Plateau {best_plateau['id']}: Sharpe={best_plateau['mean_sharpe']:.2f}, "
                  f"Stability={best_plateau['stability_score']:.3f}, "
                  f"Center: Window={best_plateau['center_window']:.0f}, Threshold={best_plateau['center_threshold']:.1f}")
        
        # Create plateau results structure
        plateau_results = {
            'plateaus': plateaus,
            'best_plateau': best_plateau,
            'ranking_df': ranking_df if 'ranking_df' in locals() else None,
            'num_plateaus': num_plateaus,
            'heatmap_data': data_table,
            'recommendation': 'Plateau analysis completed successfully'  # Add missing key
        }
        
        # Add visualization if plateaus were found
        if num_plateaus > 0:
            print(f"\nGenerating plateau visualization...")
            print(f"   Found {num_plateaus} plateaus - creating visualization...")
            
            # Force immediate visualization
            try:
                self._visualize_plateau_results(plateau_results, asset_name, config)
                print(f"   Plateau visualization completed!")
            except Exception as e:
                print(f"   Error in visualization: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"\nNo plateaus found - skipping visualization")
        
        return plateau_results
    
    def _calculate_stability(self, heatmap_array):
        """Calculate local stability using proper rolling window variance."""
        from scipy import ndimage
        
        # Initialize combined stability map
        combined_stability = np.zeros_like(heatmap_array)
        
        # Calculate stability for each window size and apply weights
        for window_size in self.stability_windows:
            if window_size in self.window_weights:
                try:
                    # FIXED: Use proper rolling window variance calculation
                    local_stability = self._calculate_rolling_variance(heatmap_array, window_size)
                    
                    # Debug: Show stability range for this window
                    if window_size == self.stability_windows[0]:  # Only show for first window
                        print(f"      Window {window_size}: variance range {local_stability.min():.4f} to {local_stability.max():.4f}")
                        
                        # Debug: Show what's happening in high zscore areas
                        high_zscore_mask = heatmap_array > 1.4
                        if high_zscore_mask.any():
                            high_zscore_stability = local_stability[high_zscore_mask]
                            print(f"      High zscore (>1.4) areas: {high_zscore_mask.sum()} cells, variance range {high_zscore_stability.min():.4f} to {high_zscore_stability.max():.4f}")
                            print(f"      High zscore Sharpe values: {heatmap_array[high_zscore_mask].min():.3f} to {heatmap_array[high_zscore_mask].max():.3f}")
                    
                    # Apply weight and add to combined result
                    weight = self.window_weights[window_size]
                    combined_stability += local_stability * weight
                    
                except Exception as e:
                    print(f"⚠️  Warning: Error calculating stability for window {window_size}: {e}")
                    continue
        
        return combined_stability
    
    def _calculate_rolling_variance(self, array, window_size):
        """Calculate local variance using proper rolling window approach."""
        import pandas as pd
        
        # Convert to pandas DataFrame for proper rolling calculations
        df = pd.DataFrame(array)
        
        # IMPROVED: Use smaller, more focused windows for better local sensitivity
        # This creates more meaningful variance differences between regions
        
        # Calculate rolling variance for each row (window dimension)
        row_variances = []
        for i in range(len(df)):
            row_data = df.iloc[i]
            # Use smaller window for more local sensitivity
            effective_window = min(window_size, len(row_data))
            rolling_var = row_data.rolling(window=effective_window, center=True, min_periods=1).var()
            row_variances.append(rolling_var.values)
        
        # Calculate rolling variance for each column (threshold dimension)
        col_variances = []
        for j in range(len(df.columns)):
            col_data = df.iloc[:, j]
            # Use smaller window for more local sensitivity
            effective_window = min(window_size, len(col_data))
            rolling_var = col_data.rolling(window=effective_window, center=True, min_periods=1).var()
            col_variances.append(rolling_var.values)
        
        # Combine row and column variances (geometric mean for better balance)
        row_var_array = np.array(row_variances)
        col_var_array = np.array(col_variances).T
        
        # IMPROVED: Use arithmetic mean instead of geometric mean for better sensitivity
        # This creates more contrast between stable and unstable regions
        combined_variance = (row_var_array + col_var_array) / 2
        
        # Handle any NaN values that might occur at edges
        combined_variance = np.nan_to_num(combined_variance, nan=0.0)
        
        # IMPROVED: Apply non-linear scaling to enhance contrast
        # Use square root to make small differences more visible
        combined_variance = np.sqrt(combined_variance)
        
        # Ensure variance is non-negative and not too small
        combined_variance = np.maximum(combined_variance, 1e-8)
        
        return combined_variance
    
    def _analyze_plateaus(self, labeled_plateaus, heatmap_array, data_table, config):
        """Analyze individual plateaus."""
        plateaus = []
        windows = data_table.index.values
        thresholds = data_table.columns.values
        
        for plateau_id in range(1, labeled_plateaus.max() + 1):
            coords = np.where(labeled_plateaus == plateau_id)
            values = heatmap_array[coords]
            
            if len(values) > 0:
                plateau_windows = windows[coords[0]]
                plateau_thresholds = thresholds[coords[1]]
                
                # IMPROVED: Filter out overly large plateaus that cover too much of the parameter space
                total_cells = len(windows) * len(thresholds)
                plateau_coverage = len(values) / total_cells
                
                # Use configurable coverage threshold (default 30% if not specified)
                max_coverage = config.get('PLATEAU_MAX_COVERAGE', 0.3)
                
                # Skip plateaus that cover more than the maximum allowed coverage (likely false positives)
                if plateau_coverage > max_coverage:
                    print(f"      ⚠️  Skipping Plateau {plateau_id}: too large ({plateau_coverage*100:.1f}% coverage, max allowed: {max_coverage*100:.1f}%)")
                    continue
                
                # Calculate center coordinates
                center_window_idx = int(np.mean(coords[0]))
                center_threshold_idx = int(np.mean(coords[1]))
                center_window = plateau_windows[center_window_idx - coords[0].min()]
                center_threshold = plateau_thresholds[center_threshold_idx - coords[1].min()]
                
                # IMPROVED: Calculate more meaningful stability score
                # Use coefficient of variation (std/mean) for better relative stability
                mean_sharpe = np.mean(values)
                std_sharpe = np.std(values)
                
                if mean_sharpe > 0:
                    cv_stability = 1.0 / (1.0 + (std_sharpe / mean_sharpe))  # Lower CV = more stable
                else:
                    cv_stability = 0.0
                
                plateau = {
                    'id': plateau_id,
                    'mean_sharpe': mean_sharpe,
                    'std_sharpe': std_sharpe,
                    'size': len(values),
                    'coverage': plateau_coverage,
                    'window_range': (np.min(plateau_windows), np.max(plateau_windows)),
                    'threshold_range': (np.min(plateau_thresholds), np.max(plateau_thresholds)),
                    'center_window': center_window,
                    'center_threshold': center_threshold,
                    'stability_score': cv_stability,
                    # IMPROVED: Better ranking that prioritizes robustness
                    'robustness_score': mean_sharpe * cv_stability * np.sqrt(len(values)),  # Reward larger, stable plateaus
                    'overall_score': mean_sharpe * cv_stability * (1.0 - plateau_coverage)  # Penalize large plateaus
                }
                plateaus.append(plateau)
        
        # IMPROVED: Sort by robustness score (stability + size + Sharpe)
        # This prioritizes robust, reliable strategies over single-point overfitting
        plateaus.sort(key=lambda x: x['robustness_score'], reverse=True)
        
        # IMPROVED: Smart plateau categorization and filtering
        print(f"\nPLATEAU ANALYSIS SUMMARY:")
        print(f"   Total plateaus found: {len(plateaus)}")
        
        if len(plateaus) > 15:
            print("   Many plateaus detected! Using smart filtering...")
        
        # REMOVED: Tier-based recommendations and detailed plateau results
        # These are not useful for parameter selection - focus on ranking instead
        
        return plateaus
    
    def _generate_recommendation(self, best_plateau, data_table, config):
        """Generate actionable recommendation."""
        if not best_plateau:
            return "No stable plateaus found. Consider adjusting thresholds or expanding parameter space."
        
        window_range = best_plateau['window_range']
        threshold_range = best_plateau['threshold_range']
        
        # Get strategy details from config
        strategy_type = config.get('STRATEGY_TYPE', '01')
        trade_style = config.get('TRADE_STYLE', 'momentum')
        mode = config.get('MODE', 'zscore')
        timeframe = config.get('TIMEFRAME', '1h')
        
        recommendation = (
            f"\nPLATEAU RECOMMENDATION FOR {config.get('ASSET', 'Asset')}:"
            f"\n=================================================="
            f"\nStrategy: {trade_style} {strategy_type} | Mode: {mode} | Timeframe: {timeframe}"
            f"\nBest Plateau: {best_plateau['id']}"
            f"\nExpected Sharpe: {best_plateau['mean_sharpe']:.2f}"
            f"\nStability Score: {best_plateau['stability_score']:.3f}"
            f"\nParameter Ranges:"
            f"\n   • Window: {best_plateau['window_range'][0]:.0f} to {best_plateau['window_range'][1]:.0f} periods"
            f"\n   • Threshold: {best_plateau['threshold_range'][0]:.1f} to {best_plateau['threshold_range'][1]:.1f}"
            f"\nOPTIMAL CENTER:"
            f"\n   • Window: {best_plateau['center_window']:.0f} periods"
            f"\n   • Threshold: {best_plateau['center_threshold']:.1f}"
            f"\nParameter Combinations: {best_plateau['size']}"
            f"\nOverall Quality Score: {best_plateau['robustness_score']:.3f}"
            f"\nIMPLEMENTATION:"
            f"\n   • Use any parameters within the recommended ranges"
            f"\n   • CENTER coordinates provide maximum stability"
            f"\n   • Validate with walk-forward analysis before live trading"
            f"\n   • Monitor plateau stability during market changes"
        )
        
        return recommendation
    
    def _visualize_plateau_results(self, plateau_results, asset_name, config):
        """Create visualizations for plateau detection results."""
        try:
            import matplotlib.pyplot as plt
            import seaborn as sns
            
            # Set up the plot style
            plt.style.use('default')
            sns.set_palette("husl")
            
            # Get the data
            data_table = plateau_results['heatmap_data']
            heatmap_array = data_table.values.copy()  # Don't modify original data
            
            # Handle NaN values properly for visualization
            heatmap_for_viz = heatmap_array.copy()
            heatmap_for_viz = np.nan_to_num(heatmap_for_viz, nan=np.nan)  # Keep NaN as NaN for proper display
            
            # Calculate stability and plateau masks for visualization
            variance_map = self._calculate_stability(heatmap_array)
            high_perf_mask = heatmap_array >= self.sharpe_threshold
            stability_mask = variance_map <= self.stability_threshold
            plateau_mask = high_perf_mask & stability_mask
            
            # Use connected component labeling
            labeled_plateaus, num_plateaus = ndimage.label(plateau_mask)
            
            # Create a 2x3 subplot layout with standard sizing
            fig, axes = plt.subplots(2, 3, figsize=(18, 12))
            fig.suptitle(f'Plateau Analysis Results - {asset_name}', fontsize=16, fontweight='bold')
            
            # Flatten axes for easier indexing
            axes = axes.flatten()
            
            # 1. Original Sharpe Ratio Heatmap
            ax1 = axes[0]
            im1 = ax1.imshow(heatmap_array, cmap='RdYlGn', aspect='auto', interpolation='nearest')
            ax1.set_title('Original Sharpe Ratio Heatmap', fontweight='bold')
            
            # IMPROVED: Show actual parameter values on axes
            windows = data_table.index.values
            thresholds = data_table.columns.values
            
            # Set x-axis labels (thresholds)
            num_thresholds = len(thresholds)
            if num_thresholds > 20:
                # For many thresholds, show every 5th one
                step = max(1, num_thresholds // 20)
                x_ticks = range(0, num_thresholds, step)
                x_labels = [f'{thresholds[i]:.1f}' for i in x_ticks]
            else:
                # For fewer thresholds, show all
                x_ticks = range(num_thresholds)
                x_labels = [f'{t:.1f}' for t in thresholds]
            
            # Set y-axis labels (windows)
            num_windows = len(windows)
            if num_windows > 20:
                # For many windows, show every 5th one
                step = max(1, num_windows // 20)
                y_ticks = range(0, num_windows, step)
                y_labels = [f'{windows[i]:.0f}' for i in y_ticks]
            else:
                # For fewer windows, show all
                y_ticks = range(num_windows)
                y_labels = [f'{w:.0f}' for w in windows]
            
            ax1.set_xticks(x_ticks)
            ax1.set_xticklabels(x_labels, rotation=45, fontsize=8)
            ax1.set_yticks(y_ticks)
            ax1.set_yticklabels(y_labels, fontsize=8)
            
            ax1.set_xlabel('Threshold Values', fontsize=10)
            ax1.set_ylabel('Window Values', fontsize=10)
            plt.colorbar(im1, ax=ax1, label='Sharpe Ratio')
            
            # 2. Performance Filter (High Sharpe regions)
            ax2 = axes[1]
            perf_display = np.where(high_perf_mask, heatmap_array, np.nan)
            im2 = ax2.imshow(perf_display, cmap='RdYlGn', aspect='auto', interpolation='nearest')
            ax2.set_title(f'High Performance Regions (Sharpe ≥ {self.sharpe_threshold})', fontweight='bold')
            
            # IMPROVED: Show actual parameter values on axes
            ax2.set_xticks(x_ticks)
            ax2.set_xticklabels(x_labels, rotation=45, fontsize=8)
            ax2.set_yticks(y_ticks)
            ax2.set_yticklabels(y_labels, fontsize=8)
            
            ax2.set_xlabel('Threshold Values', fontsize=10)
            ax2.set_ylabel('Window Values', fontsize=10)
            plt.colorbar(im2, ax=ax2, label='Sharpe Ratio')
            
            # 3. Stability Map
            ax3 = axes[2]
            # Handle NaN values in stability map for visualization
            stability_for_viz = variance_map.copy()
            stability_for_viz = np.nan_to_num(stability_for_viz, nan=0.0, posinf=0.0, neginf=0.0)
            
            # IMPROVED: Better color scaling for variance map
            # Use percentile-based scaling to focus on the meaningful differences
            valid_variance = stability_for_viz[stability_for_viz > 0]
            if len(valid_variance) > 0:
                # Use 95th percentile as max to avoid outliers dominating the color scale
                vmax = np.percentile(valid_variance, 95)
                vmin = valid_variance.min()
                
                # Ensure we have a reasonable range
                if vmax - vmin < 0.01:
                    vmax = vmin + 0.1  # Minimum range for visibility
                
                # Use RdYlBu colormap: Red (high variance) to Blue (low variance)
                # This makes it intuitive: Red = unstable, Blue = stable
                im3 = ax3.imshow(stability_for_viz, cmap='RdYlBu_r', aspect='auto', 
                                interpolation='nearest', vmin=vmin, vmax=vmax)
                
                # Add colorbar with better labeling
                cbar = plt.colorbar(im3, ax=ax3)
                cbar.set_label('Local Variance (Lower = More Stable)', fontsize=10)
                
                # Add text showing the variance range
                ax3.text(0.02, 0.98, f'Variance Range: {vmin:.3f} - {vmax:.3f}', 
                        transform=ax3.transAxes, fontsize=9, verticalalignment='top',
                        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            else:
                # Fallback if no valid variance data
                im3 = ax3.imshow(stability_for_viz, cmap='RdYlBu_r', aspect='auto', 
                                interpolation='nearest')
                cbar = plt.colorbar(im3, ax=ax3)
                cbar.set_label('Local Variance', fontsize=10)
            
            ax3.set_title(f'Local Variance Map (Lower = More Stable)', fontweight='bold')
            
            # IMPROVED: Show actual parameter values on axes instead of array indices
            # Get the actual parameter values from the data table
            windows = data_table.index.values
            thresholds = data_table.columns.values
            
            # Set x-axis labels (thresholds)
            num_thresholds = len(thresholds)
            if num_thresholds > 20:
                # For many thresholds, show every 5th one
                step = max(1, num_thresholds // 20)
                x_ticks = range(0, num_thresholds, step)
                x_labels = [f'{thresholds[i]:.1f}' for i in x_ticks]
            else:
                # For fewer thresholds, show all
                x_ticks = range(num_thresholds)
                x_labels = [f'{t:.1f}' for t in thresholds]
            
            # Set y-axis labels (windows)
            num_windows = len(windows)
            if num_windows > 20:
                # For many windows, show every 5th one
                step = max(1, num_windows // 20)
                y_ticks = range(0, num_windows, step)
                y_labels = [f'{windows[i]:.0f}' for i in y_ticks]
            else:
                # For fewer windows, show all
                y_ticks = range(num_windows)
                y_labels = [f'{w:.0f}' for w in windows]
            
            ax3.set_xticks(x_ticks)
            ax3.set_xticklabels(x_labels, rotation=45, fontsize=8)
            ax3.set_yticks(y_ticks)
            ax3.set_yticklabels(y_labels, fontsize=8)
            
            ax3.set_xlabel('Threshold Values', fontsize=10)
            ax3.set_ylabel('Window Values', fontsize=10)
            
            # 4. Detected Plateaus
            ax4 = axes[3]
            # Create plateau visualization
            plateau_plot = labeled_plateaus.copy().astype(float)
            plateau_plot[plateau_plot == 0] = np.nan  # Hide background
            
            # IMPROVED: Clean background without plateau colors
            # Show original heatmap as background with reduced opacity
            ax4.imshow(heatmap_array, cmap='gray', alpha=0.2, aspect='auto', interpolation='nearest')
            
            # REMOVED: Plateau color overlay - just show Sharpe values on clean background
            # im4 = ax4.imshow(plateau_plot, cmap='tab10', aspect='auto', 
            #                 interpolation='nearest', alpha=0.8)
            ax4.set_title(f'Detected Plateaus ({num_plateaus} found)', fontweight='bold')
                
            # IMPROVED: Show actual parameter values on axes
            ax4.set_xticks(x_ticks)
            ax4.set_xticklabels(x_labels, rotation=45, fontsize=8)
            ax4.set_yticks(y_ticks)
            ax4.set_yticklabels(y_labels, fontsize=8)
            
            ax4.set_xlabel('Threshold Values', fontsize=10)
            ax4.set_ylabel('Window Values', fontsize=10)
            
            # Create a score map for the plateau visualization (like Sharpe heatmap)
            score_map = np.full_like(heatmap_array, np.nan)
            
            # Extract plateau coordinates from labeled_plateaus
            plateau_coords = []
            for plateau_id in range(1, num_plateaus + 1):
                coords = np.where(labeled_plateaus == plateau_id)
                if len(coords[0]) > 0:
                    plateau_coords.append(list(zip(coords[1], coords[0])))  # (x, y) format
            
            # Fill in scores for plateau cells
            for plateau_id, coords in enumerate(plateau_coords):
                for cell_x, cell_y in coords:
                    cell_sharpe = heatmap_array[cell_y, cell_x]
                    cell_variance = variance_map[cell_y, cell_x]
                    cell_score = cell_sharpe * (1 - cell_variance)
                    score_map[cell_y, cell_x] = cell_score

            # Plot the score heatmap (connected boxes like Sharpe heatmap)
            # Use Blues colormap since all scores are positive (1.44-1.8): light blue -> dark blue
            from matplotlib.colors import Normalize
            norm = Normalize(vmin=1.44, vmax=1.8)  # Full data range
            im4 = ax4.imshow(score_map, cmap='Blues', aspect='auto',  # Light blue (1.44) to dark blue (1.8)
                            norm=norm, interpolation='nearest')
            
            # Add colorbar for score interpretation
            cbar4 = plt.colorbar(im4, ax=ax4, shrink=0.8)
            cbar4.set_label('Score (Sharpe × Stability)', fontsize=10)
            
            # Add score labels on top of the colored boxes
            for plateau_id, coords in enumerate(plateau_coords):
                for cell_x, cell_y in coords:
                    cell_score = score_map[cell_y, cell_x]
                    if not np.isnan(cell_score):
                        # Smart text color: white on dark backgrounds, black on light backgrounds
                        cell_color = score_map[cell_y, cell_x]
                        if cell_color >= 1.7:  # Dark blue - use white text
                            text_color = 'white'
                        elif cell_color >= 1.6:  # Medium blue - use white text
                            text_color = 'white'
                        elif cell_color >= 1.5:  # Light blue - use black text
                            text_color = 'black'
                        else:  # Below threshold - use black text
                            text_color = 'black'
                        
                        ax4.annotate(f'{cell_score:.2f}', 
                                   (cell_x, cell_y), 
                                   color=text_color, fontweight='bold', fontsize=5,
                                   ha='center', va='center')
            
            # Add grid for better readability
            ax4.grid(True, alpha=0.3)
            
            # 5. Sharpe vs Variance Combined Chart - SIMPLIFIED
            ax5 = axes[4]
            
            # Create a simplified view showing ONLY parameters that pass both thresholds
            if num_plateaus > 0:
                # Get all valid data points
                valid_mask = ~np.isnan(heatmap_array) & ~np.isnan(variance_map)
                valid_sharpes = heatmap_array[valid_mask]
                valid_variances = variance_map[valid_mask]
                valid_coords = np.where(valid_mask)
                valid_windows = data_table.index.values[valid_coords[0]]
                valid_thresholds = data_table.columns.values[valid_coords[1]]
                
                # Define thresholds for "good" parameters - USE ACTUAL CONFIG VALUES
                # Use the actual Sharpe threshold from config instead of percentile
                if 'sharpe_threshold' in config:
                    sharpe_threshold = config['sharpe_threshold']
                else:
                    sharpe_threshold = 1.6  # Default fallback - matches your main.py setting
                
                # Use the actual stability threshold from config instead of percentile
                if 'stability_threshold' in config:
                    variance_threshold = config['stability_threshold']
                else:
                    variance_threshold = 0.1  # Default fallback - matches your main.py setting
                
                # Find parameters that pass BOTH thresholds
                good_mask = (valid_sharpes >= sharpe_threshold) & (valid_variances <= variance_threshold)
                good_sharpes = valid_sharpes[good_mask]
                good_variances = valid_variances[good_mask]
                good_windows = valid_windows[good_mask]
                good_thresholds = valid_thresholds[good_mask]
                
                # Calculate combined scores for coloring and ranking
                combined_scores = good_sharpes * (1 - good_variances)
                
                # REMOVED: Bonus criteria - only use exact settings
                
                # Plot only the good parameters with enhanced visibility and interactivity
                # Use Blues colormap since all scores are positive (1.44-1.8): light blue -> dark blue
                from matplotlib.colors import Normalize
                norm = Normalize(vmin=1.44, vmax=1.8)  # Full data range
                scatter = ax5.scatter(good_sharpes, good_variances, 
                                   c=combined_scores, cmap='Blues', s=60, alpha=0.9,  # Light blue (1.44) to dark blue (1.8)
                                   norm=norm, edgecolors='black', linewidth=0.5)
                 
                # Add colorbar
                cbar = plt.colorbar(scatter, ax=ax5, label='Combined Score')
                cbar.set_label('Combined Score (Sharpe × Stability)', fontsize=10)
                
                # Add interactive tooltips for parameter details
                # Create annotation object for hover effect
                annot = ax5.annotate("", xy=(0,0), xytext=(20,20), textcoords="offset points",
                                   bbox=dict(boxstyle="round,pad=0.5", facecolor="yellow", alpha=0.8),
                                   arrowprops=dict(arrowstyle="->"))
                annot.set_visible(False)
                
                # Function to handle hover events
                def hover(event):
                    if event.inaxes == ax5:
                        # Find the closest point
                        cont, ind = scatter.contains(event)
                        if cont:
                            pos = scatter.get_offsets()[ind["ind"][0]]
                            idx = ind["ind"][0]
                            
                            # Get parameter details
                            window = good_windows[idx]
                            threshold = good_thresholds[idx]
                            sharpe = good_sharpes[idx]
                            variance = good_variances[idx]
                            score = combined_scores[idx]
                            
                            # Create tooltip text
                            tooltip_text = f"Window: {window:.0f}\nThreshold: {threshold:.1f}\nSharpe: {sharpe:.2f}\nVariance: {variance:.3f}\nScore: {score:.2f}"
                            
                            # Update annotation
                            annot.xy = pos
                            annot.set_text(tooltip_text)
                            annot.set_visible(True)
                            
                            # Highlight the hovered point
                            scatter.set_sizes([80 if i == idx else 60 for i in range(len(good_sharpes))])
                            
                            fig.canvas.draw_idle()
                        else:
                            annot.set_visible(False)
                            # Reset point sizes
                            scatter.set_sizes([60] * len(good_sharpes))
                            fig.canvas.draw_idle()
                
                # Connect hover event
                fig.canvas.mpl_connect("motion_notify_event", hover)
                
                # Create ranking for labeling
                ranking_indices = np.argsort(combined_scores)[::-1]  # Sort by combined score descending
                
                # Label top 20 parameters by ranking number (1, 2, 3, etc.) for easy reference to chart 6
                for rank, idx in enumerate(ranking_indices[:20]):
                    # Smart text color: white on dark backgrounds, black on light backgrounds
                    cell_score = combined_scores[idx]
                    if cell_score >= 1.7:  # Dark blue - use white text
                        text_color = 'white'
                    elif cell_score >= 1.6:  # Medium blue - use white text
                        text_color = 'white'
                    elif cell_score >= 1.5:  # Light blue - use black text
                        text_color = 'black'
                    else:  # Below threshold - use black text
                        text_color = 'black'
                    
                    ax5.annotate(f'{rank+1}', 
                               (good_sharpes[idx], good_variances[idx]),
                               fontsize=6, fontweight='bold', color=text_color,  # Dynamic color based on score
                               ha='center', va='center')
                 
                 # REMOVED: All plateau highlighting and plateau legend
                 
                ax5.set_title(f'Best Parameters: Sharpe ≥ {sharpe_threshold:.2f} & Variance ≤ {variance_threshold:.3f}\n{len(good_sharpes)} parameters pass both thresholds', fontweight='bold')
                ax5.set_xlabel('Sharpe Ratio', fontsize=10)
                ax5.set_ylabel('Local Variance (Lower = More Stable)', fontsize=10)
                 
                 # Add reference lines
                ax5.axhline(y=variance_threshold, color='red', linestyle='--', alpha=0.7, linewidth=2,
                           label=f'Variance Threshold: {variance_threshold:.3f}')
                ax5.axvline(x=sharpe_threshold, color='blue', linestyle='--', alpha=0.7, linewidth=2,
                           label=f'Sharpe Threshold: {sharpe_threshold:.2f}')
                
                # REMOVED: Legend - chart is cleaner without it
                # The reference lines are self-explanatory (red horizontal = variance threshold, blue vertical = Sharpe threshold)
                 
                 # Add grid
                ax5.grid(True, alpha=0.3)
                
                # REMOVED: Info box - chart is cleaner without it
                # The essential information is already in the title and hover tooltips
                 
            else:
                ax5.set_title('No Plateaus Detected', fontweight='bold')
                ax5.text(0.5, 0.5, 'No plateaus found', 
                        horizontalalignment='center', verticalalignment='center', 
                        transform=ax5.transAxes, fontsize=12)
            
            # 6. Best Parameters Ranking (Replaces Plateau Ranking Summary)
            ax6 = axes[5]
            ax6.axis('off')  # Hide axes for text display
            
            if num_plateaus > 0:
                # Create best parameters ranking based on combined score
                # Calculate combined score: Sharpe * (1 - Variance) for each parameter
                valid_mask = ~np.isnan(heatmap_array) & ~np.isnan(variance_map)
                valid_sharpes = heatmap_array[valid_mask]
                valid_variances = variance_map[valid_mask]
                valid_coords = np.where(valid_mask)
                valid_windows = data_table.index.values[valid_coords[0]]
                valid_thresholds = data_table.columns.values[valid_coords[1]]
                
                # Calculate combined score for each parameter
                combined_scores = valid_sharpes * (1 - valid_variances)
                
                # Create ranking DataFrame
                ranking_data = []
                for i in range(len(valid_sharpes)):
                    ranking_data.append({
                        'Window': valid_windows[i],
                        'Threshold': valid_thresholds[i],
                        'Sharpe': valid_sharpes[i],
                        'Variance': valid_variances[i],
                        'Combined_Score': combined_scores[i]
                    })
                
                ranking_df = pd.DataFrame(ranking_data)
                ranking_df = ranking_df.sort_values('Combined_Score', ascending=False)
                
                # Create ranking display
                ranking_text = "BEST PARAMETERS RANKING\n"
                ranking_text += "=" * 50 + "\n\n"
                ranking_text += "Rank | Window | Threshold | Sharpe | Variance | Score\n"
                ranking_text += "-" * 50 + "\n"
                
                # Show top 20 parameters
                for i, (_, row) in enumerate(ranking_df.head(20).iterrows()):
                    ranking_text += f"{i+1:2d}.  | {row['Window']:6.0f} | {row['Threshold']:9.1f} | {row['Sharpe']:6.2f} | {row['Variance']:8.3f} | {row['Combined_Score']:5.2f}\n"
                
                ranking_text += "\n" + "=" * 50 + "\n"
                ranking_text += "SCORING: Combined_Score = Sharpe × (1 - Variance)\n"
                ranking_text += "HIGHER SCORE = Better Risk-Adjusted Performance\n"
                ranking_text += "Lower Variance = More Stable Parameters\n"
                ranking_text += "Higher Sharpe = Better Returns\n\n"
                ranking_text += "Total Parameters Analyzed: " + str(len(ranking_df))
                
                ax6.text(0.02, 0.98, ranking_text, transform=ax6.transAxes,
                        verticalalignment='top', fontsize=9, fontfamily='monospace',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='lightblue', alpha=0.9))
            else:
                ax6.text(0.5, 0.5, 'No plateaus to rank', 
                        horizontalalignment='center', verticalalignment='center', 
                        transform=ax6.transAxes, fontsize=12)
            
            # Adjust layout and save
            plt.tight_layout()
            
            # IMPROVED: Force immediate display
            print(f"   Saving plateau visualization...")
            
            # Save the plot
            filename = f'plateau_analysis_{asset_name}_{config.get("MODE", "analysis")}.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"   Plateau visualization saved as: {filename}")
            
            # IMPROVED: Force immediate display with multiple methods
            print(f"   Attempting to display plateau visualization...")
            
            # Method 1: Standard display with forced pause
            try:
                plt.show(block=True)  # Force blocking display
                print(f"   Plateau visualization displayed successfully!")
                # Force a pause to ensure the plot stays visible
                input("Press Enter to continue after viewing the plateau visualization...")
            except Exception as e1:
                print(f"   Standard display failed: {e1}")
                
                # Method 2: Non-blocking display with longer pause
                try:
                    plt.show(block=False)
                    plt.pause(5)  # Pause longer to show the plot
                    print(f"   Plateau visualization displayed (non-blocking)!")
                    # Force user to acknowledge the plot
                    input("Press Enter to continue after viewing the plateau visualization...")
                except Exception as e2:
                    print(f"   Non-blocking display failed: {e2}")
                    
                    # Method 3: Interactive mode with forced pause
                    try:
                        plt.ion()  # Turn on interactive mode
                        plt.show()
                        plt.pause(5)  # Pause longer
                        print(f"   Plateau visualization displayed (interactive)!")
                        # Force user to acknowledge the plot
                        input("Press Enter to continue after viewing the plateau visualization...")
                    except Exception as e3:
                        print(f"   All display methods failed: {e3}")
                        print(f"   Visualization saved to file: {filename}")
                        # Even if display fails, force user to acknowledge
                        input("Press Enter to continue (visualization saved to file)...")
            
            # Clean up
            plt.close()
            
        except ImportError:
            print("⚠️  Visualization requires matplotlib and seaborn. Install with: pip install matplotlib seaborn")
        except Exception as e:
            print(f"⚠️  Could not create visualization: {e}")
            import traceback
            traceback.print_exc()

# Simple integration function for your existing code
def add_plateau_analysis_to_single_mode(result_df, asset_name, config, sharpe_threshold=None, stability_threshold=None, 
                                       stability_windows=None, window_weights=None):
    """
    Add plateau analysis to single-asset mode results.
    
    Call this function after creating result_df in Mode 1.
    
    Args:
        result_df: DataFrame with optimization results
        asset_name: Name of the asset
        config: Configuration dictionary
        sharpe_threshold: Custom Sharpe ratio threshold (optional)
        stability_threshold: Custom stability threshold (optional)
        stability_windows: Custom stability window sizes (optional)
        window_weights: Custom window weights dictionary (optional)
    
    Returns:
        Plateau analysis results
    """
    # Use custom thresholds if provided, otherwise use defaults
    if sharpe_threshold is not None:
        detector = SingleModePlateauDetector(
            sharpe_threshold=sharpe_threshold, 
            stability_threshold=stability_threshold or 0.1,
            stability_windows=stability_windows,
            window_weights=window_weights
        )
    elif stability_threshold is not None:
        detector = SingleModePlateauDetector(
            stability_threshold=stability_threshold, 
            sharpe_threshold=sharpe_threshold or 0.8,
            stability_windows=stability_windows,
            window_weights=window_weights
        )
    else:
        detector = SingleModePlateauDetector(
            stability_windows=stability_windows,
            window_weights=window_weights
        )
    
    # IMPROVED: Pass the config to ensure plateau coverage threshold is used
    return detector.analyze_single_asset_results(result_df, asset_name, config)

# Example of how to integrate with your existing Mode 1 code:
"""
In your backtest_mode_selection.py, add this after creating the heatmap:

# After this line in Mode 1:
data_table = result_df.pivot(index='window', columns='threshold', values='sr')

# Add this:
from .backtest_plateau_single_mode import add_plateau_analysis_to_single_mode

# Run plateau analysis
plateau_results = add_plateau_analysis_to_single_mode(
    result_df, 
    config.get('ASSET', 'Asset'), 
    {
        'ASSET': ASSET,
        'STRATEGY_TYPE': STRATEGY_TYPE,
        'TRADE_STYLE': TRADE_STYLE,
        'MODE': MODE,
        'TIMEFRAME': TIMEFRAME,
        'TRANSFORMATION': TRANSFORMATION,
        'TRANSFORMATION_WINDOW_LIST': TRANSFORMATION_WINDOW_LIST
    }
)

# Display recommendation if plateaus found
if plateau_results and plateau_results['plateaus']:
    print(plateau_results['recommendation'])
"""
