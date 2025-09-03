#!/usr/bin/env python3
"""
State Tracker - Poker hand state machine
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional, Dict
import time

class Street(Enum):
    WAITING = auto()
    PRE = auto()
    FLOP = auto()
    TURN = auto()
    RIVER = auto()
    SHOWDOWN = auto()
    HAND_END = auto()

@dataclass
class Action:
    street: Street
    seat: int
    kind: str   # 'bet','call','raise','check','fold','allin'
    amount: float
    pot_after: float
    ts: float

@dataclass
class Hand:
    hand_id: str
    table_id: int
    started_at: float
    seat_names: Dict[int, str] = field(default_factory=dict)
    dealer_seat: int = 0
    hero_seat: int = 0
    actions: List[Action] = field(default_factory=list)
    
    # Cards
    hole_cards: List[str] = field(default_factory=list)
    flop: Optional[List[str]] = None
    turn: Optional[str] = None
    river: Optional[str] = None
    
    # State tracking
    current_street: Street = Street.WAITING
    pot_size: float = 0.0
    stacks: Dict[int, float] = field(default_factory=dict)
    
    # Action tracking
    current_actor: Optional[int] = None
    action_pending: bool = False

class StateTracker:
    """Track poker hand state machine."""
    
    def __init__(self, calibration: dict):
        self.calibration = calibration
        self.current_hands: Dict[int, Hand] = {}  # table_id -> Hand
        self.hand_counter = 0
        
    def update(self, table_id: int, reads: dict) -> Optional[Hand]:
        """Update state from vision reads."""
        try:
            # Get or create current hand for this table
            if table_id not in self.current_hands:
                self.current_hands[table_id] = self.create_new_hand(table_id)
            
            hand = self.current_hands[table_id]
            
            # Update from reads
            self.update_cards(hand, reads)
            self.update_pot_and_stacks(hand, reads)
            self.update_street(hand)
            self.detect_actions(hand, reads)
            
            # Check if hand is complete
            if self.is_hand_complete(hand):
                completed_hand = hand
                del self.current_hands[table_id]
                return completed_hand
            
            return None
            
        except Exception as e:
            print(f"❌ State update error: {e}")
            return None
    
    def create_new_hand(self, table_id: int) -> Hand:
        """Create new hand."""
        self.hand_counter += 1
        hand_id = f"hand_{table_id}_{self.hand_counter}_{int(time.time())}"
        
        return Hand(
            hand_id=hand_id,
            table_id=table_id,
            started_at=time.time(),
            hero_seat=0  # Assume hero is seat 0
        )
    
    def update_cards(self, hand: Hand, reads: dict):
        """Update card information."""
        # Update hole cards
        hole_cards = []
        for card_data in reads.get("hole_cards", []):
            if card_data["card"] and card_data["confidence"] > 0.7:
                hole_cards.append(card_data["card"])
        
        if len(hole_cards) >= 2:
            hand.hole_cards = hole_cards[:2]
        
        # Update board cards
        board_cards = []
        for card_data in reads.get("board_cards", []):
            if card_data["card"] and card_data["confidence"] > 0.7:
                board_cards.append(card_data["card"])
        
        # Determine board state
        if len(board_cards) >= 3 and hand.flop is None:
            hand.flop = board_cards[:3]
        if len(board_cards) >= 4 and hand.turn is None:
            hand.turn = board_cards[3]
        if len(board_cards) >= 5 and hand.river is None:
            hand.river = board_cards[4]
    
    def update_pot_and_stacks(self, hand: Hand, reads: dict):
        """Update pot size and stack information."""
        # Update pot
        pot_data = reads.get("pot_amount")
        if pot_data and pot_data["amount"] and pot_data["confidence"] > 0.6:
            new_pot = pot_data["amount"]
            
            # Sanity check - pot should only increase
            if new_pot >= hand.pot_size:
                hand.pot_size = new_pot
        
        # Update stacks
        for seat, stack_data in reads.get("stacks", {}).items():
            if stack_data["amount"] and stack_data["confidence"] > 0.6:
                hand.stacks[int(seat)] = stack_data["amount"]
    
    def update_street(self, hand: Hand):
        """Update current street based on board cards."""
        if hand.river is not None:
            hand.current_street = Street.RIVER
        elif hand.turn is not None:
            hand.current_street = Street.TURN
        elif hand.flop is not None:
            hand.current_street = Street.FLOP
        elif len(hand.hole_cards) >= 2:
            hand.current_street = Street.PRE
        else:
            hand.current_street = Street.WAITING
    
    def detect_actions(self, hand: Hand, reads: dict):
        """Detect player actions from stack/pot changes."""
        # This is simplified - real implementation would track stack deltas
        # and infer actions based on pot increases and stack decreases
        
        # For now, just detect if it's hero's turn
        # (In real implementation, this would use more sophisticated detection)
        hand.action_pending = hand.current_street in [Street.PRE, Street.FLOP, Street.TURN, Street.RIVER]
        hand.current_actor = hand.hero_seat if hand.action_pending else None
    
    def is_hand_complete(self, hand: Hand) -> bool:
        """Check if hand is complete."""
        # Hand is complete if we reach showdown or everyone folds
        return hand.current_street == Street.SHOWDOWN or hand.pot_size == 0
    
    def get_current_hand(self, table_id: int) -> Optional[Hand]:
        """Get current hand for table."""
        return self.current_hands.get(table_id)
    
    def add_action(self, table_id: int, seat: int, action_type: str, amount: float = 0.0):
        """Manually add action (for testing)."""
        if table_id in self.current_hands:
            hand = self.current_hands[table_id]
            action = Action(
                street=hand.current_street,
                seat=seat,
                kind=action_type,
                amount=amount,
                pot_after=hand.pot_size + amount,
                ts=time.time()
            )
            hand.actions.append(action)
            hand.pot_size += amount