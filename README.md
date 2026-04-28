# ♟ Chess Multi-Platform Scraper

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![ttkbootstrap](https://img.shields.io/badge/GUI-ttkbootstrap-green.svg)](https://github.com/israel-dryer/ttkbootstrap)

A professional, modern GUI application for scraping chess games from **Chess.com** and **Lichess.org**. Features advanced filtering, dataset balancing, real-time statistics, and a beautiful dark/light mode interface.

![Application Screenshot](assets/screenshot.png)

## ✨ Features

### Multi-Platform Support
- 🌐 **Chess.com** - Full API integration with monthly archives
- 🌐 **Lichess.org** - Direct game fetching with rate limiting
- 🔀 **Seamless switching** between platforms

### Advanced Filtering
- 📊 **ELO Range** - Filter games by player ratings
- ⏱️ **Time Controls** - Select Rapid, Blitz, or Bullet
- 📅 **Date Range** - Filter by month/year
- 🎯 **Game Results** - Win, loss, draw filtering
- 📏 **Move Count** - Minimum moves threshold

### Dataset Balancing
- ⚖️ **Smart balancing** by (Platform × Time × Style × Rating)
- 📈 **Category tracking** with real-time statistics
- 🎨 **Game style analysis** - Aggressive, Positional, Neutral
- 🔢 **Configurable limits** per category

### Modern GUI
- 🎨 **Beautiful themes** via ttkbootstrap (Cosmo, Darkly, etc.)
- 📊 **Live dashboard** with statistics
- 📋 **Category treeview** showing distribution
- 📝 **Real-time logging** with timestamps
- ⏯️ **Start/Stop controls** with graceful interruption

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/chess-scraper.git
cd chess-scraper

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Application

```bash
# Run as a module
python -m chess_scraper

# Or run directly
python src/chess_scraper/gui/app.py
```

## 📁 Project Structure

```
chess-scraper/
├── src/
│   └── chess_scraper/
│       ├── __init__.py
│       ├── __main__.py           # Entry point
│       ├── models.py             # Data classes
│       ├── config.py             # Configuration
│       ├── engine.py             # Core scraping engine
│       ├── platforms/
│       │   ├── __init__.py
│       │   ├── base.py           # Abstract base class
│       │   ├── chesscom.py       # Chess.com implementation
│       │   └── lichess.py        # Lichess implementation
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── pgn_parser.py     # PGN analysis
│       │   └── helpers.py          # File operations
│       └── gui/
│           ├── __init__.py
│           ├── app.py            # Main GUI
│           └── styles.py         # UI themes
├── data/
│   ├── usernames.txt             # Input file
│   └── outputs/                  # Generated files
├── tests/                        # Unit tests
├── requirements.txt
├── LICENSE
└── README.md
```

## ⚙️ Configuration

### Username File

Create a `data/usernames.txt` file with one username per line:

```
MagnusCarlsen
Hikaru
GothamChess
EricRosen
```

### Output Files

The scraper generates:
- `chess_dataset.pgn` - Games in PGN format
- `chess_dataset.jsonl` - Metadata in JSON Lines format
- `progress.json` - Resume state (optional)

### Filter Settings

| Setting | Default | Description |
|---------|---------|-------------|
| ELO Min | 2200 | Minimum player rating |
| ELO Max | 2600 | Maximum player rating |
| Time Classes | Rapid, Blitz | Game speed categories |
| Min Moves | 10 | Minimum game length |
| Workers | 4 | Concurrent threads |
| Max/Category | 500 | Balance limit per category |

## 🎮 Usage

1. **Prepare Usernames**: Add target usernames to `data/usernames.txt`

2. **Configure Filters**:
   - Set ELO range (e.g., 2200-2600 for strong players)
   - Select time classes (Rapid, Blitz, Bullet)
   - Choose platforms (Chess.com, Lichess)

3. **Start Scraping**: Click ▶ Start Scraping

4. **Monitor Progress**:
   - Watch live statistics
   - View category distribution
   - Check log for details

5. **Stop Anytime**: Click ⏹ Stop for graceful interruption

6. **Resume Later**: Enable "Resume from Progress" to continue

## 🧠 Game Style Analysis

The scraper classifies games into three styles:

| Style | Indicators | Description |
|-------|------------|-------------|
| **Aggressive** | High checks, captures, promotions | Tactical, attacking play |
| **Positional** | Castling, fewer exchanges | Strategic, maneuvering play |
| **Neutral** | Balanced metrics | Standard competitive play |

## 📊 Dataset Balancing

Categories are tracked as:
```
{platform}_{time_class}_{style}_{rating_bracket}

Example:
chess.com_rapid_aggressive_2200-2300
lichess_blitz_positional_2400-2500
```

## 🔧 Advanced Usage

### Custom Configuration

Edit `src/chess_scraper/config.py`:

```python
# Rate limiting
RATE_LIMIT = {
    "chess.com": 0.2,  # seconds between requests
    "lichess": 0.1,
}

# Rating brackets
DEFAULT_RATING_BRACKETS = [
    (2200, 2300),
    (2300, 2400),
    (2400, 2500),
    (2500, 3000),
]
```

### CLI Usage (Future)

```bash
# Planned for v2.1
python -m chess_scraper.cli \
    --platform chess.com \
    --usernames data/users.txt \
    --elo-min 2200 \
    --elo-max 2600 \
    --output games.pgn
```

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📜 License

MIT License - see [LICENSE](LICENSE) file

## 🙏 Acknowledgments

- [Chess.com API](https://www.chess.com/news/view/published-data-api) for game data
- [Lichess API](https://lichess.org/api) for open game database
- [ttkbootstrap](https://github.com/israel-dryer/ttkbootstrap) for beautiful UI themes

## 📧 Contact

For issues or questions, please open a GitHub issue.

---

**Disclaimer**: This tool is for educational purposes. Please respect the terms of service of Chess.com and Lichess.org. Use responsibly and don't overload servers with excessive requests.
