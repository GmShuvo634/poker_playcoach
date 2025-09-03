#!/usr/bin/env python3
import tkinter as tk
from tkinter import messagebox
import json
from pathlib import Path

def save_manual_calibration():
    """Save a basic calibration for PokerStars."""
    # Standard PokerStars table regions (you can adjust these)
    calibration_data = {
        "table_type": "pokerstars",
        "regions": {
            "hero_cards": [
                (400, 500, 60, 80),    # Left hole card
                (480, 500, 60, 80)     # Right hole card
            ],
            "community_cards": [
                (300, 250, 50, 70),    # Flop 1
                (360, 250, 50, 70),    # Flop 2
                (420, 250, 50, 70),    # Flop 3
                (480, 250, 50, 70),    # Turn
                (540, 250, 50, 70)     # River
            ],
            "pot_area": (400, 200, 120, 40),
            "opponent_positions": {
                "seat_1": (200, 300, 150, 60),
                "seat_2": (600, 300, 150, 60),
                "seat_3": (300, 150, 150, 60),
                "seat_4": (500, 150, 150, 60)
            }
        }
    }
    
    # Create calibration directory
    calibration_dir = Path("calibration")
    calibration_dir.mkdir(exist_ok=True)
    
    # Save calibration
    with open(calibration_dir / "pokerstars_table.json", 'w') as f:
        json.dump(calibration_data, f, indent=2)
    
    print("✅ Basic calibration saved!")
    print("The Poker Coach will now attempt real-time analysis.")

if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()  # Hide main window
    
    result = messagebox.askyesno("Quick Setup", 
        "Use standard PokerStars table layout?\n\n"
        "This will set up basic regions for:\n"
        "• Your hole cards\n"
        "• Community cards\n" 
        "• Pot area\n"
        "• Opponent positions\n\n"
        "Click YES to proceed.")
    
    if result:
        save_manual_calibration()
        messagebox.showinfo("Success", "Calibration complete!\nRestart the Poker Coach to enable real-time analysis.")
    else:
        messagebox.showinfo("Cancelled", "Calibration cancelled.")
    
    root.destroy()
