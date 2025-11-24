"""
Multi-Asset Backtesting - HTML/Web Gallery Module

This module handles generation of web galleries with heatmaps,
HTML page creation, and web browser integration.
"""

import os
import webbrowser
from datetime import datetime
from .backtest_multi_asset_heatmaps import save_asset_heatmap_image


def generate_all_heatmaps_html(all_results, config, assets):
    """Generate all heatmaps, save as images, and create scrollable HTML page."""
    print(f"\n🔥 GENERATING ALL HEATMAPS & CREATING WEB PAGE")
    print("=" * 60)
    print(f"📊 Processing {len(assets)} assets...")
    
    # Create organized output directory structure
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    endpoint_clean = config['FACTOR_ENDPOINT'].replace('/', '_').replace('\\', '_')
    
    # Main folder for all multi-asset heatmaps
    main_folder = "multi_asset_heatmaps"
    # Subfolder for this specific run
    subfolder = f"{endpoint_clean}_{config['MODE']}_{config['TRADE_STYLE']}_{timestamp}"
    output_dir = os.path.join(main_folder, subfolder)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_images = []
    asset_data = []
    
    # Generate heatmap for each asset
    for i, asset in enumerate(assets):
        print(f"   {i+1}/{len(assets)}: Generating {asset} heatmap...")
        
        results_df = all_results[asset]['results']
        if len(results_df) == 0:
            print(f"      ⚠️ No data for {asset}, skipping...")
            continue
        
        # Save heatmap as image
        image_path = save_asset_heatmap_image(all_results[asset], asset, config, output_dir)
        if image_path:
            generated_images.append(image_path)
            
            # Collect asset stats for HTML
            best_result = results_df.iloc[0]  # Already sorted by SR
            asset_data.append({
                'name': asset,
                'image_path': os.path.basename(image_path),
                'best_sr': best_result['sr'],
                'best_window': best_result['window'],
                'best_threshold': best_result['threshold'],
                'best_trades': best_result['trades'],
                'total_strategies': len(results_df),
                'best_ar': best_result['ar'],
                'best_mdd': best_result['mdd'],
                'best_calmar': best_result['calmar']
            })
    
    if not generated_images:
        print("❌ No heatmaps generated")
        return
    
    # Create HTML page
    html_path = create_heatmap_html_page(asset_data, config, output_dir)
    
    # Extract filename from path for display
    html_filename = os.path.basename(html_path)
    
    print(f"✅ Generated {len(generated_images)} heatmaps")
    print(f"📁 Main folder: {main_folder}/")
    print(f"📂 Subfolder: {subfolder}/")
    print(f"🌐 HTML page: {html_filename}")
    print(f"📊 Configuration: {endpoint_clean} | {config['MODE']} | {config['TRADE_STYLE']}")
    print(f"⏰ Timestamp: {timestamp}")
    
    # Open in browser
    try:
        html_url = f"file://{os.path.abspath(html_path)}"
        webbrowser.open(html_url)
        print(f"🚀 Opening in browser: {html_url}")
        
        # Give user the direct path too
        print(f"\n💡 TIP: Organized folder structure:")
        print(f"   📁 Main: {os.path.abspath(main_folder)}")
        print(f"   📂 This run: {os.path.abspath(output_dir)}")
        print(f"   🌐 HTML: {os.path.abspath(html_path)}")
        print(f"   🗂️ All runs organized in subfolders - no clutter!")
        
    except Exception as e:
        print(f"⚠️ Could not open browser automatically: {e}")
        print(f"📂 Please open manually: {os.path.abspath(html_path)}")
        print(f"📁 Main folder: {os.path.abspath(main_folder)}")


def create_heatmap_html_page(asset_data, config, output_dir):
    """Create interactive HTML page with all heatmaps."""
    endpoint_clean = config['FACTOR_ENDPOINT'].replace('/', '_').replace('\\', '_')
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Asset Heatmap Gallery - {config['FACTOR_ENDPOINT']}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            line-height: 1.6;
        }}
        
        .navigation {{
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
            display: flex;
            gap: 10px;
        }}
        
        .nav-button {{
            padding: 10px 15px;
            background: rgba(255, 255, 255, 0.9);
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        }}
        
        .nav-button:hover {{
            background: #fff;
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
        }}
        
        .header {{
            text-align: center;
            padding: 60px 20px 40px;
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(10px);
            margin-bottom: 30px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        }}
        
        .header h1 {{
            font-size: 3em;
            margin-bottom: 20px;
            background: linear-gradient(45deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        .header p {{
            font-size: 1.2em;
            color: #666;
            margin-bottom: 30px;
        }}
        
        .stats-summary {{
            display: flex;
            justify-content: center;
            gap: 30px;
            flex-wrap: wrap;
            margin-bottom: 20px;
        }}
        
        .stat-box {{
            text-align: center;
            padding: 20px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border-radius: 15px;
            min-width: 120px;
            box-shadow: 0 6px 25px rgba(102, 126, 234, 0.3);
        }}
        
        .stat-box .number {{
            font-size: 2.5em;
            font-weight: bold;
            display: block;
        }}
        
        .stat-box .label {{
            font-size: 0.9em;
            opacity: 0.9;
        }}
        
        .config-info {{
            margin-top: 20px;
            padding: 15px;
            background: rgba(102, 126, 234, 0.1);
            border-radius: 10px;
            font-size: 0.9em;
            color: #555;
        }}
        
        .best-strategies-table {{
            margin: 30px auto 50px;
            max-width: 1200px;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        }}
        
        .table-header {{
            text-align: center;
            margin-bottom: 20px;
        }}
        
        .table-header h2 {{
            color: #667eea;
            font-size: 2em;
        }}
        
        .strategy-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        
        .strategy-table th,
        .strategy-table td {{
            padding: 12px;
            text-align: center;
            border: 1px solid #ddd;
        }}
        
        .strategy-table th {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            font-weight: bold;
        }}
        
        .strategy-table tr:nth-child(even) {{
            background-color: #f8f9ff;
        }}
        
        .strategy-table tr:hover {{
            background-color: #e8ebff;
            transform: scale(1.02);
            transition: all 0.3s ease;
        }}
        
        .asset-container {{
            max-width: 1400px;
            margin: 0 auto 50px;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            backdrop-filter: blur(10px);
        }}
        
        .asset-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 2px solid #667eea;
        }}
        
        .asset-title {{
            font-size: 2.5em;
            font-weight: bold;
            background: linear-gradient(45deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        .asset-metrics {{
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
        }}
        
        .metric {{
            text-align: center;
            padding: 15px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border-radius: 10px;
            min-width: 100px;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }}
        
        .metric-value {{
            font-size: 1.5em;
            font-weight: bold;
            display: block;
        }}
        
        .metric-label {{
            font-size: 0.8em;
            opacity: 0.9;
        }}
        
        .heatmap-container {{
            position: relative;
            text-align: center;
            margin-top: 20px;
        }}
        
        .heatmap-image {{
            max-width: 100%;
            height: auto;
            border-radius: 15px;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.2);
            transition: transform 0.3s ease;
            cursor: zoom-in;
        }}
        
        .heatmap-image:hover {{
            transform: scale(1.02);
        }}
        
        .zoom-controls {{
            margin-top: 15px;
            display: flex;
            justify-content: center;
            gap: 10px;
        }}
        
        .zoom-btn {{
            padding: 10px 20px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s ease;
        }}
        
        .zoom-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }}
        
        .asset-summary {{
            margin-top: 20px;
            padding: 20px;
            background: rgba(102, 126, 234, 0.1);
            border-radius: 10px;
            border-left: 5px solid #667eea;
        }}
        
        .asset-summary h3 {{
            color: #667eea;
            margin-bottom: 10px;
        }}
        
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}
        
        .summary-item {{
            padding: 10px;
            background: rgba(255, 255, 255, 0.7);
            border-radius: 8px;
            border: 1px solid rgba(102, 126, 234, 0.2);
        }}
        
        .summary-item strong {{
            color: #667eea;
        }}
        
        /* Modal for zoomed images */
        .modal {{
            display: none;
            position: fixed;
            z-index: 2000;
            padding-top: 50px;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0, 0, 0, 0.9);
        }}
        
        .modal-content {{
            margin: auto;
            display: block;
            width: 90%;
            max-width: 1200px;
            border-radius: 10px;
        }}
        
        .close {{
            position: absolute;
            top: 15px;
            right: 35px;
            color: #f1f1f1;
            font-size: 40px;
            font-weight: bold;
            transition: 0.3s;
            cursor: pointer;
        }}
        
        .close:hover {{
            color: #bbb;
        }}
        
        @media (max-width: 768px) {{
            .asset-header {{
                flex-direction: column;
                text-align: center;
                gap: 15px;
            }}
            .asset-metrics {{
                justify-content: center;
            }}
            .stats-summary {{
                flex-direction: column;
                align-items: center;
            }}
        }}
    </style>
</head>
<body>
    <div class="navigation">
        <button class="nav-button" onclick="window.scrollTo(0, 0)">⬆️ Top</button>
        <button class="nav-button" onclick="window.scrollTo(0, document.body.scrollHeight)">⬇️ Bottom</button>
    </div>

    <div class="header">
        <h1>🔥 Multi-Asset Heatmap Gallery</h1>
        <p><strong>{config['FACTOR_ENDPOINT']}</strong> | {config['TIMEFRAME']} | {config['TRADE_STYLE']} {config['STRATEGY_TYPE']} | Mode: {config['MODE']}</p>
        
        <div class="stats-summary">
            <div class="stat-box">
                <span class="number">{len(asset_data)}</span>
                <span class="label">Assets</span>
            </div>
            <div class="stat-box">
                <span class="number">{max(asset['best_sr'] for asset in asset_data):.3f}</span>
                <span class="label">Best SR</span>
            </div>
            <div class="stat-box">
                <span class="number">{sum(asset['total_strategies'] for asset in asset_data):,}</span>
                <span class="label">Total Strategies</span>
            </div>
                         <div class="stat-box">
                 <span class="number">{max(asset['best_ar'] for asset in asset_data) * 100:.1f}%</span>
                 <span class="label">Best AR</span>
             </div>
        </div>
        
        <div class="config-info">
            <strong>Configuration:</strong>
            Transformation: {config.get('TRANSFORMATION', 'None')} | 
            Multi-factor: {config.get('MULTI_FACTOR', 'off')}
            Delay: {'Enabled' if config.get('ENABLE_DELAY') else 'Disabled'} | 
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>

    <!-- Best Strategies Summary Table -->
    <div class="best-strategies-table">
        <div class="table-header">
            <h2>🥇 BEST STRATEGY PER ASSET</h2>
        </div>
        <div class="table-content">
            <table class="strategy-table">
                <thead>
                    <tr>
                        <th>Rank</th>
                        <th>Asset</th>
                        <th>Window</th>
                        <th>Threshold</th>
                        <th>Sharpe Ratio</th>
                        <th>Ann. Return</th>
                        <th>Max DD</th>
                        <th>Calmar</th>
                        <th>Trades</th>
                    </tr>
                </thead>
                <tbody>"""

    # Add best strategies table rows (sorted by Sharpe Ratio)
    sorted_assets = sorted(asset_data, key=lambda x: x['best_sr'], reverse=True)
    for rank, asset in enumerate(sorted_assets, 1):
        html_content += f"""
                    <tr>
                        <td><strong>#{rank}</strong></td>
                        <td><strong>{asset['name']}</strong></td>
                        <td>{asset['best_window']:.0f}</td>
                        <td>{asset['best_threshold']:.3f}</td>
                        <td><strong>{asset['best_sr']:.3f}</strong></td>
                        <td>{asset['best_ar'] * 100:.1f}%</td>
                        <td>{asset['best_mdd'] * 100:.1f}%</td>
                        <td>{asset['best_calmar']:.3f}</td>
                        <td>{asset['best_trades']:.0f}</td>
                    </tr>"""

    html_content += """
                </tbody>
            </table>
        </div>
    </div>

    <!-- Individual Asset Heatmaps -->"""

    # Add each asset heatmap
    for asset in asset_data:
        html_content += f"""
    <div class="asset-container" id="{asset['name'].lower()}">
        <div class="asset-header">
            <div class="asset-title">📊 {asset['name']}</div>
            <div class="asset-metrics">
                <div class="metric">
                    <span class="metric-value">{asset['best_sr']:.3f}</span>
                    <span class="metric-label">Best SR</span>
                </div>
                <div class="metric">
                    <span class="metric-value">{asset['best_ar'] * 100:.1f}%</span>
                    <span class="metric-label">Best AR</span>
                </div>
                <div class="metric">
                    <span class="metric-value">{asset['best_mdd'] * 100:.1f}%</span>
                    <span class="metric-label">Max DD</span>
                </div>
                <div class="metric">
                    <span class="metric-value">{asset['total_strategies']:,}</span>
                    <span class="metric-label">Strategies</span>
                </div>
            </div>
        </div>
        
        <div class="heatmap-container">
            <img src="{asset['image_path']}" alt="{asset['name']} Heatmap" class="heatmap-image" 
                 onclick="openModal(this.src)" id="img-{asset['name'].lower()}">
            <div class="zoom-controls">
                <button class="zoom-btn" onclick="zoomImage('img-{asset['name'].lower()}', 1.2)">🔍 Zoom In</button>
                <button class="zoom-btn" onclick="zoomImage('img-{asset['name'].lower()}', 0.8)">🔍 Zoom Out</button>
                <button class="zoom-btn" onclick="resetZoom('img-{asset['name'].lower()}')">🔄 Reset</button>
                <button class="zoom-btn" onclick="openModal(document.getElementById('img-{asset['name'].lower()}').src)">📺 Full Screen</button>
            </div>
        </div>
        
        <div class="asset-summary">
            <h3>📈 {asset['name']} Best Strategy Details</h3>
            <div class="summary-grid">
                <div class="summary-item">
                    <strong>Window:</strong> {asset['best_window']:.0f} periods
                </div>
                <div class="summary-item">
                    <strong>Threshold:</strong> {asset['best_threshold']:.3f}
                </div>
                <div class="summary-item">
                    <strong>Sharpe Ratio:</strong> {asset['best_sr']:.3f}
                </div>
                <div class="summary-item">
                    <strong>Annual Return:</strong> {asset['best_ar'] * 100:.1f}%
                </div>
                <div class="summary-item">
                    <strong>Max Drawdown:</strong> {asset['best_mdd'] * 100:.1f}%
                </div>
                <div class="summary-item">
                    <strong>Calmar Ratio:</strong> {asset['best_calmar']:.3f}
                </div>
                <div class="summary-item">
                    <strong>Number of Trades:</strong> {asset['best_trades']:.0f}
                </div>
                <div class="summary-item">
                    <strong>Total Strategies:</strong> {asset['total_strategies']:,}
                </div>
            </div>
        </div>
    </div>"""

    # Close HTML and add JavaScript
    html_content += """
    
    <!-- Modal for full-screen images -->
    <div id="imageModal" class="modal">
        <span class="close" onclick="closeModal()">&times;</span>
        <img class="modal-content" id="modalImage">
    </div>

    <script>
        let currentZoom = {};
        
        function zoomImage(imageId, factor) {
            const img = document.getElementById(imageId);
            if (!currentZoom[imageId]) {
                currentZoom[imageId] = 1;
            }
            currentZoom[imageId] *= factor;
            
            // Limit zoom range
            currentZoom[imageId] = Math.max(0.5, Math.min(3, currentZoom[imageId]));
            
            img.style.transform = `scale(${currentZoom[imageId]})`;
            img.style.transformOrigin = 'center';
        }
        
        function resetZoom(imageId) {
            const img = document.getElementById(imageId);
            currentZoom[imageId] = 1;
            img.style.transform = 'scale(1)';
        }
        
        function openModal(imageSrc) {
            const modal = document.getElementById('imageModal');
            const modalImg = document.getElementById('modalImage');
            modal.style.display = 'block';
            modalImg.src = imageSrc;
        }
        
        function closeModal() {
            document.getElementById('imageModal').style.display = 'none';
        }
        
        // Close modal on click outside image
        window.onclick = function(event) {
            const modal = document.getElementById('imageModal');
            if (event.target == modal) {
                modal.style.display = 'none';
            }
        }
        
        // Keyboard shortcuts
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape') {
                closeModal();
            }
        });
        
        // Add click-to-zoom functionality
        document.querySelectorAll('.heatmap-image').forEach(img => {
            img.addEventListener('click', function() {
                if (this.style.transform && this.style.transform !== 'scale(1)') {
                    resetZoom(this.id);
                } else {
                    zoomImage(this.id, 1.5);
                }
            });
        });
    </script>
</body>
</html>"""

    # Save HTML file with descriptive name
    html_filename = f"multi_asset_heatmaps_{endpoint_clean}_{config['MODE']}_{config['TRADE_STYLE']}.html"
    html_path = os.path.join(output_dir, html_filename)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    return html_path 