#!/usr/bin/env python3
"""
Overlay UI - Always-on-top coaching display
"""

import tkinter as tk
from tkinter import ttk
import time
from typing import Optional
from .coach import Suggestion
from .guard import GuardStatus

class Overlay(tk.Tk):
    """Always-on-top overlay window."""
    
    def __init__(self):
        super().__init__()
        self.setup_window()
        self.create_widgets()
        self.current_suggestion: Optional[Suggestion] = None
        self.guard_status: Optional[GuardStatus] = None
        
    def setup_window(self):
        """Configure overlay window."""
        self.title("Poker Coach")
        self.configure(bg="#111111")
        self.attributes("-topmost", True)
        self.geometry("280x180+50+50")
        self.resizable(False, False)
        
        # Remove window decorations for cleaner look
        self.overrideredirect(False)  # Keep titlebar for now
        
    def create_widgets(self):
        """Create overlay widgets."""
        # Header with guard status
        self.header_frame = tk.Frame(self, bg="#111111")
        self.header_frame.pack(fill="x")
        
        self.guard_banner = tk.Label(
            self.header_frame,
            text="POKER COACH",
            font=("Segoe UI", 8, "bold"),
            fg="#00ff00",
            bg="#111111"
        )
        self.guard_banner.pack(pady=2)
        
        # Main action display
        self.action_frame = tk.Frame(self, bg="#111111")
        self.action_frame.pack(fill="x", pady=5)
        
        self.lbl_action = tk.Label(
            self.action_frame,
            text="—",
            font=("Segoe UI", 16, "bold"),
            fg="#eeeeee",
            bg="#111111"
        )
        self.lbl_action.pack()
        
        # Reasoning
        self.lbl_why = tk.Label(
            self,
            text="",
            font=("Segoe UI", 9),
            fg="#bbbbbb",
            bg="#111111",
            wraplength=260,
            justify="center"
        )
        self.lbl_why.pack(pady=(0, 5))
        
        # Villains section
        self.villains_frame = tk.Frame(self, bg="#111111")
        self.villains_frame.pack(fill="x")
        
        self.lbl_villains = tk.Label(
            self.villains_frame,
            text="",
            font=("Segoe UI", 8),
            fg="#888888",
            bg="#111111",
            justify="left"
        )
        self.lbl_villains.pack()
        
        # Footer with latency and confidence
        self.footer_frame = tk.Frame(self, bg="#111111")
        self.footer_frame.pack(fill="x", side="bottom")
        
        self.lbl_latency = tk.Label(
            self.footer_frame,
            text="~0ms",
            font=("Segoe UI", 7),
            fg="#666666",
            bg="#111111"
        )
        self.lbl_latency.pack(side="left")
        
        self.lbl_confidence = tk.Label(
            self.footer_frame,
            text="●",
            font=("Segoe UI", 12),
            fg="#666666",
            bg="#111111"
        )
        self.lbl_confidence.pack(side="right")
        
        # Footer banner
        self.footer_banner = tk.Label(
            self,
            text="PROFESSIONAL POKER COACH",
            font=("Segoe UI", 7),
            fg="#444444",
            bg="#111111"
        )
        self.footer_banner.pack(side="bottom")
    
    def update_guard_status(self, status: GuardStatus):
        """Update guard status display."""
        self.guard_status = status
        
        if status.enabled:
            self.guard_banner.config(
                text="✅ POKER COACH ACTIVE",
                fg="#00ff00",
                bg="#111111"
            )
            self.configure(bg="#111111")
        else:
            self.guard_banner.config(
                text="❌ NO POKER DETECTED",
                fg="#ffffff",
                bg="#cc0000"
            )
            self.configure(bg="#cc0000")
            
            # Clear suggestion when disabled
            self.lbl_action.config(text="SEARCHING", fg="#ffffff")
            self.lbl_why.config(text=status.reason)
    
    def update_suggestion(self, suggestion: Suggestion, latency_ms: float = 0):
        """Update coaching suggestion."""
        if not self.guard_status or not self.guard_status.enabled:
            return
            
        self.current_suggestion = suggestion
        
        # Update action with color coding
        action_colors = {
            "fold": "#ff6666",
            "call": "#ffff66", 
            "raise_small": "#66ff66",
            "raise_med": "#66ff66",
            "raise_big": "#66ff66",
            "overbet": "#ff9966",
            "shove_short": "#ff9966"
        }
        
        action_text = suggestion.action.replace("_", " ").upper()
        color = action_colors.get(suggestion.action, "#eeeeee")
        
        self.lbl_action.config(text=action_text, fg=color)
        
        # Update reasoning
        self.lbl_why.config(text=suggestion.why)
        
        # Update confidence indicator
        confidence_colors = {
            "green": "#00ff00",
            "yellow": "#ffff00", 
            "red": "#ff0000"
        }
        
        conf_color = confidence_colors.get(suggestion.confidence, "#666666")
        self.lbl_confidence.config(fg=conf_color)
        
        # Update latency
        self.lbl_latency.config(text=f"~{latency_ms:.0f}ms")
    
    def update_villains(self, villains: list):
        """Update villain information."""
        if not villains:
            self.lbl_villains.config(text="")
            return
        
        villain_text = ""
        for seat, vtype, conf in villains[:3]:  # Show max 3 villains
            conf_symbol = {"low": "?", "med": "•", "high": "●"}.get(conf, "?")
            villain_text += f"S{seat}: {vtype} {conf_symbol}\n"
        
        self.lbl_villains.config(text=villain_text.strip())
    
    def clear_display(self):
        """Clear overlay display."""
        self.lbl_action.config(text="—", fg="#eeeeee")
        self.lbl_why.config(text="")
        self.lbl_villains.config(text="")
        self.lbl_latency.config(text="~0ms")
        self.lbl_confidence.config(fg="#666666")

class EnhancedOverlay(Overlay):
    """Enhanced overlay with additional features."""
    
    def __init__(self):
        super().__init__()
        self.add_advanced_features()
        
    def add_advanced_features(self):
        """Add advanced overlay features."""
        # Make window draggable
        self.bind("<Button-1>", self.start_move)
        self.bind("<B1-Motion>", self.do_move)
        
        # Add opacity control
        self.attributes("-alpha", 0.95)
        
        # Add context menu
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Reset Position", command=self.reset_position)
        self.context_menu.add_command(label="Toggle Opacity", command=self.toggle_opacity)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Close", command=self.quit)
        
        self.bind("<Button-3>", self.show_context_menu)
    
    def start_move(self, event):
        """Start window dragging."""
        self.x = event.x
        self.y = event.y
    
    def do_move(self, event):
        """Handle window dragging."""
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.winfo_x() + deltax
        y = self.winfo_y() + deltay
        self.geometry(f"+{x}+{y}")
    
    def show_context_menu(self, event):
        """Show context menu."""
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
    
    def reset_position(self):
        """Reset overlay to default position."""
        self.geometry("280x180+50+50")
    
    def toggle_opacity(self):
        """Toggle between full and semi-transparent."""
        current_alpha = self.attributes("-alpha")
        new_alpha = 0.95 if current_alpha < 0.9 else 0.7
        self.attributes("-alpha", new_alpha)

class OverlayManager:
    """Manages overlay display and updates."""
    
    def __init__(self, use_enhanced: bool = True):
        self.overlay = EnhancedOverlay() if use_enhanced else Overlay()
        self.last_update = 0
        self.update_interval = 0.1  # 100ms update rate
        
    def update(self, suggestion: Optional[Suggestion], guard_status: GuardStatus, 
               villains: list = None, latency_ms: float = 0):
        """Update overlay with new information."""
        current_time = time.time()
        
        # Rate limit updates
        if current_time - self.last_update < self.update_interval:
            return
        
        self.last_update = current_time
        
        # Update guard status first
        self.overlay.update_guard_status(guard_status)
        
        # Update suggestion if enabled
        if guard_status.enabled and suggestion:
            self.overlay.update_suggestion(suggestion, latency_ms)
            if villains:
                self.overlay.update_villains(villains)
        else:
            self.overlay.clear_display()
    
    def show(self):
        """Show overlay."""
        self.overlay.deiconify()
        self.overlay.lift()
    
    def hide(self):
        """Hide overlay."""
        self.overlay.withdraw()
    
    def destroy(self):
        """Destroy overlay."""
        self.overlay.destroy()