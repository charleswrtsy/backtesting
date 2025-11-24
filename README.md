# Cryptocurrency Trading & Backtesting System

A sophisticated algorithmic trading system that combines on-chain analytics with traditional technical analysis for cryptocurrency trading. The system features comprehensive backtesting capabilities, real-time strategy execution, and performance tracking.

## 🔥 Latest Updates

### **🚀 Complete Production System (NEW!)**
- **📱 Telegram Remote Control** - emergency system management via Telegram bot
- **🔄 Automated Start/Stop Scripts** - one-command system startup and shutdown
- **📊 Real-time System Monitoring** - CPU, memory, process monitoring with alerts
- **🎯 tmux Session Management** - persistent 24/7 operation with organized windows
- **⚙️ Centralized Configuration** - single `trading_config.py` for all settings
- **🛡️ External Monitoring** - UptimeRobot integration for server health
- **💾 Persistent Storage** - all multi-asset results auto-saved with descriptive names
- **📈 Enhanced Strategy Range** - 0-49 strategy viewing in all multi-asset modes

### **🚀 AWS Ubuntu Deployment & Production Setup**
- **🌐 Complete AWS Ubuntu migration guide** - detailed step-by-step setup for cost-effective cloud deployment
- **💻 VS Code Remote SSH integration** - seamless development environment with remote Linux instance
- **📦 Virtual environment setup** - isolated Python environment with zero performance impact
- **⚡ Requirements.txt** - comprehensive dependency management with version specifications
- **💰 Cost optimization** - Ubuntu vs Windows Server (3x cost savings: ~$25/month vs ~$75/month)
- **🔒 Security best practices** - SSH key setup, file permissions, and secure connections
- **📱 Drag-and-drop file transfer** - easy file management through VS Code interface

### **🎯 MAJOR ENHANCEMENT: Persistent Multi-Asset Storage System (NEW!)**
- **📂 Mode 8: Load Saved Multi-Asset Results** - resume sessions without re-running optimizations
- **💾 Auto-save system** - all multi-asset runs automatically saved with descriptive names
- **🏷️ Intelligent session naming** - `indicators_sopr_value_zscore_1h_momentum01_20250728_155939`
- **📊 Rich session display** - instantly see endpoint, mode, timeframe, strategy type, features
- **⚡ Instant access** - load any previous session in seconds, no waiting
- **🔍 Full feature preservation** - all capabilities work in loaded sessions
- **💿 Smart storage** - ~105-439 MB for 10 assets (compressed, efficient)

### **🚀 Expanded Strategy Analysis (0-49 Range!)**
- **📊 View top 50 strategies** instead of 20 in both Mode 6 and loaded sessions
- **🎯 Individual strategy viewing (0-49)** - click any number for full PnL analysis
- **📈 Enhanced strategy selection** - more options for portfolio optimization
- **🔄 Consistent experience** - same 0-49 range across all multi-asset modes

### **Multi-Asset Optimization System (ENHANCED!)**
- **🚀 Mode 6: Multi-Asset Full Optimization & Comparison** - complete parallel optimization
- **🧹 Mode 7: Cache Management** - clear/show optimization cache status
- **📊 Interactive heatmap viewer** with 5 different viewing modes
- **🌐 Web gallery generation** with beautiful HTML pages and zoom controls
- **⚡ Intelligent caching** system for both optimization and walk-forward results
- **🏗️ Modular architecture** - clean separation into focused components (available but not active)
- **🛠️ Major bug fixes** - resolved import errors, f-string formatting, and None handling issues

### **Performance Tracking Enhancements**
- **⚙️ Config weights integration** - use predefined weights from `strategy_config.py`
- **📈 New "Combined (Config Weights)" PnL curve** with full performance metrics
- **📊 Enhanced metrics table** with config weight column
- **🎯 Strategic portfolio analysis** based on your optimized weight configurations
- **✅ Removed redundant user weights** - cleaner visualization with 7 distinct schemes

## 🌟 Features

### 📊 **Enhanced Backtesting Engine**
- **Multi-asset strategy testing** (BTC, ETH, SOL, BNB, XRP, ADA, LINK)
- **Parallel optimization** with 3 concurrent workers for faster results
- **Interactive heatmap visualization** with side-by-side comparisons
- **Web-based gallery generation** with zoom and full-screen capabilities
- **Individual strategy deep-dive** identical to single-asset mode
- Historical performance analysis with walk-forward validation
- Multiple trading modes: zscore, robust, percentile, RSI, MACD
- Strategy types: Long-only, Short-only, Long-short
- Advanced position sizing and risk management
- Time delay simulation for realistic trading conditions

### 📈 **Data Management**
- Real-time data fetching from Glassnode API
- On-chain metrics and traditional price data
- Automated data validation and quality checks
- Efficient data storage and retrieval
- Support for both hourly (1h) and daily (24h) timeframes

### 🚀 **Production Trading System**
- Real-time strategy execution engine
- Portfolio-level position management
- Risk management and position sizing
- Performance monitoring and caching
- Modular architecture for easy strategy addition

### 📋 **Performance Analytics**
- Comprehensive performance metrics (Sharpe ratio, Calmar ratio, etc.)
- Interactive visualizations with Plotly
- Portfolio optimization and weight allocation
- Drawdown analysis and risk assessment
- Buy-and-hold comparisons

## 🚀 AWS Ubuntu Deployment Guide

### **💰 Cost-Effective Cloud Setup**

**AWS Ubuntu vs Windows Server:**
```
Ubuntu t3.medium (Recommended):
• 2 vCPU, 4GB RAM, 20GB SSD
• ~$25/month
• ✅ Perfect for trading system
• ✅ Same performance as Windows
• ✅ VS Code Remote SSH support

Windows Server (Not recommended):
• Same specs: ~$75/month
• 3x more expensive
• Same performance, higher cost
```

### **🔧 Step-by-Step AWS Setup**

#### **1. Launch Ubuntu Instance**
```bash
AWS Console → EC2 → Launch Instance
• Name: "trading-system-ubuntu"
• OS: Ubuntu Server 24.04 LTS (Free tier eligible)
• Instance type: t3.medium (or t3.small for testing)
• Key pair: Create new → Download .pem file
• Storage: 20GB gp3 (general purpose SSD)
• Security Group: Allow SSH (port 22) from your IP
```

#### **2. Connect via Terminal (Test)**
```bash
# Download your key to secure location
/Users/your_username/path/to/trading-key.pem

# Set correct permissions (CRITICAL!)
chmod 400 /path/to/trading-key.pem

# Connect using PUBLIC IP (not private!)
ssh -i "/path/to/trading-key.pem" ubuntu@52.195.165.27
# ✅ Success: ubuntu@ip-172-31-1-55:~$
```

#### **3. Setup VS Code Remote SSH**
```bash
# Install VS Code Extension: "Remote - SSH"
# Open VS Code → Command Palette (Cmd+Shift+P)
# Type: "Remote-SSH: Connect to Host"
# Add new SSH target:

Host trading-ubuntu
    HostName 52.195.165.27  # Use YOUR public IP
    User ubuntu
    ForwardAgent yes
    IdentityFile '/Users/your_username/path/to/trading-key.pem'

# Save and connect
# VS Code will install VS Code Server automatically
```

#### **4. Setup Python Environment**
```bash
# In VS Code terminal (connected to Ubuntu):
sudo apt update
sudo apt install python3 python3-pip python3-venv -y

# Create virtual environment
python3 -m venv trading_env

# VS Code will detect it automatically and ask:
# "We noticed a new virtual environment"
# Click: [✅ Yes]

# Or select manually:
# Cmd+Shift+P → "Python: Select Interpreter"
# Choose: "trading_env (Python 3.12.3)"
```

#### **5. Install Dependencies**
```bash
# VS Code activates environment automatically
# Terminal shows: (trading_env) ubuntu@ip-172-31-1-55:~$

# Install all requirements
pip install -r requirements.txt

# Or install manually:
pip install pandas numpy matplotlib plotly seaborn scipy requests tqdm
```

#### **6. Transfer Trading System**
```bash
# Method 1: VS Code Drag & Drop (EASIEST!)
# Open VS Code file explorer (left panel)
# Drag your entire 'production_team_2025July' folder
# From your Mac directly into VS Code file explorer
# Files transfer automatically!

# Method 2: SCP Command
scp -i "trading-key.pem" -r /path/to/production_team_2025July ubuntu@52.195.165.27:~/

# Method 3: Git (if using version control)
git clone https://github.com/your-repo/production_team_2025July.git
```

#### **7. Configure & Test**
```bash
# Navigate to trading system
cd production_team_2025July

# Update configuration files
nano get_data/config_glassnode.py
# Add your API key

# Test the system
cd backtest/
python backtest_main.py
# ✅ Should work identical to local Mac!
```

### **🎯 Virtual Environment Benefits**

**Performance: Identical to System Python**
```bash
# No performance difference:
System Python:     100% speed
Virtual Env:       100% speed (same interpreter)

# Memory usage difference: <1MB (negligible on 4GB+ systems)
```

**VS Code Integration:**
```
┌─ VS Code Ubuntu ─────────────────────────────────────┐
│ 🐍 Python 3.12.3 ('trading_env': venv) 🟢          │
│ ┌─ Terminal ────────────────────────────────────────┐│
│ │ (trading_env) ubuntu@ip-172-31-1-55:~$           ││
│ │ python backtest_main.py                          ││
│ │ ✅ System ready for optimization...               ││
│ └──────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────┘
```

**Professional Benefits:**
- 🔒 **Isolated packages** - no conflicts with system
- 📦 **Reproducible environment** - exact package versions
- 🎯 **Easy management** - activate/deactivate as needed
- 🔄 **Version control** - requirements.txt tracks dependencies
- ⚡ **VS Code integration** - automatic activation and detection

### **📊 Memory Optimization**

**For Cost Savings (if needed):**
```bash
# Current optimization for memory usage:
# backtest_main.py → WINDOW_LIST reduced to 50-500 (was 50-2000)
# Prevents 'zsh: killed' errors on smaller instances

# If still hitting memory limits:
# 1. Use t3.medium (4GB RAM) instead of t3.small (2GB)
# 2. Or reduce WINDOW_LIST further: range(50, 300, 25)
# 3. Monitor with: htop or free -h
```

## 🚀 Installation & Setup

### **Prerequisites**

#### **Option 1: Local Mac/Windows Setup**
```bash
# Install Python 3.8+ and pip
pip install -r requirements.txt
```

#### **Option 2: AWS Ubuntu Setup (Recommended for Production)**
```bash
# Follow AWS Ubuntu Deployment Guide above
# Complete setup in 15-20 minutes
# Professional development environment with cloud scalability
```

### **🔧 Dependencies (requirements.txt)**

The system includes a comprehensive `requirements.txt` file:

```txt
# Core Data Science Libraries
pandas>=2.0.0          # Data manipulation and analysis
numpy>=1.24.0           # Numerical computing
scipy>=1.10.0           # Scientific computing and statistics

# Visualization Libraries  
matplotlib>=3.7.0       # Static plots and heatmaps
plotly>=5.15.0          # Interactive charts and PnL curves
seaborn>=0.12.0         # Enhanced statistical visualizations

# Web and API Libraries
requests>=2.31.0        # HTTP requests for data fetching

# Progress and Utility Libraries
tqdm>=4.65.0            # Progress bars for optimization loops

# Development Tools (Optional)
jupyter>=1.0.0          # Notebook support
ipython>=8.0.0          # Enhanced Python shell
```

**Install all dependencies:**
```bash
# Virtual environment (recommended):
python3 -m venv trading_env
source trading_env/bin/activate  # Linux/Mac
# trading_env\Scripts\activate   # Windows
pip install -r requirements.txt

# Or system-wide:
pip install -r requirements.txt
```

### **1. Configure API Access**
Update `get_data/config_glassnode.py` with your Glassnode API key:
```python
API_KEY = "your_glassnode_api_key_here"
```

### **2. Fetch Initial Data**
```bash
cd get_data/
python get_data_simple.py
# Select option 2 for "First Run Mode" to fetch historical data
```

### **3. Run Backtesting**
```bash
cd backtest/
python backtest_main.py
```

### **4. Execute Production Strategies**
```bash
cd strategy/
python strategy_main.py --info          # View system status
python strategy_main.py                 # Run single cycle (test)
python strategy_main.py --continuous    # Run continuously
```

### **5. Analyze Performance**
```bash
python performance_track.py
```

## 🚀 Production System (NEW!)

### **One-Command Management**
```bash
# Start everything
python3 startup_trading.py

# Stop everything  
python3 stop_trading.py

# Check status
tmux attach -t {TMUX_SESSION_NAME}
```

### **Telegram Remote Control**
```bash
# Emergency commands via Telegram
/status          # Quick system overview
/processes       # All Python processes
/restart_tmux    # Emergency restart
/overview        # Detailed system analysis
/screenshot      # tmux window content
```

### **Real-time Monitoring**
- **CPU/Memory alerts** when thresholds exceeded
- **Process monitoring** with automatic restarts
- **tmux session status** tracking
- **Hourly heartbeat** messages
- **External monitoring** via UptimeRobot

### **tmux Session Organization**
```
Window 0: get_data    - Data fetching (Continuous Mode)
Window 1: strat       - Strategy engine
Window 2: binance_BTC - BTC trading client
Window 3: binance_ETH - ETH trading client  
Window 4: overview    - Resource overview monitor
Window 5: monitor     - System monitoring
```

### **Centralized Configuration**
All settings in `trading_config.py`:
- Session name and window definitions
- Process stopping lists
- Monitoring thresholds
- Working directory paths
- Virtual environment paths

## 🚀 Multi-Asset Optimization System

The system now offers enhanced mode selection:

```
📊 BACKTESTING SYSTEM
🎯 Asset: BTC | Factor: indicators/sopr_zscore
📈 Mode: backtest | Style: long
============================================================

1: Single Optimization (Grid Search)
2: Single Walk-Forward Analysis  
3: Combined Optimization + Walk-Forward
4: Fixed Parameter Backtest
5: Multi-Factor Analysis
6: Multi-Asset Full Optimization & Comparison  ← ENHANCED!
7: Cache Management (Clear/Show Cache)         ← ENHANCED!
8: Load Saved Multi-Asset Results              ← NEW!
```

### **How to Use Multi-Asset Mode (Mode 6)**

1. **Start the system**:
   ```bash
   cd backtest/
   python backtest_main.py
   # Select option 6: Multi-Asset Full Optimization & Comparison
   ```

2. **Select assets** (or press Enter for all):
   ```
   Available assets: ['BNB', 'XRP', 'SOL', 'BTC', 'ETH', 'ADA', 'LINK']
   Enter assets to analyze: BTC,ETH,SOL
   ```

3. **Choose viewing mode**:
   ```
   1: View single asset heatmap (full size)
   2: Compare two assets side-by-side  
   3: Navigate through all assets with next/previous
   4: Skip heatmap viewing
   5: Generate all heatmaps & create scrollable web page 🌐
   ```

4. **Optional strategy selection**:
   ```
   Proceed to strategy selection now? (y/n): y
   # Select strategies from each asset for combined PnL comparison
   ```

5. **Interactive navigation**:
   ```
   1: Strategy selection & combined PnL comparison
   2: View individual asset details  ← Click 0-49 for strategy PnL!
   3: Go back to heatmap viewer
   4: Generate web gallery
   5: View current results summary
   6: Exit multi-asset mode
   ```

### **Cache Management Mode (Mode 7)**

Efficiently manage optimization cache for faster re-runs:

```bash
# Start cache management
python backtest_main.py
# Select option 7: Cache Management

=== CACHE MANAGEMENT ===
Current cache status: 3 assets cached

1: Show cache details
2: Clear all cache
3: Return to main menu

Enter choice (1, 2, or 3): 1

📊 OPTIMIZATION CACHE STATUS:
✅ BTC: 400 results cached (optimization + walk-forward)
✅ ETH: 400 results cached (optimization + walk-forward)  
✅ SOL: 400 results cached (optimization + walk-forward)
💾 Total cache size: ~2.1 MB
⚡ Cache enables instant re-runs for Mode 6
```

**Cache Benefits:**
- **⚡ Instant re-runs** - cached results load in <1 second vs 5-10 minutes
- **💾 Efficient storage** - compressed results with minimal disk usage
- **🔄 Persistent** - cache survives system restarts
- **🧹 Manageable** - easy clear/view options

### **Persistent Storage System (Mode 8)**

Never lose your optimization work again! The system automatically saves all multi-asset runs:

```bash
# Load any previous session
python backtest_main.py
# Select option 8: Load Saved Multi-Asset Results

💾 SAVED MULTI-ASSET RESULTS
==================================================
 1. indicators_sopr_value_zscore_1h_momentum01_20250728_155939
    📅 2025-07-28 15:59
    📈 indicators/sopr → value → zscore
    ⏰ 1h | momentum01 | Multi-Factor | Delay: 10min
    🎯 7 assets: BTC, ETH, SOL ...
    📊 1,260 strategies | 💾 439.2 MB
    ✅ Has selected strategies

 2. market_price_usd_close_value_percentile_24h_momentum02_20250728_120315
    📅 2025-07-28 12:03
    📈 market/price_usd_close → value → percentile
    ⏰ 24h | momentum02
    🎯 5 assets: BTC, ETH, ADA ...
    📊 900 strategies | 💾 201.3 MB

Options: L (Load), D (Delete), Q (Quit)
```

**Mode 8 Features:**
```
🎯 LOADED SESSION MENU
========================================
1: View combined results table
2: View individual asset heatmaps          ← QUICK & SIMPLE
3: Interactive asset details (view 0-49)   ← FULL FEATURES  
4: Select strategies and create PnL comparison
5: Generate web gallery
6: View saved strategy comparison (if available)
Q: Quit
```

**Storage Benefits:**
- **🏷️ Descriptive names** - instantly identify configuration from filename
- **📊 Rich metadata** - see endpoint, mode, timeframe, features at a glance
- **⚡ Instant loading** - resume analysis in seconds, not minutes
- **💿 Efficient compression** - ~105-439 MB for 10 assets depending on data
- **🔒 Cloud backup** - stored in your OneDrive for automatic sync
- **🎯 Full compatibility** - all features work in loaded sessions

**Session Location:**
```
/Users/your_username/.../production_team_2025July/saved_results/
└── indicators_sopr_value_zscore_1h_momentum01_20250728_155939/
    ├── config.json                        # Complete configuration
    ├── optimization/                       # All strategy results
    │   ├── BTC_results.csv    (97KB)      # All strategies for BTC
    │   ├── ETH_results.csv    (97KB)      # All strategies for ETH  
    │   └── ...
    ├── best_strategies/                    # Top 50 detailed data
    │   ├── BTC_best.pkl.gz    (88MB)      # Full backtest data
    │   ├── ETH_best.pkl.gz    (75MB)      # Full backtest data
    │   └── ...
    └── data/                               # Base data for analysis
        ├── BTC_data.pkl.gz    (2.8MB)     # Price/indicator data
        ├── ETH_data.pkl.gz    (2.6MB)     # Price/indicator data
        └── ...
```

### **Web Gallery Features**

The system generates beautiful interactive web galleries:

- **📱 Responsive design** - works on desktop, tablet, mobile
- **🔍 Zoom controls** - in-page zoom and full-screen modal viewing
- **📊 Summary tables** - best strategies ranked by performance  
- **🗂️ Organized structure** - timestamped folders prevent clutter
- **⌨️ Keyboard shortcuts** - ESC to close, click to zoom

Example output structure:
```
multi_asset_heatmaps/
└── indicators_sopr_zscore_long_20241201_143022/
    ├── heatmap_btc.png
    ├── heatmap_eth.png
    ├── heatmap_sol.png
    └── multi_asset_heatmaps_indicators_sopr_zscore_long.html  ← Open this!
```

## 🏗️ System Architecture

```
├── backtest/               # Backtesting engine (enhanced with multi-asset)
├── strategy/              # Production trading system
├── get_data/              # Data fetching and management
├── performance_track.py   # Performance analysis tools
├── multi_asset_heatmaps/  # Generated web galleries
├── startup_trading.py     # Production system startup
├── stop_trading.py        # Production system shutdown
├── telegram_control.py    # Telegram remote control
├── monitor_system.py      # Real-time system monitoring
├── trading_config.py      # Centralized configuration
├── overview_monitor.sh    # Resource overview script
└── *.py                   # Standalone scripts and utilities
```

### **Core Components**

#### **Production System** (NEW!)
- `startup_trading.py` - **One-command system startup** with tmux session creation
- `stop_trading.py` - **One-command system shutdown** with process cleanup
- `telegram_control.py` - **Telegram remote control** for emergency management
- `monitor_system.py` - **Real-time monitoring** with CPU/memory alerts
- `trading_config.py` - **Centralized configuration** for all settings
- `overview_monitor.sh` - **Resource overview** script for tmux window

#### **Backtesting System** (`backtest/`)
- `backtest_main.py` - Main backtesting entry point
- `backtest_core.py` - Core backtesting logic
- `backtest_data_loader.py` - Data loading and preparation
- `backtest_metrics.py` - Performance metrics calculation
- `backtest_walk_forward.py` - Walk-forward analysis
- `backtest_*` - Various specialized modules

#### **🔥 Multi-Asset System** (`backtest/`)
- `backtest_multi_asset_optimization.py` - **Main orchestrator (ACTIVE)** - fully functional system
- `backtest_multi_asset_core.py` - Core optimization logic ⭐ (prepared for future use)
- `backtest_multi_asset_heatmaps.py` - Heatmap generation & viewing ⭐ (prepared for future use)
- `backtest_multi_asset_strategy_selection.py` - Strategy comparison ⭐ (prepared for future use) 
- `backtest_multi_asset_html.py` - Web gallery generation ⭐ (prepared for future use)
- `backtest_multi_asset_menu.py` - Interactive menus & navigation ⭐ (prepared for future use)
- `backtest_multi_asset_individual.py` - Individual strategy analysis ⭐ (prepared for future use)

### **Modular Architecture Benefits**

The multi-asset system has modular components prepared for future migration:

| Module | Purpose | Lines | Key Functions | Status |
|--------|---------|-------|---------------|--------|
| `core.py` | Optimization logic | ~200 | `run_single_asset_optimization`, `run_parallel_optimization` | 📦 Prepared |
| `heatmaps.py` | Visualization | ~350 | `create_multi_asset_heatmaps`, `save_asset_heatmap_image` | 📦 Prepared |
| `strategy_selection.py` | Strategy comparison | ~300 | `interactive_strategy_selection`, `create_combined_pnl_comparison` | 📦 Prepared |
| `html.py` | Web generation | ~400 | `generate_all_heatmaps_html`, `create_heatmap_html_page` | 📦 Prepared |
| `menu.py` | Navigation | ~200 | `post_comparison_menu`, `strategy_selection_confirmation` | 📦 Prepared |
| `individual.py` | Strategy analysis | ~250 | `view_individual_asset_details`, `show_individual_strategy_pnl` | 📦 Prepared |
| `optimization.py` | **Main system** | ~1847 | **ALL FUNCTIONS - ACTIVE SYSTEM** | ✅ **Active** |

**Current Status:**
- **✅ Stable system**: Using `backtest_multi_asset_optimization.py` (fully functional)
- **📦 Modular components**: Ready for future migration when appropriate
- **🛡️ Priority on stability**: Reverted to working system when modularization introduced bugs
- **🔄 Future migration**: Modular components available for gradual, safer transition

**Benefits (when fully migrated):**
- **🧹 Maintainability**: Each module has a single responsibility
- **🔧 Extensibility**: Easy to add new features without affecting others
- **🐛 Debugging**: Isolated functionality makes bugs easier to trace
- **🧪 Testing**: Individual components can be tested independently

#### **Strategy System** (`strategy/`)
- `strategy_main.py` - Production system entry point
- `strategy_engine.py` - Real-time execution engine
- `strategy_core.py` - Core strategy implementation
- `strategy_config.py` - Strategy configurations
- `indicator_calculator.py` - Technical indicator calculations
- `data_validator.py` - Data quality validation

#### **Data Management** (`get_data/`)
- `get_data_simple.py` - Main data fetching system
- `config_glassnode.py` - API configuration

## 🚀 Quick Start

### **Option 1: Local Development**
```bash
# Install dependencies
pip install -r requirements.txt

# Configure API access
# Edit get_data/config_glassnode.py with your API key

# Fetch data and run backtesting
cd get_data/ && python get_data_simple.py
cd backtest/ && python backtest_main.py
```

### **Option 2: Production Setup (Recommended)**
```bash
# 1. Setup AWS Ubuntu (see AWS Deployment Guide below)
# 2. Upload production_system/ folder to server
# 3. Start production system

# One-command startup
python3 production_system/startup_trading.py

# Check status
tmux attach -t {TMUX_SESSION_NAME}

# Stop system
python3 production_system/stop_trading.py

# Emergency restart via Telegram
/restart_tmux
```

### **Production Features**
- **📱 Telegram Control**: Emergency remote management
- **🔄 Auto Start/Stop**: One-command system management
- **📊 Real-time Monitoring**: CPU, memory, process alerts
- **💾 Persistent Storage**: Auto-saved multi-asset results
- **🎯 tmux Sessions**: 24/7 operation with organized windows

## 📊 Strategy Configuration

### **Available Assets**
- **BTC**: 18 strategies (14 daily + 4 hourly)
- **ETH**: 4 strategies (daily options-based)

### **Strategy Types**
- `01` - Long-only strategies
- `02` - Short-only strategies  
- `03` - Long-short strategies

### **Trading Modes**
- **zscore** - Z-score normalization
- **robust** - Robust statistical methods
- **percentile** - Percentile-based signals
- **rsi** - Relative Strength Index
- **macd** - Moving Average Convergence Divergence
- **maDiff** - Moving average deviation

### **Example Strategy Configuration**
```python
{
    'name': 'strat_2',
    'factor': 'indicators/unrealized_profit_more_155_BTC_24h',
    'x': 45,           # Window parameter
    'y': 1.7,          # Threshold parameter
    'strategy_type': '01',      # Long-only
    'trade_style': 'momentum',  # Trading style
    'mode': 'zscore',          # Calculation mode
    'frequency': 'daily'       # Execution frequency
}
```

## 📈 Data Sources

### **On-Chain Metrics (Glassnode)**
- Market metrics (MVRV, price, market cap)
- Network indicators (active addresses, transaction volume)
- Derivatives (options skew, futures open interest)
- Mining data (hash rate, thermocap)
- Holder behavior (HODL waves, supply distribution)

### **Supported Metrics Examples**
- `indicators/unrealized_profit_more_155`
- `derivatives/options_25delta_skew_1_month`
- `market/mvrv_more_155`
- `indicators/reserve_risk`
- `addresses/supply_balance_100_1k`

## 🎯 Usage Examples

### **Basic Backtesting**
```bash
# Configure parameters in backtest_main.py
ASSET = 'BTC'
STRATEGY_TYPE = '01'  # Long-only
MODE = 'zscore'
TIMEFRAME = '24h'

# Run backtesting
python backtest_main.py
```

### **Multi-Asset with Persistent Storage**
```bash
# First time: Run optimization and auto-save
python backtest_main.py
# Select 6: Multi-Asset Full Optimization
# Session auto-saved with descriptive name

# Later: Resume any previous session
python backtest_main.py
# Select 8: Load Saved Multi-Asset Results
# Pick from descriptive session list
# Full functionality available instantly
```

### **Production Trading**
```bash
# View system configuration
python strategy_main.py --info

# Test single execution cycle
python strategy_main.py

# Run continuously (production mode)
python strategy_main.py --continuous
```

### **Performance Analysis**
```bash
# Analyze strategy performance with delay simulation
python performance_track.py

# Configure date range and delay settings interactively
# Generates interactive charts and performance tables
```

#### **Enhanced Weighting System (NEW!)**

The performance tracker now includes **config weights** from your strategy configuration:

```
=== WEIGHTING SCHEMES (Normalized per Asset) ===
Equal Weights: [0.056, 0.056, 0.056, ...]
Config Weights: [0.071, 0.079, 0.039, ...]  ← NEW! From strategy_config.py
SR Weights: [0.056, 0.069, 0.04, ...]
SR*CR Weights: [0.085, 0.088, 0.034, ...]
SR*sqrt(CR) Weights: [0.07, 0.079, 0.038, ...]
SR/MDD Weights: [0.166, 0.074, 0.058, ...]
SR/sqrt(MDD) Weights: [0.1, 0.074, 0.05, ...]
```

**New Features:**
- **📈 "Combined (Config Weights)" PnL curve** - uses your strategically chosen weights
- **📊 Config weight column** in performance metrics table
- **🎯 Strategic comparison** - see how your config weights perform vs other schemes
- **⚡ Automatic extraction** - reads weights directly from `strategy/strategy_config.py`

**Example Output:**
```
Strategy               Sharpe  Calmar  AR     MDD    Config Wt  SR Wt   ...
strat_2_indicators_BTC 2.34    3.21    12.5%  3.9%   0.071      0.069   ...
strat_3_derivatives_BTC 1.87    2.45    8.2%   3.3%   0.079      0.079   ...
Combined (Config Weights) 2.18  2.89    11.3%  3.9%   -         -       ...
```

### **Data Management**
```bash
# Continuous data updates (5 days)
python get_data_simple.py  # Select option 1

# Full historical data fetch (2100 days)
python get_data_simple.py  # Select option 2
```

## 📊 Key Features

### **Advanced Backtesting**
- **Multi-factor Analysis**: Combine multiple on-chain metrics
- **Walk-forward Validation**: Out-of-sample testing
- **Time Delay Simulation**: Realistic execution delays
- **Position Sizing**: Dynamic position sizing based on signal strength
- **Risk Management**: Stop-loss, position limits, drawdown controls

### **Production Features**
- **Real-time Execution**: Scheduled strategy runs
- **Portfolio Management**: Multi-strategy position aggregation
- **Performance Caching**: Optimized calculation performance
- **Data Validation**: Automatic data quality checks
- **Error Handling**: Robust error recovery and logging

### **Performance Analytics**
- **Comprehensive Metrics**: Sharpe, Calmar, maximum drawdown
- **Interactive Visualizations**: Plotly-based charts
- **Portfolio Optimization**: Automatic weight calculation
- **Benchmark Comparisons**: Buy-and-hold performance comparison

## ⚙️ Configuration

### **Trading Parameters**
```python
# backtest_main.py
MAKER_FEE = 0.0004       # 0.04% maker fee
TAKER_FEE = 0.0004       # 0.04% taker fee
TRADE_SIZE = 1           # Position size multiplier
ENABLE_DELAY = True      # Enable realistic delay simulation
DELAY_TIME = 10          # 10-minute execution delay
```

### **Timing Configuration**
```python
# strategy/strategy_config.py
DAILY_RUN_HOUR = 8           # Daily strategies run at 08:00
TIMING_MINUTE_RANGE = 14     # Run during minutes 0-14
TIMING_SECOND_TRIGGER = 10   # Execute at :10 seconds
```

## 📊 Performance Metrics

The system calculates comprehensive performance metrics:

- **Sharpe Ratio**: Risk-adjusted returns
- **Calmar Ratio**: Return/Maximum Drawdown
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Annualized Return**: Yearly return percentage
- **Current Drawdown**: Real-time drawdown status
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profits/Gross losses

## 🛠️ Recent Bug Fixes & Improvements

### **🎯 Major New Features (Latest Session)**
- ✅ **Persistent storage system**: Complete Mode 8 implementation with auto-save
- ✅ **Intelligent session naming**: Descriptive filenames with endpoint, mode, timeframe details
- ✅ **Rich session display**: Enhanced menu showing configuration at a glance
- ✅ **Expanded strategy range**: 0-49 strategy viewing in all multi-asset modes
- ✅ **Dual-option menu**: Quick heatmaps (Option 2) + Full features (Option 3) in loaded sessions
- ✅ **Storage compatibility**: Handles both old and new session formats gracefully
- ✅ **Single asset fix**: Resolved plot_heatmap import error for normal backtesting

### **Critical Bug Fixes (Latest)**
- ✅ **Import error resolution**: Fixed missing `plotly.graph_objects`, `datetime`, and other imports
- ✅ **Mode selection integration**: Successfully integrated Modes 6, 7, 8 into main system
- ✅ **Cache management**: Fixed cache status display and clearing functionality
- ✅ **Stable system restoration**: Reverted from modularization when bugs occurred, prioritizing stability
- ✅ **Single asset compatibility**: Fixed UnboundLocalError for plot_heatmap in normal modes
- ✅ **Strategy range consistency**: Updated all displays and validation to support 0-49 range
- ✅ **Session compatibility**: Added graceful handling for older session formats

### **Multi-Asset System Enhancements**
- ✅ **Fixed f-string formatting errors**: Resolved `NoneType.__format__` errors with safe formatting
- ✅ **Individual strategy PnL analysis**: Now works identically to single-asset mode (0-49 range)
- ✅ **Optional strategy selection**: Added y/n confirmation after web generation
- ✅ **Parameter passing fixes**: Fixed `data_dict` parameter passing through function calls
- ✅ **None value handling**: Added comprehensive None checks for all strategy metrics
- ✅ **Modular architecture preparation**: Created focused modules (available but not active for stability)
- ✅ **Storage data enhancement**: Added multi-factor DataFrames to saved sessions
- ✅ **Display format fixes**: Corrected AR/MDD percentage display in best strategy table

### **Performance Tracking Enhancements**
- ✅ **Config weights integration**: Reads weights from `strategy_config.py` automatically
- ✅ **New combined PnL curve**: "Combined (Config Weights)" with full performance metrics
- ✅ **Enhanced metrics table**: Added config weight column for strategy analysis
- ✅ **Asset allocation support**: Handles BTC (18 strategies) and ETH (8 strategies) configurations
- ✅ **Weight normalization fixes**: Proper per-asset normalization to respect position limits
- ✅ **Redundant curve removal**: Eliminated duplicate "User Weights" curve for cleaner display

### **Error Handling Improvements**
- **Safe metric extraction** with default values for missing data
- **Type conversion safety** for window/threshold parameters
- **Exception handling** with detailed error messages and recovery
- **Graceful degradation** when optional data is missing
- **Debug output** for troubleshooting complex issues

### **Performance Optimizations**
- **Intelligent caching** for optimization results (instant re-runs)
- **Parallel processing** with 3 workers for multi-asset optimization
- **Dynamic walk-forward dates** based on strategy window length
- **Memory-efficient** data handling for large optimization runs

## 🔧 Advanced Features

### **Enhanced Multi-Asset Support**
- **7 major cryptocurrencies**: BTC, ETH, SOL, BNB, XRP, ADA, LINK
- **Parallel optimization**: 3 concurrent workers for faster results
- **Cross-asset comparison**: Side-by-side heatmaps and strategy analysis
- **Individual asset deep-dive**: Full PnL analysis identical to single-asset mode
- **Web gallery generation**: Beautiful HTML pages with interactive features

### **Interactive Analysis Tools**
- **Click any strategy number** (0-49) for complete PnL analysis
- **5 heatmap viewing modes**: Single, comparison, navigation, skip, web gallery
- **Zoom controls**: In-page zoom and full-screen modal viewing
- **Optional workflow**: Skip any step with y/n confirmations
- **Organized output**: Timestamped folders prevent file clutter

### **Time Delay Simulation**
- Simulates realistic trading conditions
- Accounts for data availability delays
- Uses 10-minute price data for accuracy

### **Strategy Transformation**
- Rate of Change (ROC)
- Fast Fourier Transform (FFT)
- Rolling moving averages
- Logarithmic transformations
- Signal inversion

### **Position Sizing Modes**
- **Threshold**: Binary positions (0, 1, -1)
- **Dynamic**: Proportional to signal strength
- **Custom**: User-defined sizing logic

## 📁 File Structure

```
production_team_2025July/
├── README.md                           # This comprehensive guide
├── requirements.txt                    # Python dependencies with versions
├── performance_track.py                # Performance analysis tool
├── production_system/                  # Complete Linux production setup
│   ├── startup_trading.py             # One-command system startup
│   ├── stop_trading.py                # One-command system shutdown
│   ├── telegram_control.py            # Telegram remote control
│   ├── monitor_system.py              # Real-time system monitoring
│   ├── trading_config.py              # Centralized configuration
│   ├── overview_monitor.sh            # Resource overview script
│   ├── .tmux.conf                     # Enhanced tmux configuration
│   ├── linux_guide.md                 # Complete Linux production guide
│   ├── telegram_control_guide.md      # Telegram control documentation
│   └── README.md                      # Production system documentation
├── 0_backtest_dict_get_data_batch_first_run.py  # Data fetching script
├── 0_get_data_batch_first_run_exchange.py       # Exchange data script
│
├── backtest/                          # Backtesting system
│   ├── backtest_main.py               # Main backtesting script
│   ├── backtest_core.py               # Core backtesting logic
│   ├── backtest_data_loader.py        # Data loading utilities
│   ├── backtest_metrics.py            # Performance metrics
│   ├── backtest_walk_forward.py       # Walk-forward analysis
│   ├── backtest_multi_asset_*.py      # Multi-asset optimization system
│   └── ...                           # Additional backtest modules
│
├── strategy/                          # Production trading system
│   ├── strategy_main.py               # Production entry point
│   ├── strategy_engine.py             # Execution engine
│   ├── strategy_core.py               # Core strategy logic
│   ├── strategy_config.py             # Strategy configurations
│   ├── indicator_calculator.py        # Technical indicators
│   ├── data_validator.py              # Data validation
│   └── ...                           # Additional strategy modules
│
├── get_data/                          # Data management
│   ├── get_data_simple.py             # Main data fetcher
│   └── config_glassnode.py            # API configuration
│
├── saved_results/                     # Persistent multi-asset storage
│   └── session_name_timestamp/        # Auto-generated session folders
│
└── multi_asset_heatmaps/              # Generated web galleries
    └── descriptive_name_timestamp/    # Organized heatmap collections
```

## 🚨 Important Notes

### **System Status**
- **✅ Fully operational**: All modes (1-8) working correctly
- **🚀 Mode 6**: Multi-asset optimization with parallel processing, caching, and web galleries (0-49 strategies)
- **🧹 Mode 7**: Cache management for instant re-runs
- **📂 Mode 8**: Load saved multi-asset results with full functionality preservation 
- **📈 Performance tracking**: Enhanced with config weights integration
- **💾 Persistent storage**: All multi-asset runs auto-saved with descriptive names
- **🛡️ Stability prioritized**: Working system maintained over experimental features
- **🌐 Cloud deployment**: Complete AWS Ubuntu setup with professional development environment
- **📱 Production ready**: Telegram control, automated start/stop, real-time monitoring
- **🎯 24/7 operation**: tmux sessions with organized windows and persistent processes

### **Deployment Recommendations**
- **☁️ AWS Ubuntu**: Cost-effective ($25/month vs $75 for Windows)
- **💻 VS Code Remote SSH**: Professional development experience
- **📦 Virtual environments**: Zero performance impact, better isolation
- **🔒 Security**: SSH key authentication, proper file permissions
- **⚡ Performance**: Same speed as local development, cloud scalability

### **API Requirements**
- Requires valid Glassnode API key
- Rate limits apply (check Glassnode documentation)
- Some metrics require premium subscription

### **Data Dependencies**
- Strategies require sufficient historical data
- Minimum 1 year of data recommended
- Some strategies need 10-minute price data for delay simulation

### **Risk Disclaimer**
This system is for educational and research purposes. Cryptocurrency trading involves significant risks. Always test strategies thoroughly before deploying real capital.

## 🛠️ Development

### **Adding New Strategies**
1. Add strategy configuration to `strategy/strategy_config.py`
2. Ensure required data files are available
3. Test with backtesting system
4. Validate in production environment

### **Adding New Assets**
1. Configure asset in `ASSETS` dictionary
2. Add corresponding data fetching rules
3. Update strategy configurations
4. Test backtesting and production systems

## 📚 Documentation

- Each module contains detailed docstrings
- Configuration files have inline comments
- Performance tracking includes detailed logging
- Error messages provide actionable guidance
- Complete AWS deployment guide with troubleshooting

## 🤝 Contributing

When contributing to this project:
1. Maintain the modular architecture
2. Add comprehensive testing for new features
3. Update documentation for any changes
4. Follow the existing code style and patterns
5. Use virtual environments for development
6. Test on both local and cloud environments

## 📞 Support

For questions about:
- **Strategy Configuration**: Check `strategy/strategy_config.py`
- **Data Issues**: Review `get_data/get_data_simple.py`
- **Backtesting**: See `backtest/backtest_main.py`
- **Performance Analysis**: Use `performance_track.py`
- **AWS Deployment**: Follow the comprehensive guide above
- **Virtual Environments**: VS Code handles setup automatically

---

**Built for quantitative cryptocurrency trading with institutional-grade features, cloud deployment capabilities, and professional development tools.** 