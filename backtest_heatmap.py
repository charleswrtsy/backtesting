import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from .backtest_timeframe_resampler import validate_timeframe

def calculate_heatmap_annotations(data_table, fig_width, fig_height, vmin, vmax, cmap='RdBu'):
    """Calculate font size and text colors for heatmap annotations."""
    num_rows, num_cols = data_table.shape
    cell_width = fig_width / num_cols
    cell_height = fig_height / num_rows
    cell_size = min(cell_width, cell_height)
    max_chars = 5
    font_size = cell_size * 18 / max_chars
    font_size = min(max(font_size, 6), 14)

    color_array = np.full((num_rows, num_cols), 'black', dtype=object)
    cmap_obj = plt.get_cmap(cmap)
    norm = plt.Normalize(vmin=vmin, vmax=vmax)

    for i in range(num_rows):
        for j in range(num_cols):
            if pd.notna(data_table.iloc[i, j]):
                norm_value = norm(data_table.iloc[i, j])
                bg_color = cmap_obj(norm_value)
                r, g, b = to_rgb(bg_color)[:3]
                luminance = 0.299 * r + 0.587 * g + 0.114 * b
                color_array[i, j] = 'white' if luminance < 0.5 else 'black'

    return font_size, color_array

def plot_heatmap(data_table, title, timeframe, save_path=None, offset=None):
    """Plot a Sharpe Ratio heatmap."""
    try:
        plt.figure(figsize=(12, 8))
        font_size, color_array = calculate_heatmap_annotations(data_table, 12, 8, vmin=-2.0, vmax=2.0)
        ax = sns.heatmap(data_table, cmap='RdBu', vmin=-2.0, vmax=2.0, center=0, annot=True, fmt='.2f',
                         annot_kws={'size': font_size, 'family': 'monospace'},
                         cbar_kws={'label': 'Sharpe Ratio'})
        for text, color in zip(ax.texts, color_array.flatten()):
            if text.get_text():
                text.set_color(color)
        
        # Add offset information to title if provided
        if offset is not None:
            title = f"{title} (Offset: {offset:02d}:00)"
        
        plt.title(title)
        plt.xlabel('Z-Score Threshold')
        
        # Determine ylabel based on timeframe
        is_valid, _, hours_interval = validate_timeframe(timeframe)
        if is_valid:
            if hours_interval == 24:
                ylabel = 'MA Window (days)'
            elif hours_interval == 1:
                ylabel = 'MA Window (hours)'
            else:
                ylabel = f'MA Window ({timeframe} periods)'
        else:
            ylabel = 'MA Window (periods)'
        
        plt.ylabel(ylabel)
        
        # IMPROVED: Better error handling for different environments
        try:
            plt.show()
            print("✅ Heatmap displayed successfully")
        except Exception as e:
            print(f"⚠️  Could not display heatmap interactively: {e}")
            print("💡 This is normal in some environments (e.g., remote servers, CI/CD)")
            
            # Always try to save if path provided
            if save_path:
                try:
                    plt.savefig(save_path, dpi=300, bbox_inches='tight')
                    print(f"📊 Heatmap saved as {save_path}")
                except Exception as save_error:
                    print(f"❌ Could not save heatmap: {save_error}")
            
            # Try alternative display methods
            try:
                # For Jupyter notebooks
                plt.show(block=False)
                plt.pause(0.1)
                print("✅ Heatmap displayed with alternative method")
            except:
                pass
            
        finally:
            plt.close()
            
    except Exception as e:
        print(f"❌ Error creating heatmap: {e}")
        import traceback
        traceback.print_exc()
        
        # Try to save even if display fails
        if save_path:
            try:
                plt.savefig(save_path, dpi=300, bbox_inches='tight')
                print(f"📊 Heatmap saved as {save_path} (despite display error)")
            except Exception as save_error:
                print(f"❌ Could not save heatmap: {save_error}")
        plt.close()