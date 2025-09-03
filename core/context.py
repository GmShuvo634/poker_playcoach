#!/usr/bin/env python3
"""
Context Builder - Decision context assembly
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
from .state import Hand, Street

@dataclass
class DecisionContext:
    # Basic info
    position: str
    table_size: int
    effective_stack: float
    spr: float  # Stack-to-pot ratio
    
    # Pot characteristics
    pot_type: str  # 'HU' (heads-up) or 'MW' (multi-way)
    pot_size: float
    
    # Board analysis
    board_class: str  # 'dry', 'wet', 'paired', 'monotone', etc.
    board_cards: List[str]
    
    # Action sequence
    action_pattern: str  # 'x/b', 'b/r', 'x/x/b', etc.
    street: str
    
    # Hero hand
    hero_hand: List[str]
    
    # Opponents
    villains: List[Tuple[int, str, str]]  # (seat, type, confidence)
    active_players: int

class ContextBuilder:
    """Builds decision context for coaching engine."""
    
    def __init__(self):
        self.position_names = {
            0: "BB",     # Big Blind (Hero)
            1: "SB",     # Small Blind
            2: "BTN",    # Button
            3: "CO",     # Cutoff
            4: "HJ",     # Hijack
            5: "MP",     # Middle Position
            6: "EP",     # Early Position
        }
    
    def build_context(self, hand: Hand, player_profiles: Dict[str, Dict]) -> DecisionContext:
        """Build complete decision context."""
        try:
            # Basic position info
            position = self.get_position(hand.hero_seat, hand.dealer_seat, len(hand.seat_names))
            table_size = len(hand.seat_names)
            
            # Stack calculations
            hero_stack = hand.stacks.get(hand.hero_seat, 100.0)
            effective_stack = self.calculate_effective_stack(hand, hero_stack)
            spr = effective_stack / max(hand.pot_size, 1.0)
            
            # Pot analysis
            active_seats = self.count_active_players(hand)
            pot_type = "HU" if active_seats == 2 else "MW"
            
            # Board analysis
            board_cards = self.get_board_cards(hand)
            board_class = self.classify_board(board_cards)
            
            # Action pattern
            action_pattern = self.build_action_pattern(hand)
            
            # Villain profiles
            villains = self.get_villain_profiles(hand, player_profiles)
            
            return DecisionContext(
                position=position,
                table_size=table_size,
                effective_stack=effective_stack,
                spr=spr,
                pot_type=pot_type,
                pot_size=hand.pot_size,
                board_class=board_class,
                board_cards=board_cards,
                action_pattern=action_pattern,
                street=hand.current_street.name.lower(),
                hero_hand=hand.hole_cards,
                villains=villains,
                active_players=active_seats
            )
            
        except Exception as e:
            print(f"❌ Context building error: {e}")
            return self.create_default_context()
    
    def get_position(self, hero_seat: int, dealer_seat: int, table_size: int) -> str:
        """Calculate hero's position relative to dealer."""
        if table_size <= 2:
            return "HU"
        
        # Calculate seats to the right of dealer (clockwise)
        seats_from_dealer = (hero_seat - dealer_seat) % table_size
        
        position_map = {
            6: {0: "BB", 1: "SB", 2: "BTN", 3: "CO", 4: "MP", 5: "EP"},
            9: {0: "BB", 1: "SB", 2: "BTN", 3: "CO", 4: "HJ", 5: "MP", 6: "MP", 7: "EP", 8: "EP"}
        }
        
        # Use 6-max as default
        positions = position_map.get(table_size, position_map[6])
        return positions.get(seats_from_dealer, "Unknown")
    
    def calculate_effective_stack(self, hand: Hand, hero_stack: float) -> float:
        """Calculate effective stack (smallest stack in hand)."""
        all_stacks = [stack for seat, stack in hand.stacks.items() 
                     if seat in hand.seat_names and stack > 0]
        
        if not all_stacks:
            return hero_stack
        
        return min(min(all_stacks), hero_stack)
    
    def count_active_players(self, hand: Hand) -> int:
        """Count players still in the hand."""
        # Count players with stacks > 0 who haven't folded
        folded_seats = {action.seat for action in hand.actions if action.kind == "fold"}
        active_seats = {seat for seat, stack in hand.stacks.items() 
                       if stack > 0 and seat not in folded_seats}
        
        return len(active_seats)
    
    def get_board_cards(self, hand: Hand) -> List[str]:
        """Get current board cards."""
        board = []
        
        if hand.flop:
            board.extend(hand.flop)
        if hand.turn:
            board.append(hand.turn)
        if hand.river:
            board.append(hand.river)
            
        return board
    
    def classify_board(self, board_cards: List[str]) -> str:
        """Classify board texture."""
        if len(board_cards) < 3:
            return "preflop"
        
        # Extract ranks and suits
        ranks = [card[0] if card else '?' for card in board_cards]
        suits = [card[1] if len(card) > 1 else '?' for card in board_cards]
        
        # Check for pairs
        rank_counts = {}
        for rank in ranks:
            rank_counts[rank] = rank_counts.get(rank, 0) + 1
        
        if max(rank_counts.values()) >= 2:
            if max(rank_counts.values()) >= 3:
                return "trips"
            else:
                return "paired"
        
        # Check for flush draw
        suit_counts = {}
        for suit in suits:
            suit_counts[suit] = suit_counts.get(suit, 0) + 1
        
        if max(suit_counts.values()) >= 3:
            return "monotone"
        elif max(suit_counts.values()) == 2:
            return "two_tone"
        
        # Check for straight draws (simplified)
        if self.has_straight_potential(ranks):
            return "connected"
        
        # Check if high or low
        high_cards = sum(1 for rank in ranks if rank in ['A', 'K', 'Q', 'J', 'T'])
        if high_cards >= 2:
            return "high"
        else:
            return "low"
    
    def has_straight_potential(self, ranks: List[str]) -> bool:
        """Check if board has straight potential."""
        rank_values = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
        
        values = sorted([rank_values.get(rank, 0) for rank in ranks if rank in rank_values])
        
        if len(values) < 3:
            return False
        
        # Check for consecutive or near-consecutive
        for i in range(len(values) - 2):
            if values[i+2] - values[i] <= 4:  # Within straight range
                return True
        
        return False
    
    def build_action_pattern(self, hand: Hand) -> str:
        """Build action pattern string."""
        if not hand.actions:
            return "x"
        
        # Group actions by street
        street_actions = {}
        for action in hand.actions:
            street = action.street.name.lower()
            if street not in street_actions:
                street_actions[street] = []
            street_actions[street].append(action.kind[0])  # First letter
        
        # Build pattern string
        pattern_parts = []
        for street in ['pre', 'flop', 'turn', 'river']:
            if street in street_actions:
                street_pattern = '/'.join(street_actions[street])
                pattern_parts.append(street_pattern)
        
        return ' | '.join(pattern_parts) if pattern_parts else "x"
    
    def get_villain_profiles(self, hand: Hand, player_profiles: Dict[str, Dict]) -> List[Tuple[int, str, str]]:
        """Get villain profiles for context."""
        villains = []
        
        for seat, name in hand.seat_names.items():
            if seat != hand.hero_seat and name in player_profiles:
                profile = player_profiles[name]
                villains.append((seat, profile["type"], profile["confidence"]))
        
        return villains
    
    def create_default_context(self) -> DecisionContext:
        """Create default context for error cases."""
        return DecisionContext(
            position="Unknown",
            table_size=6,
            effective_stack=100.0,
            spr=10.0,
            pot_type="MW",
            pot_size=5.0,
            board_class="unknown",
            board_cards=[],
            action_pattern="x",
            street="pre",
            hero_hand=[],
            villains=[],
            active_players=2
        )