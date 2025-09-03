#!/usr/bin/env python3
"""
Table Calibration Tool for PokerStars
Maps card locations, pot area, and player positions for real-time analysis
"""

import tkinter as tk
from tkinter import messagebox
import json
import time
from pathlib import Path

try:
    import mss
    import cv2
    import numpy as np
    from PIL import Image, ImageTk
    VISION_AVAILABLE = True
except ImportError:
    mss = None
    cv2 = None
    np = None
    Image = None
    ImageTk = None
    VISION_AVAILABLE = False

class TableCalibrator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PokerStars Table Calibrator")
        self.root.geometry("1200x800")
        
        self.screenshot = None
        self.regions = {
            "hero_cards": [],
            "community_cards": [],
            "pot_area": None,
            "opponent_positions": {},
            "action_buttons": {}
        }
        
        self.current_mode = "hero_cards"
        self.setup_ui()
        
    def setup_ui(self):
        """Setup calibration interface."""
        # Instructions
        instructions = tk.Label(self.root, 
            text="PokerStars Table Calibration - Click regions to map table layout",
            font=("Arial", 14, "bold"))
        instructions.pack(pady=10)
        
        # Control buttons
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)
        
        tk.Button(control_frame, text="📸 Take Screenshot", 
                 command=self.take_screenshot, bg="green", fg="white",
                 font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
        
        tk.Button(control_frame, text="💾 Save Calibration", 
                 command=self.save_calibration, bg="blue", fg="white",
                 font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
        
        # Mode selection
        mode_frame = tk.Frame(self.root)
        mode_frame.pack(pady=10)
        
        tk.Label(mode_frame, text="Calibration Mode:", font=("Arial", 11)).pack(side=tk.LEFT)
        
        modes = [
            ("🃏 Hero Cards", "hero_cards"),
            ("🌟 Community Cards", "community_cards"), 
            ("💰 Pot Area", "pot_area"),
            ("👥 Opponents", "opponents"),
            ("🔘 Action Buttons", "buttons")
        ]
        
        for text, mode in modes:
            tk.Button(mode_frame, text=text, command=lambda m=mode: self.set_mode(m),
                     font=("Arial", 10)).pack(side=tk.LEFT, padx=3)
        
        # Current mode display
        self.mode_label = tk.Label(self.root, text=f"Current: {self.current_mode}", 
                                  font=("Arial", 12, "bold"), fg="red")
        self.mode_label.pack(pady=5)
        
        # Screenshot canvas
        self.canvas = tk.Canvas(self.root, width=1000, height=600, bg="black")
        self.canvas.pack(pady=10)
        self.canvas.bind("<Button-1>", self.on_click)
        
        # Status
        self.status_label = tk.Label(self.root, text="Take a screenshot of your PokerStars table first", 
                                    font=("Arial", 11))
        self.status_label.pack(pady=5)
        
    def set_mode(self, mode):
        """Set calibration mode."""
        self.current_mode = mode
        self.mode_label.config(text=f"Current: {mode}")
        
        instructions = {
            "hero_cards": "Click your 2 hole cards (bottom center)",
            "community_cards": "Click the 5 community card positions",
            "pot_area": "Click the pot amount area",
            "opponents": "Click opponent name/stack areas (up to 8)",
            "buttons": "Click fold/call/raise button areas"
        }
        
        self.status_label.config(text=instructions.get(mode, "Unknown mode"))
    
    def take_screenshot(self):
        """Capture current screen."""
        if not VISION_AVAILABLE or mss is None or Image is None or ImageTk is None:
            messagebox.showerror("Error", "Screen capture not available. Install: pip install mss opencv-python pillow")
            return
            
        try:
            # Hide window temporarily
            self.root.withdraw()
            time.sleep(1)  # Wait for window to hide
            
            with mss.mss() as sct:
                # Capture full screen
                monitor = sct.monitors[1]  # Primary monitor
                screenshot = sct.grab(monitor)
                
                # Convert to PIL Image
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                
                # Resize for display (maintain aspect ratio)
                display_width = 1000
                aspect_ratio = img.height / img.width
                display_height = int(display_width * aspect_ratio)
                
                if display_height > 600:
                    display_height = 600
                    display_width = int(600 / aspect_ratio)
                
                self.display_img = img.resize((display_width, display_height), Image.Resampling.LANCZOS)
                self.scale_x = img.width / display_width
                self.scale_y = img.height / display_height
                
                # Display on canvas
                self.photo = ImageTk.PhotoImage(self.display_img)
                self.canvas.delete("all")
                self.canvas.create_image(500, 300, image=self.photo)
                
                # Store original for saving
                self.screenshot = img
                
                self.status_label.config(text="Screenshot captured! Now click regions to calibrate.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Screenshot failed: {e}")
        finally:
            # Show window again
            self.root.deiconify()
    
    def on_click(self, event):
        """Handle canvas clicks for region selection."""
        if self.screenshot is None:
            messagebox.showwarning("Warning", "Take a screenshot first!")
            return
        
        # Convert canvas coordinates to image coordinates
        x = int((event.x - (1000 - self.display_img.width) // 2) * self.scale_x)
        y = int((event.y - (600 - self.display_img.height) // 2) * self.scale_y)
        
        # Define region size based on mode
        region_sizes = {
            "hero_cards": (60, 80),      # Card size
            "community_cards": (50, 70),  # Community card size
            "pot_area": (120, 40),        # Pot text area
            "opponents": (150, 60),       # Name + stack area
            "buttons": (100, 35)          # Button area
        }
        
        w, h = region_sizes.get(self.current_mode, (100, 50))
        region = (x - w//2, y - h//2, w, h)
        
        # Store region based on mode
        if self.current_mode == "hero_cards":
            if len(self.regions["hero_cards"]) < 2:
                self.regions["hero_cards"].append(region)
                self.status_label.config(text=f"Hero card {len(self.regions['hero_cards'])}/2 marked")
            else:
                messagebox.showinfo("Info", "Both hero cards already marked!")
                
        elif self.current_mode == "community_cards":
            if len(self.regions["community_cards"]) < 5:
                self.regions["community_cards"].append(region)
                self.status_label.config(text=f"Community card {len(self.regions['community_cards'])}/5 marked")
            else:
                messagebox.showinfo("Info", "All 5 community cards already marked!")
                
        elif self.current_mode == "pot_area":
            self.regions["pot_area"] = region
            self.status_label.config(text="Pot area marked")
            
        elif self.current_mode == "opponents":
            seat = len(self.regions["opponent_positions"]) + 1
            self.regions["opponent_positions"][f"seat_{seat}"] = region
            self.status_label.config(text=f"Opponent seat {seat} marked")
            
        elif self.current_mode == "buttons":
            button_name = f"button_{len(self.regions['action_buttons']) + 1}"
            self.regions["action_buttons"][button_name] = region
            self.status_label.config(text=f"Action button marked")
        
        # Draw region on canvas
        canvas_x = int(x / self.scale_x - (1000 - self.display_img.width) // 2)
        canvas_y = int(y / self.scale_y - (600 - self.display_img.height) // 2)
        canvas_w = int(w / self.scale_x)
        canvas_h = int(h / self.scale_y)
        
        color = {"hero_cards": "red", "community_cards": "blue", "pot_area": "green", 
                "opponents": "yellow", "buttons": "orange"}.get(self.current_mode, "white")
                
        self.canvas.create_rectangle(canvas_x - canvas_w//2, canvas_y - canvas_h//2,
                                   canvas_x + canvas_w//2, canvas_y + canvas_h//2,
                                   outline=color, width=3)
    
    def save_calibration(self):
        """Save calibration data."""
        if not self.regions["hero_cards"] or not self.regions["pot_area"]:
            messagebox.showerror("Error", "Must calibrate at least hero cards and pot area!")
            return
        
        calibration_data = {
            "table_type": "pokerstars",
            "timestamp": time.time(),
            "regions": self.regions,
            "instructions": {
                "hero_cards": "Your 2 hole cards",
                "community_cards": "Flop, turn, river positions", 
                "pot_area": "Main pot amount",
                "opponent_positions": "Opponent name and stack areas",
                "action_buttons": "Fold, call, raise button locations"
            }
        }
        
        # Create calibration directory
        calibration_dir = Path("calibration")
        calibration_dir.mkdir(parents=True, exist_ok=True)
        
        # Save calibration file
        calibration_file = calibration_dir / "pokerstars_table.json"
        with open(calibration_file, 'w') as f:
            json.dump(calibration_data, f, indent=2)
        
        # Save reference screenshot
        if self.screenshot:
            screenshot_file = calibration_dir / "reference_table.png"
            self.screenshot.save(screenshot_file)
        
        messagebox.showinfo("Success", f"Calibration saved!\nFile: {calibration_file}\nScreenshot: {calibration_dir / 'reference_table.png'}")
        
        self.status_label.config(text="✅ Calibration complete! Close this window and restart Poker Coach.")
    
    def run(self):
        """Start calibration tool."""
        if not VISION_AVAILABLE or mss is None or Image is None or ImageTk is None:
            messagebox.showerror("Error", "Vision libraries not available.\nInstall with: pip install mss opencv-python pillow")
            return
            
        messagebox.showinfo("PokerStars Calibration", 
                           "1. Open PokerStars and sit at a table\n2. Take a screenshot\n3. Click on different regions to map the table\n4. Save calibration when done")
        
        self.root.mainloop()

if __name__ == "__main__":
    calibrator = TableCalibrator()
    calibrator.run()
