# Play-Money Poker Coach

**PLAY MONEY ONLY** - Professional poker training tool with hard safety guard.

## ⚠️ IMPORTANT: PLAY MONEY ONLY

This application **ONLY works with play money poker games**. It includes a hard kill-switch that disables all coaching if real money games are detected.

**Supported platforms:**
- PokerStars Play Money
- 888poker Play Money  
- Any poker software with "Play Money" in the window title

**Safety features:**
- Automatic detection of real money games
- Complete coaching disable when real money detected
- Red warning banner: "PLAY MONEY ONLY — DISABLED"

## Features

🃏 **Real-time Card Detection**
- Detects hole cards and community cards
- OCR for pot sizes and stack amounts
- Dealer button position tracking

👤 **Player Profiling** 
- Tracks VPIP, PFR, 3-bet statistics
- Classifies players: TAG, LAG, Nit, Calling Station, Maniac
- Persistent database stores opponent data

🧠 **Professional Coaching**
- Rule-based strategic advice
- Position-aware recommendations
- Opponent-specific adjustments
- SPR (Stack-to-Pot Ratio) considerations

📊 **Always-on-top Overlay**
- Action recommendations (fold/call/raise)
- One-line strategic reasoning
- Opponent classifications
- Confidence indicators

## Environment
- Python 3.9+
```bash
python -m venv poker_env

## Activate the environment ubuntu/macOS
source poker_env/bin/activate

## on Windows
poker_env\Scripts\Activate.ps1

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Grant screen recording permission (macOS)
# System Preferences → Privacy & Security → Screen Recording
# Add Terminal or your Python environment

# Run the coach
python app.py
```

## Quick Start

1. **Install dependencies** from requirements.txt
2. **Grant screen recording permission** on your system
3. **Open PokerStars Play Money** (or other play money game)
4. **Run the coach:** `python app.py`
5. **Always-on-top overlay appears** with coaching advice

## Configuration

### Table Calibration

First-time setup requires calibrating card positions:

```python
# Edit poker_playcoach/app.py and adjust calibration coordinates
"hole_card_rois": [(350, 400, 50, 70), (410, 400, 50, 70)]  # Your hole cards
"board_card_rois": [(300, 200, 50, 70), ...]                # Community cards  
"pot_roi": (350, 250, 100, 30)                             # Pot amount
```

### Strategy Rules

Customize coaching rules in `config/rules.yaml`:

```yaml
preflop:
  premium_hands: ["AA", "KK", "QQ", "AKs", "AKo"]
  
opponent_adjustments:
  Nit:
    bluff_factor: 1.8    # Bluff more against tight players
    value_factor: 0.7    # Smaller value bets
```

## Architecture

**Core Services:**
- `guard.py` - Play money enforcement
- `capture.py` - Screen capture at 10-15 FPS
- `vision.py` - Card detection and OCR
- `state.py` - Hand state machine
- `profiles.py` - Player classification
- `context.py` - Decision context building
- `coach.py` - Strategic advice engine
- `overlay.py` - Always-on-top UI

**Data Flow:**
Screen Capture → Vision Processing → State Tracking → Player Profiling → Context Building → Strategic Coaching → Overlay Display

## Performance

**Targets:**
- 10-15 FPS capture per table
- <300ms decision latency
- Support up to 4 tables simultaneously

**Optimizations:**
- Ring buffer for latest frames only
- Threaded processing pipeline
- Confidence gating for stable reads

## Player Classification

**Tight-Aggressive (TAG):** VPIP 18-25%, PFR 14-20%
**Loose-Aggressive (LAG):** VPIP 28%+, PFR 22%+  
**Tight-Passive (Nit):** VPIP <18%, PFR <8%
**Loose-Passive (LAP):** VPIP 35%+, PFR <10%
**Maniac:** VPIP 40%+, 3-bet 10%+

## Strategic Advice Examples

**Against Nits:** "BLUFF - Nit folds to pressure on dry boards"
**Against Calling Stations:** "BET BIG - Value bet vs calling station"  
**Against Maniacs:** "CHECK-CALL - Let maniac bet into you"
**Low SPR:** "SHOVE - Top pair at low SPR"

## Troubleshooting

**"No poker windows found"**
- Open PokerStars Play Money
- Ensure window title contains "Play Money"

**"Cards not detected"**
- Calibrate card position ROIs
- Check screen recording permission
- Verify poker table is visible

**"Real money detected - coach disabled"**
- This is working correctly! 
- Switch to play money games only

## Legal Notice

This software is designed exclusively for poker training and education using play money games. It includes mandatory safety features to prevent use with real money poker.

**No automation:** Screen reading and overlay display only
**No real money:** Hard-coded safety guard prevents real money use
**Educational only:** For learning poker strategy and opponent analysis