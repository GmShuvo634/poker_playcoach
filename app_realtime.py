#!/usr/bin/env python3
import sys
import time
import threading
import json
import random
from pathlib import Path
from typing import Dict, Optional

from core.guard import PokerGuard, GuardStatus
from core.capture import CaptureService, TableRegionManager
from core.vision import VisionPipeline, CardDetector, TextOCR
from core.state import StateTracker
from core.profiles import PlayerProfiler
from core.context import ContextBuilder
from core.coach import CoachEngine, Suggestion
from core.overlay import OverlayManager

# Try to import computer vision libraries
try:
    import cv2
    import numpy as np
    VISION_AVAILABLE = True
except ImportError:
    cv2 = None
    np = None
    VISION_AVAILABLE = False

class RealTimePokerCoach:
    def __init__(self):
        self.running = False
        self.guard = PokerGuard()
        self.region_manager = TableRegionManager()
        self.capture_service = None
        self.overlay_manager = OverlayManager()
        self.calibration = self.load_calibration()
        
        # Initialize vision components
        template_dir = "assets/cards"
        Path(template_dir).mkdir(parents=True, exist_ok=True)
        self.card_detector = CardDetector(template_dir)
        self.text_ocr = TextOCR()
        
        self.opponent_stats = {}
        self.hand_count = 0
        self.last_cards = None
        self.processing_thread = None
        
    def load_calibration(self):
        calibration_file = Path("calibration/pokerstars_table.json")
        if calibration_file.exists():
            with open(calibration_file, 'r') as f:
                return json.load(f)
        return None
    
    def evaluate_hand_strength(self, cards):
        """Evaluate hand strength based on detected cards."""
        if not cards or len(cards) < 2:
            return "none"
        
        try:
            card1, card2 = cards[0], cards[1]
            rank1, suit1 = card1[0], card1[1] if len(card1) > 1 else ""
            rank2, suit2 = card2[0], card2[1] if len(card2) > 1 else ""
            
            rank_values = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, 
                          '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
            
            val1 = rank_values.get(rank1, 0)
            val2 = rank_values.get(rank2, 0)
            
            if val1 < val2:
                val1, val2 = val2, val1
                rank1, rank2 = rank2, rank1
                suit1, suit2 = suit2, suit1
            
            is_pair = (val1 == val2)
            is_suited = (suit1 == suit2)
            gap = val1 - val2
            
            # Premium hands (top 5%)
            if is_pair and val1 >= 11:  # JJ+
                return "premium"
            if (val1, val2) == (14, 13):  # AK
                return "premium"
            
            # Strong hands (top 15%)
            if is_pair and val1 >= 9:  # 99, TT
                return "strong"
            if val1 == 14 and val2 >= 12:  # AQ
                return "strong"
            if val1 == 14 and val2 >= 11 and is_suited:  # AJs
                return "strong"
            if (val1, val2) == (13, 12):  # KQ
                return "strong"
            
            # Medium hands (playable in position)
            if is_pair and val1 >= 7:  # 77, 88
                return "medium"
            if val1 == 14 and val2 >= 10:  # AT, AJ
                return "medium"
            if val1 >= 13 and val2 >= 11:  # KJ, QJ
                return "medium"
            if is_suited and gap <= 3 and val1 >= 10:  # Suited connectors/gaps
                return "medium"
            if gap <= 1 and val1 >= 10:  # Connected cards T9+
                return "medium"
            
            return "weak"
            
        except Exception as e:
            print(f"Hand evaluation error: {e}")
            return "unknown"
    
    def initialize_systems(self):
        try:
            print("🏆 Initializing Real-Time Poker Coach...")
            if not self.calibration:
                print("❌ No calibration found! Run simple_calibrate.py first")
                return False
            regions = [(0, 0, 1920, 1080)]
            self.capture_service = CaptureService(regions, fps=5)
            print("✅ Real-time analysis system initialized")
            return True
        except Exception as e:
            print(f"❌ System initialization failed: {e}")
            return False
    
    def start(self):
        if self.running:
            return
        print("🚀 Starting Real-Time Poker Coach...")
        if not self.initialize_systems():
            print("❌ Failed to initialize")
            return
        self.running = True
        try:
            if self.capture_service:
                self.capture_service.start()
            else:
                print("❌ Capture service not initialized")
                return
        except Exception as e:
            print(f"❌ Capture service failed: {e}")
        self.processing_thread = threading.Thread(target=self.processing_loop, daemon=True)
        self.processing_thread.start()
        self.overlay_manager.show()
        print("✅ Real-time poker coach started!")
        print("🎮 Analyzing your PokerStars table...")
        
    def stop(self):
        print("⏹ Stopping poker coach...")
        self.running = False
        if self.capture_service:
            self.capture_service.stop()
        if self.processing_thread:
            self.processing_thread.join(timeout=2.0)
        self.overlay_manager.hide()
        print("✅ Poker coach stopped")
    
    def processing_loop(self):
        print("🧠 Real-time analysis started")
        while self.running:
            try:
                guard_status = self.guard.is_enabled()
                if not guard_status.enabled:
                    self.show_waiting_status(guard_status)
                    time.sleep(1)
                    continue
                advice = self.analyze_table_realtime()
                if advice:
                    self.overlay_manager.update(advice, guard_status, [])
                    print(f"🎯 ADVICE: {advice.action} - {advice.why}")
                else:
                    self.show_analysis_status(guard_status)
                time.sleep(2)
            except Exception as e:
                print(f"❌ Processing error: {e}")
                time.sleep(1)
    
    def analyze_table_realtime(self):
        if not self.capture_service or not self.calibration:
            return None
        frames = self.capture_service.get_all_latest_frames()
        if not frames or frames[0] is None:
            return None
        frame = frames[0]
        img = frame.img
        cards_detected = self.detect_hero_cards(img)
        pot_info = self.detect_pot_size(img) 
        opponents = self.detect_opponents(img)
        action_required = self.detect_action_pending(img)
        if cards_detected and action_required:
            return self.generate_situational_advice(cards_detected, pot_info, opponents)
        elif cards_detected:
            return self.generate_hand_analysis(cards_detected, pot_info)
        else:
            return self.generate_waiting_advice()
    
    def detect_hero_cards(self, img):
        """Detect actual hero cards using template matching."""
        if not VISION_AVAILABLE:
            return {"has_cards": True, "cards": [], "strength": "unknown"}
        
        # Check if calibration exists before accessing
        if not self.calibration or "regions" not in self.calibration:
            print("❌ No calibration data available for card detection")
            return {"has_cards": False, "cards": [], "strength": "unknown"}
        
        try:
            hero_regions = self.calibration["regions"]["hero_cards"]
            detected_cards = []
            
            for i, region in enumerate(hero_regions):
                x, y, w, h = region
                if x + w < img.shape[1] and y + h < img.shape[0]:
                    card_area = img[y:y+h, x:x+w]
                    card_read = self.card_detector.read_card(card_area)
                    
                    if card_read.value and card_read.conf > 0.6:
                        detected_cards.append(card_read.value)
                        print(f"🃏 Detected card {i+1}: {card_read.value} (conf: {card_read.conf:.2f})")
                    else:
                        print(f"🔍 No card detected in position {i+1} (conf: {card_read.conf:.2f})")
            
            has_cards = len(detected_cards) > 0
            strength = self.evaluate_hand_strength(detected_cards) if detected_cards else "none"
            
            if detected_cards != self.last_cards:
                self.last_cards = detected_cards
                if detected_cards:
                    print(f"🎯 NEW HAND: {' '.join(detected_cards)} (Strength: {strength})")
            
            return {
                "has_cards": has_cards, 
                "cards": detected_cards, 
                "strength": strength,
                "card_count": len(detected_cards)
            }
            
        except Exception as e:
            print(f"Card detection error: {e}")
            return {"has_cards": False, "cards": [], "strength": "unknown"}
    
    def detect_pot_size(self, img):
        # Check if calibration exists before accessing
        if not self.calibration or "regions" not in self.calibration:
            return {"pot_size": "unknown", "detected": False}
        
        # Check if cv2 is available
        if not VISION_AVAILABLE or cv2 is None:
            return {"pot_size": "unknown", "detected": False}
            
        try:
            pot_region = self.calibration["regions"]["pot_area"]
            x, y, w, h = pot_region
            if x + w < img.shape[1] and y + h < img.shape[0]:
                pot_area = img[y:y+h, x:x+w]
                gray = cv2.cvtColor(pot_area, cv2.COLOR_BGR2GRAY)
                edges = cv2.Canny(gray, 50, 150)
                pot_detected = cv2.countNonZero(edges) > 50
                if pot_detected:
                    return {"pot_size": "medium", "detected": True}
            return {"pot_size": "small", "detected": False}
        except Exception as e:
            return {"pot_size": "unknown", "detected": False}
    
    def detect_opponents(self, img):
        # Check if calibration exists before accessing
        if not self.calibration or "regions" not in self.calibration:
            return {"active_count": 2, "table_size": 6}
        
        # Check if cv2 is available
        if not VISION_AVAILABLE or cv2 is None:
            return {"active_count": 2, "table_size": 6}
            
        try:
            opponent_regions = self.calibration["regions"]["opponent_positions"]
            active_opponents = 0
            for seat, region in opponent_regions.items():
                x, y, w, h = region
                if x + w < img.shape[1] and y + h < img.shape[0]:
                    opponent_area = img[y:y+h, x:x+w]
                    gray = cv2.cvtColor(opponent_area, cv2.COLOR_BGR2GRAY)
                    edges = cv2.Canny(gray, 30, 100)
                    if cv2.countNonZero(edges) > 100:
                        active_opponents += 1
            return {"active_count": active_opponents, "table_size": len(opponent_regions)}
        except Exception as e:
            return {"active_count": 2, "table_size": 6}
    
    def detect_action_pending(self, img):
        return True
    
    def generate_situational_advice(self, cards, pot, opponents):
        """Generate advice based on actual detected cards."""
        detected_cards = cards.get("cards", [])
        hand_strength = cards.get("strength", "unknown")
        opponent_count = opponents.get("active_count", 2)
        pot_size = pot.get("pot_size", "medium")
        
        if not detected_cards:
            return self.generate_waiting_advice()
        
        self.hand_count += 1
        
        # Generate advice based on actual hand strength
        if hand_strength == "premium":
            if opponent_count <= 3:
                action, reason, confidence = "RAISE 4X", f"Premium hand ({' '.join(detected_cards)}) - maximize value", "green"
            else:
                action, reason, confidence = "RAISE 3X", f"Strong hand ({' '.join(detected_cards)}) vs many opponents", "green"
                
        elif hand_strength == "strong":
            if pot_size == "large":
                action, reason, confidence = "CALL", f"Good hand ({' '.join(detected_cards)}) - control pot size", "yellow"
            else:
                action, reason, confidence = "RAISE 2.5X", f"Strong hand ({' '.join(detected_cards)}) - build pot", "green"
                
        elif hand_strength == "medium":
            if opponent_count <= 3:
                action, reason, confidence = "CALL", f"Playable hand ({' '.join(detected_cards)}) short-handed", "yellow"
            else:
                action, reason, confidence = "FOLD", f"Marginal hand ({' '.join(detected_cards)}) vs many opponents", "red"
                
        elif hand_strength == "weak":
            if opponent_count <= 2 and pot_size == "small":
                action, reason, confidence = "CALL", f"Heads-up - any two cards ({' '.join(detected_cards)})", "yellow"
            else:
                action, reason, confidence = "FOLD", f"Weak hand ({' '.join(detected_cards)}) - save chips", "red"
        else:
            action, reason, confidence = "FOLD", f"Unknown hand strength - play safe", "red"
        
        return Suggestion(action=action, size_band="medium", why=f"{reason} (Hand #{self.hand_count})", confidence=confidence)
    
    def generate_hand_analysis(self, cards, pot):
        analyses = [
            ("OBSERVE TABLE", "Study opponent betting patterns"),
            ("NOTE POSITIONS", "Track who's playing tight/loose"),
            ("PREPARE STRATEGY", "Plan your next move"),
            ("WATCH FOR TELLS", "Look for physical/timing tells")
        ]
        action, reason = random.choice(analyses)
        return Suggestion(action=action, size_band="n/a", why=reason, confidence="green")
    
    def generate_waiting_advice(self):
        waiting_tips = [
            ("WAIT FOR CARDS", "Patience is key in poker"),
            ("STUDY OPPONENTS", "Use downtime to observe"),
            ("MANAGE BANKROLL", "Don't play beyond limits"),
            ("STAY FOCUSED", "Avoid distractions between hands")
        ]
        action, reason = random.choice(waiting_tips)
        return Suggestion(action=action, size_band="n/a", why=reason, confidence="green")
    
    def show_waiting_status(self, guard_status):
        waiting_advice = Suggestion(action="WAITING FOR GAME", size_band="n/a", why="Open PokerStars and join a table", confidence="yellow")
        self.overlay_manager.update(waiting_advice, guard_status, [])
    
    def show_analysis_status(self, guard_status):
        analysis_advice = Suggestion(action="ANALYZING TABLE", size_band="n/a", why="Real-time analysis in progress...", confidence="green")
        self.overlay_manager.update(analysis_advice, guard_status, [])
    
    def run(self):
        print("\n🏆 REAL-TIME POKER COACH")
        print("=" * 50)
        print("🎯 Live table analysis and strategic advice")
        print("🃏 Card detection and opponent tracking")
        print("🧠 Situational decision making")
        print("⚡ Works with calibrated PokerStars tables")
        print("")
        if not self.calibration:
            print("❌ No calibration found!")
            print("💡 Run: python3 simple_calibrate.py first")
            return
        try:
            self.start()
            print("💡 Real-time analysis running")
            self.overlay_manager.overlay.mainloop()
        except KeyboardInterrupt:
            print("\n👋 Shutting down...")
            self.stop()
        except Exception as e:
            print(f"❌ Application error: {e}")
            self.stop()

def main():
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    Path("calibration").mkdir(exist_ok=True)
    app = RealTimePokerCoach()
    app.run()

if __name__ == "__main__":
    main()
