#!/usr/bin/env python3
"""
Coach Engine - Rule-based strategic advice
"""

import yaml
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from .context import DecisionContext

@dataclass
class Suggestion:
    action: str         # 'fold','call','raise_small','raise_med','raise_big','overbet','shove_short'
    size_band: str      # 'small','med','big','overbet','n/a'
    why: str
    confidence: str     # 'green','yellow','red'

class CoachEngine:
    """Professional rule-based coaching engine."""
    
    def __init__(self, rules_path: str = None):
        self.rules = self.load_default_rules()
        if rules_path:
            try:
                with open(rules_path, 'r') as f:
                    custom_rules = yaml.safe_load(f)
                    self.rules.update(custom_rules)
            except Exception as e:
                print(f"⚠️ Could not load custom rules: {e}")
    
    def load_default_rules(self) -> Dict[str, Any]:
        """Load default strategic rules."""
        return {
            "preflop": {
                "premium_hands": ["AA", "KK", "QQ", "AK"],
                "strong_hands": ["JJ", "TT", "AQ", "AJ", "KQ"],
                "medium_hands": ["99", "88", "AT", "KJ", "QJ"],
                "position_factor": {
                    "EP": 0.7,
                    "MP": 0.8,
                    "HJ": 0.9,
                    "CO": 1.0,
                    "BTN": 1.2,
                    "SB": 0.8,
                    "BB": 0.9
                }
            },
            "postflop": {
                "spr_thresholds": {
                    "low": 3.0,
                    "medium": 8.0,
                    "high": 15.0
                },
                "board_adjustments": {
                    "dry": 1.1,
                    "wet": 0.9,
                    "paired": 0.8,
                    "monotone": 0.7
                }
            },
            "opponent_adjustments": {
                "Nit": {"bluff_factor": 1.5, "value_factor": 0.8},
                "TAG": {"bluff_factor": 1.0, "value_factor": 1.0},
                "LAG": {"bluff_factor": 0.7, "value_factor": 1.2},
                "LAP": {"bluff_factor": 0.3, "value_factor": 1.5},
                "Maniac": {"bluff_factor": 0.2, "value_factor": 1.3},
                "Rock": {"bluff_factor": 1.8, "value_factor": 0.7}
            },
            "sizing": {
                "small": {"min": 0.25, "max": 0.4},
                "medium": {"min": 0.5, "max": 0.7},
                "big": {"min": 0.75, "max": 1.0},
                "overbet": {"min": 1.1, "max": 1.5}
            }
        }
    
    def advise(self, ctx: DecisionContext) -> Suggestion:
        """Generate strategic advice."""
        try:
            if ctx.street == "pre":
                return self.advise_preflop(ctx)
            else:
                return self.advise_postflop(ctx)
        except Exception as e:
            return Suggestion(
                action="fold",
                size_band="n/a",
                why=f"Analysis error: {str(e)[:30]}",
                confidence="red"
            )
    
    def advise_preflop(self, ctx: DecisionContext) -> Suggestion:
        """Preflop strategic advice."""
        hand_strength = self.evaluate_preflop_hand(ctx.hero_hand)
        position_factor = self.rules["preflop"]["position_factor"].get(ctx.position, 1.0)
        
        # Adjust for opponents
        villain_adjustment = 1.0
        for seat, villain_type, conf in ctx.villains:
            if conf in ["med", "high"]:
                adjustments = self.rules["opponent_adjustments"].get(villain_type, {})
                villain_adjustment *= adjustments.get("value_factor", 1.0)
        
        # Calculate adjusted strength
        adjusted_strength = hand_strength * position_factor * villain_adjustment
        
        # Decision logic
        if adjusted_strength >= 90:
            return Suggestion(
                action="raise_big",
                size_band="big",
                why="Premium hand - raise for value",
                confidence="green"
            )
        elif adjusted_strength >= 70:
            # Check opponent types
            if any(vtype == "Nit" for _, vtype, _ in ctx.villains):
                return Suggestion(
                    action="raise_med",
                    size_band="med",
                    why="Strong hand vs tight players",
                    confidence="green"
                )
            else:
                return Suggestion(
                    action="raise_small",
                    size_band="small",
                    why="Good hand - build pot",
                    confidence="green"
                )
        elif adjusted_strength >= 50:
            if ctx.position in ["BTN", "CO", "HJ"]:
                return Suggestion(
                    action="call",
                    size_band="n/a",
                    why="Position play - see flop",
                    confidence="yellow"
                )
            else:
                return Suggestion(
                    action="fold",
                    size_band="n/a",
                    why="Marginal hand out of position",
                    confidence="yellow"
                )
        else:
            return Suggestion(
                action="fold",
                size_band="n/a",
                why="Weak hand - save chips",
                confidence="green"
            )
    
    def advise_postflop(self, ctx: DecisionContext) -> Suggestion:
        """Postflop strategic advice."""
        hand_strength = self.evaluate_postflop_hand(ctx.hero_hand, ctx.board_cards)
        
        # SPR considerations
        if ctx.spr <= 2:
            return self.advise_low_spr(ctx, hand_strength)
        elif ctx.spr <= 8:
            return self.advise_medium_spr(ctx, hand_strength)
        else:
            return self.advise_high_spr(ctx, hand_strength)
    
    def advise_low_spr(self, ctx: DecisionContext, hand_strength: float) -> Suggestion:
        """Low SPR strategy (≤2)."""
        if hand_strength >= 80:
            return Suggestion(
                action="shove_short",
                size_band="big",
                why="Top pair+ at low SPR - get it in",
                confidence="green"
            )
        elif hand_strength >= 60:
            # Check opponents
            if any(vtype == "Nit" for _, vtype, _ in ctx.villains):
                return Suggestion(
                    action="raise_big",
                    size_band="big",
                    why="Nit will fold - pressure with big bet",
                    confidence="green"
                )
            else:
                return Suggestion(
                    action="call",
                    size_band="n/a",
                    why="Decent hand but dangerous opponents",
                    confidence="yellow"
                )
        else:
            return Suggestion(
                action="fold",
                size_band="n/a",
                why="Weak hand at low SPR - fold",
                confidence="green"
            )
    
    def advise_medium_spr(self, ctx: DecisionContext, hand_strength: float) -> Suggestion:
        """Medium SPR strategy (2-8)."""
        board_factor = self.rules["postflop"]["board_adjustments"].get(ctx.board_class, 1.0)
        adjusted_strength = hand_strength * board_factor
        
        if adjusted_strength >= 85:
            # Check for calling stations
            if any(vtype == "LAP" for _, vtype, _ in ctx.villains):
                return Suggestion(
                    action="raise_big",
                    size_band="big",
                    why="Value bet vs calling station",
                    confidence="green"
                )
            else:
                return Suggestion(
                    action="raise_med",
                    size_band="med",
                    why="Strong hand - bet for value",
                    confidence="green"
                )
        elif adjusted_strength >= 60:
            if ctx.pot_type == "HU":
                return Suggestion(
                    action="raise_small",
                    size_band="small",
                    why="Heads-up - apply pressure",
                    confidence="green"
                )
            else:
                return Suggestion(
                    action="call",
                    size_band="n/a",
                    why="Decent hand multiway - proceed cautiously",
                    confidence="yellow"
                )
        else:
            # Bluff considerations
            if any(vtype == "Nit" for _, vtype, _ in ctx.villains) and ctx.board_class in ["dry", "high"]:
                return Suggestion(
                    action="raise_med",
                    size_band="med",
                    why="Bluff tight players on dry boards",
                    confidence="yellow"
                )
            else:
                return Suggestion(
                    action="fold",
                    size_band="n/a",
                    why="Weak hand - don't bluff calling stations",
                    confidence="green"
                )
    
    def advise_high_spr(self, ctx: DecisionContext, hand_strength: float) -> Suggestion:
        """High SPR strategy (>8)."""
        if hand_strength >= 90:
            return Suggestion(
                action="raise_small",
                size_band="small",
                why="Nuts - small bet to build pot",
                confidence="green"
            )
        elif hand_strength >= 70:
            return Suggestion(
                action="call",
                size_band="n/a",
                why="Good hand deep - keep pot controlled",
                confidence="green"
            )
        else:
            return Suggestion(
                action="fold",
                size_band="n/a",
                why="Deep stacks - need strong hands",
                confidence="green"
            )
    
    def evaluate_preflop_hand(self, hole_cards: List[str]) -> float:
        """Evaluate preflop hand strength."""
        if len(hole_cards) < 2:
            return 0.0
        
        # Simple hand evaluation
        card1, card2 = hole_cards[0], hole_cards[1]
        rank1, rank2 = card1[0], card2[0]
        
        # Premium pairs
        if rank1 == rank2:
            if rank1 in ['A', 'K', 'Q']:
                return 95.0
            elif rank1 in ['J', 'T']:
                return 80.0
            else:
                return 60.0
        
        # Ace hands
        if 'A' in [rank1, rank2]:
            other_rank = rank2 if rank1 == 'A' else rank1
            if other_rank in ['K', 'Q']:
                return 85.0
            elif other_rank in ['J', 'T']:
                return 70.0
            else:
                return 50.0
        
        # Face cards
        if all(rank in ['K', 'Q', 'J'] for rank in [rank1, rank2]):
            return 65.0
        
        # Default
        return 30.0
    
    def evaluate_postflop_hand(self, hole_cards: List[str], board_cards: List[str]) -> float:
        """Evaluate postflop hand strength (simplified)."""
        if len(hole_cards) < 2 or len(board_cards) < 3:
            return 50.0
        
        # This is a simplified evaluation
        # Real implementation would use proper hand evaluation
        
        all_cards = hole_cards + board_cards
        ranks = [card[0] for card in all_cards]
        suits = [card[1] for card in all_cards]
        
        # Check for pairs/trips
        rank_counts = {}
        for rank in ranks:
            rank_counts[rank] = rank_counts.get(rank, 0) + 1
        
        max_rank_count = max(rank_counts.values())
        
        if max_rank_count >= 4:
            return 98.0  # Quads
        elif max_rank_count >= 3:
            return 90.0  # Trips
        elif max_rank_count >= 2:
            return 70.0  # Pair
        
        # Check for flush
        suit_counts = {}
        for suit in suits:
            suit_counts[suit] = suit_counts.get(suit, 0) + 1
        
        if max(suit_counts.values()) >= 5:
            return 85.0  # Flush
        
        # Default strength
        return 40.0