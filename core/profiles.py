#!/usr/bin/env python3
"""
Player Profiling - VPIP/PFR/TAG classification
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import time
import sqlite3

@dataclass
class PlayerStats:
    hands: int = 0
    vpip: int = 0  # Voluntarily put money in pot
    pfr: int = 0   # Pre-flop raise
    three_b: int = 0  # 3-bet
    f3b: int = 0   # Fold to 3-bet
    cbet_f: int = 0  # Continuation bet flop
    cbet_t: int = 0  # Continuation bet turn
    wtsd: int = 0   # Went to showdown
    wsd_won: int = 0  # Won at showdown
    bets: int = 0
    calls: int = 0
    checks: int = 0
    folds: int = 0
    
    @property
    def AF(self) -> float:
        """Aggression Factor."""
        return self.bets / max(1, self.calls)
    
    @property
    def AFq(self) -> float:
        """Aggression Frequency."""
        total = self.bets + self.calls + self.checks
        return self.bets / max(1, total)
    
    @property
    def vpip_pct(self) -> float:
        return 100 * self.vpip / max(1, self.hands)
    
    @property
    def pfr_pct(self) -> float:
        return 100 * self.pfr / max(1, self.hands)
    
    @property
    def three_bet_pct(self) -> float:
        return 100 * self.three_b / max(1, self.hands)


def classify(stats: PlayerStats, now: Optional[float] = None) -> Tuple[str, str]:
    """Classify player type and confidence level."""
    
    if stats.hands < 10:
        return ("Unknown", "very_low")
    elif stats.hands < 30:
        confidence = "low"
    elif stats.hands < 100:
        confidence = "med"
    else:
        confidence = "high"
    
    vpip = stats.vpip_pct
    pfr = stats.pfr_pct
    three_bet = stats.three_bet_pct
    af = stats.AF
    
    # Classification thresholds
    if vpip >= 40 and three_bet >= 10:
        return ("Maniac", confidence)
    elif vpip >= 35 and pfr < 10:
        return ("LAP", confidence)  # Loose-Aggressive-Passive (Calling Station)
    elif vpip <= 18 and pfr < 8:
        return ("TP", confidence)   # Tight-Passive (Nit)
    elif vpip >= 28 and pfr >= 22:
        return ("LAG", confidence)  # Loose-Aggressive
    elif 18 <= vpip <= 25 and 14 <= pfr <= 20:
        return ("TAG", confidence)  # Tight-Aggressive
    elif vpip <= 15 and pfr >= 12:
        return ("Rock", confidence) # Super tight but aggressive
    else:
        return ("Regular", confidence)

class PlayerProfiler:
    """Manages player profiles and statistics."""
    
    def __init__(self, db_path: str = "data/profiles.sqlite"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.init_database()
        self.stats_cache: Dict[str, PlayerStats] = {}
    
    def normalize_player_name(self, raw_name: str) -> str:
        """Normalize player name to canonical form."""
        if not raw_name:
            return "Unknown"
        
        # Basic normalization
        canonical = raw_name.strip().lower()
        canonical = ''.join(c for c in canonical if c.isalnum())
        
        # Handle common variations
        if len(canonical) < 3:
            canonical = f"player_{canonical}"
        
        return canonical
    
    def init_database(self):
        """Initialize database tables."""
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS players (
                player_id TEXT PRIMARY KEY,
                canonical_name TEXT,
                first_seen REAL,
                last_seen REAL,
                total_hands INTEGER DEFAULT 0,
                vpip_count INTEGER DEFAULT 0,
                pfr_count INTEGER DEFAULT 0,
                three_bet_count INTEGER DEFAULT 0,
                fold_to_3bet_count INTEGER DEFAULT 0,
                cbet_flop_count INTEGER DEFAULT 0,
                cbet_turn_count INTEGER DEFAULT 0,
                wtsd_count INTEGER DEFAULT 0,
                wsd_won_count INTEGER DEFAULT 0,
                bet_count INTEGER DEFAULT 0,
                call_count INTEGER DEFAULT 0,
                check_count INTEGER DEFAULT 0,
                fold_count INTEGER DEFAULT 0,
                player_type TEXT DEFAULT 'Unknown',
                confidence TEXT DEFAULT 'low'
            )
        ''')
        self.conn.commit()
    
    def get_or_create_player(self, raw_name: str) -> dict:
        """Get existing player or create new one."""
        canonical_name = self.normalize_player_name(raw_name)
        
        cursor = self.conn.execute('SELECT * FROM players WHERE player_id = ?', (canonical_name,))
        player = cursor.fetchone()
        
        if not player:
            self.conn.execute('''
                INSERT INTO players (player_id, canonical_name, first_seen, last_seen)
                VALUES (?, ?, ?, ?)
            ''', (canonical_name, canonical_name, time.time(), time.time()))
            self.conn.commit()
        else:
            self.conn.execute('UPDATE players SET last_seen = ? WHERE player_id = ?', 
                            (time.time(), canonical_name))
            self.conn.commit()
        
        return {'player_id': canonical_name, 'canonical_name': canonical_name}
    
    def update_player_action(self, player_name: str, action_type: str, street: str, amount: float = 0.0):
        """Update player statistics with new action."""
        player = self.get_or_create_player(player_name)
        canonical_name = player['player_id']
        
        # Build update query
        updates = []
        
        if action_type == "new_hand":
            updates.append("total_hands = total_hands + 1")
        elif action_type == "bet":
            updates.append("bet_count = bet_count + 1")
            if street == "pre":
                updates.append("pfr_count = pfr_count + 1")
                updates.append("vpip_count = vpip_count + 1")
        elif action_type == "call":
            updates.append("call_count = call_count + 1")
            if street == "pre":
                updates.append("vpip_count = vpip_count + 1")
        elif action_type == "raise":
            updates.append("bet_count = bet_count + 1")
            if street == "pre":
                updates.append("pfr_count = pfr_count + 1")
                updates.append("vpip_count = vpip_count + 1")
        elif action_type == "check":
            updates.append("check_count = check_count + 1")
        elif action_type == "fold":
            updates.append("fold_count = fold_count + 1")
        elif action_type == "3bet":
            updates.append("three_bet_count = three_bet_count + 1")
        elif action_type == "fold_to_3bet":
            updates.append("fold_to_3bet_count = fold_to_3bet_count + 1")
        elif action_type == "cbet_flop":
            updates.append("cbet_flop_count = cbet_flop_count + 1")
        elif action_type == "cbet_turn":
            updates.append("cbet_turn_count = cbet_turn_count + 1")
        elif action_type == "wtsd":
            updates.append("wtsd_count = wtsd_count + 1")
        elif action_type == "won_showdown":
            updates.append("wsd_won_count = wsd_won_count + 1")
        
        if updates:
            query = f"UPDATE players SET {', '.join(updates)} WHERE player_id = ?"
            self.conn.execute(query, (canonical_name,))
            
        # Update classification
        stats = self.get_player_stats(player_name)
        player_type, confidence = classify(stats)
        self.conn.execute('UPDATE players SET player_type = ?, confidence = ? WHERE player_id = ?',
                         (player_type, confidence, canonical_name))
        self.conn.commit()
    
    def get_player_stats(self, player_name: str) -> PlayerStats:
        """Get current stats for player."""
        canonical_name = self.normalize_player_name(player_name)
        
        # Check cache first
        if canonical_name in self.stats_cache:
            return self.stats_cache[canonical_name]
        
        cursor = self.conn.execute('SELECT * FROM players WHERE player_id = ?', (canonical_name,))
        player = cursor.fetchone()
        
        if player:
            # player is a tuple from sqlite
            stats = PlayerStats(
                hands=player[4],      # total_hands
                vpip=player[5],       # vpip_count
                pfr=player[6],        # pfr_count
                three_b=player[7],    # three_bet_count
                f3b=player[8],        # fold_to_3bet_count
                cbet_f=player[9],     # cbet_flop_count
                cbet_t=player[10],    # cbet_turn_count
                wtsd=player[11],      # wtsd_count
                wsd_won=player[12],   # wsd_won_count
                bets=player[13],      # bet_count
                calls=player[14],     # call_count
                checks=player[15],    # check_count
                folds=player[16]      # fold_count
            )
        else:
            stats = PlayerStats()
        
        # Cache the stats
        self.stats_cache[canonical_name] = stats
        return stats
    
    def get_player_profile(self, player_name: str) -> Dict:
        """Get complete player profile for coaching engine."""
        stats = self.get_player_stats(player_name)
        player_type, confidence = classify(stats)
        
        return {
            "name": player_name,
            "type": player_type,
            "confidence": confidence,
            "hands": stats.hands,
            "vpip": stats.vpip_pct,
            "pfr": stats.pfr_pct,
            "3bet": stats.three_bet_pct,
            "aggression": stats.AF,
            "af_freq": stats.AFq
        }
    
    def get_all_active_players(self) -> List[Dict]:
        """Get profiles for all recently active players."""
        cutoff_time = time.time() - (24 * 60 * 60)  # Last 24 hours
        
        
        players = self.conn.execute('''
            SELECT canonical_name FROM players 
            WHERE last_seen >= ? 
            ORDER BY total_hands DESC 
            LIMIT 20
        ''', (cutoff_time,)).fetchall()
        
        return [self.get_player_profile(p[0]) for p in players]
    
    def cleanup_old_stats(self, days_old: int = 30):
        """Clean up old player stats (time decay)."""
        cutoff_time = time.time() - (days_old * 24 * 60 * 60)
        
        decay_factor = 0.5
        self.conn.execute('''
            UPDATE players SET 
                vpip_count = CAST(vpip_count * ? AS INTEGER),
                pfr_count = CAST(pfr_count * ? AS INTEGER),
                total_hands = CAST(total_hands * ? AS INTEGER)
            WHERE last_seen < ?
        ''', (decay_factor, decay_factor, decay_factor, cutoff_time))
        
        updated = self.conn.execute('SELECT changes()').fetchone()[0]
        self.conn.commit()
        print(f"Applied time decay to {len(old_players)} old player profiles")