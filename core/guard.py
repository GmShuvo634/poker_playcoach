#!/usr/bin/env python3
"""
Poker Guard - Detection system for poker windows
"""

from dataclasses import dataclass
from typing import List
import time
import subprocess
import platform

@dataclass
class GuardStatus:
    enabled: bool
    reason: str

def check_poker_windows() -> GuardStatus:
    """Check if any poker windows are available."""
    try:
        # Mac-compatible window detection using osascript
        if platform.system() == "Darwin":
            result = subprocess.run([
                "osascript", "-e", 
                'tell application "System Events" to get name of every process whose background only is false'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                processes = result.stdout.strip().split(", ")
                poker_processes = [p for p in processes if any(poker in p.lower() for poker in ['poker', 'holdem', 'tournament', 'ggpoker', 'pokerstars'])]
                
                if poker_processes:
                    return GuardStatus(enabled=True, reason=f"Poker detected: {poker_processes[0][:50]}")
                else:
                    return GuardStatus(enabled=False, reason="No poker applications found")
            else:
                return GuardStatus(enabled=False, reason="Could not check running applications")
        else:
            # For non-Mac systems, enable coaching anyway
            return GuardStatus(enabled=True, reason="Manual mode - coaching enabled")
        
    except Exception as e:
        # If window detection fails, enable coaching anyway for manual use
        return GuardStatus(enabled=True, reason=f"Manual mode - {str(e)[:30]}")

class PokerGuard:
    """Central guard system for poker window detection."""
    
    def __init__(self):
        self.last_check = 0
        self.check_interval = 2.0
        self.current_status = GuardStatus(enabled=False, reason="Not checked")
    
    def is_enabled(self) -> GuardStatus:
        """Check if coaching is enabled."""
        now = time.time()
        
        if now - self.last_check < self.check_interval:
            return self.current_status
            
        self.last_check = now
        self.current_status = check_poker_windows()
        return self.current_status
    
    def force_check(self) -> GuardStatus:
        """Force immediate check bypassing rate limit."""
        self.current_status = check_poker_windows()
        self.last_check = time.time()
        return self.current_status
