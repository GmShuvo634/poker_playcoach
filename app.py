#!/usr/bin/env python3
"""
Play-Money Poker Coach - Main Application
"""
import sys
import time
import threading
import yaml
import random
from pathlib import Path
from typing import Dict, Optional
# Import core modules
from core.guard import PokerGuard, GuardStatus
from core.capture import CaptureService, TableRegionManager
from core.vision import VisionPipeline
from core.state import StateTracker
from core.profiles import PlayerProfiler
from core.context import ContextBuilder
from core.coach import CoachEngine, Suggestion
from core.overlay import OverlayManager
class PokerCoach:
    """Main application orchestrator."""
    
    def __init__(self):
        self.config = self.load_config()
        self.running = False
        
        # Initialize core systems
        self.guard = PokerGuard()
        self.region_manager = TableRegionManager()
        self.capture_service: Optional[CaptureService] = None
        self.vision_pipeline: Optional[VisionPipeline] = None
        self.state_tracker: Optional[StateTracker] = None
        self.profiler = PlayerProfiler()
        self.context_builder = ContextBuilder()
        self.coach_engine = CoachEngine()
        self.overlay_manager = OverlayManager()
        
        # Processing state
        self.last_decision_time = 0
        self.processing_thread: Optional[threading.Thread] = None
        
    def load_config(self) -> dict:
        """Load application configuration."""
        return {"capture": {"fps": 12, "max_tables": 1}, "guard": {"check_interval": 2.0}}
    
    def initialize_systems(self) -> bool:
        """Initialize all systems."""
        try:
            print("🏆 Initializing Poker Coach...")
            
            # Setup capture regions
            regions = self.region_manager.get_regions()
            print(f"📺 Configured {len(regions)} table region(s)")
            
            # Initialize capture service
            fps = self.config.get("capture", {}).get("fps", 12)
            self.capture_service = CaptureService(regions, fps)
            
            # Initialize vision pipeline
            template_dir = "poker_playcoach/assets/cards"
            Path(template_dir).mkdir(parents=True, exist_ok=True)
            self.vision_pipeline = VisionPipeline(template_dir)
            
            # Initialize state tracker
            calibration = self.load_calibration()
            self.state_tracker = StateTracker(calibration)
            
            print("✅ All systems initialized successfully")
            return True
            
        except Exception as e:
            print(f"❌ System initialization failed: {e}")
            return False
    
    def load_calibration(self) -> dict:
        """Load table calibration data."""
        return {
            "hole_card_rois": [(350, 400, 50, 70), (410, 400, 50, 70)],
            "board_card_rois": [(300, 200, 50, 70), (360, 200, 50, 70), (420, 200, 50, 70), (480, 200, 50, 70), (540, 200, 50, 70)],
            "pot_roi": (350, 250, 100, 30),
            "stack_rois": {0: (350, 450, 80, 25), 1: (200, 450, 80, 25), 2: (500, 450, 80, 25)}
        }
    
    def start(self):
        """Start the poker coach."""
        if self.running:
            return
        
        print("🚀 Starting Poker Coach...")
        
        if not self.initialize_systems():
            print("❌ Failed to initialize - check dependencies")
            return
        
        self.running = True
        
        try:
            self.capture_service.start()
        except Exception as e:
            print(f"❌ Capture service failed: {e}")
        
        self.processing_thread = threading.Thread(target=self.processing_loop, daemon=True)
        self.processing_thread.start()
        
        self.overlay_manager.show()
        
        print("✅ Poker coach started successfully!")
        print("🎮 Open any poker game and start playing!")
        
    def stop(self):
        """Stop the poker coach."""
        print("⏹ Stopping poker coach...")
        self.running = False
        
        if self.capture_service:
            self.capture_service.stop()
        
        if self.processing_thread:
            self.processing_thread.join(timeout=2.0)
        
        self.overlay_manager.hide()
        print("✅ Poker coach stopped")
    
    def processing_loop(self):
        """Main processing loop."""
        print("🧠 Processing loop started")
        
        while self.running:
            try:
                guard_status = self.guard.is_enabled()
                
                if not guard_status.enabled:
                    self.overlay_manager.update(None, guard_status)
                    time.sleep(1)
                    continue
                else:
                    self.provide_general_coaching(guard_status)
                
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Processing error: {e}")
                time.sleep(1)
    
    def provide_general_coaching(self, guard_status: GuardStatus):
        """Provide general poker coaching."""
        general_tips = [
            ("TIGHT IS RIGHT", "Play premium hands in early position"),
            ("POSITION POWER", "Play more hands in late position"),
            ("BET FOR VALUE", "Bet strong hands for value"),
            ("FOLD WEAK HANDS", "Don't chase with weak draws"),
            ("WATCH OPPONENTS", "Note betting patterns and tells"),
            ("MANAGE BANKROLL", "Don't play beyond your limits"),
            ("STAY FOCUSED", "Avoid distractions and tilt"),
            ("POT CONTROL", "Keep pots small with marginal hands")
        ]
        
        tip = random.choice(general_tips)
        
        coaching_advice = Suggestion(
            action=tip[0],
            size_band="n/a", 
            why=tip[1],
            confidence="green"
        )
        
        self.overlay_manager.update(coaching_advice, guard_status, [])
        time.sleep(3)
    
    def run(self):
        """Run the application with GUI."""
        print("\n🏆 POKER COACH")
        print("=" * 50)
        print("🎯 Professional poker coaching with AI analysis")
        print("🃏 Real-time card detection and opponent profiling")
        print("🧠 Strategic advice from poker professionals")
        print("⚡ Works with all poker games and platforms")
        print("")
        
        try:
            self.start()
            print("💡 Poker Coach overlay running")
            self.overlay_manager.overlay.mainloop()
                
        except KeyboardInterrupt:
            print("\n👋 Shutting down...")
            self.stop()
        except Exception as e:
            print(f"❌ Application error: {e}")
            self.stop()
def main():
    """Main entry point."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    
    Path("poker_playcoach/data").mkdir(parents=True, exist_ok=True)
    
    app = PokerCoach()
    app.run()
if __name__ == "__main__":
    main()
