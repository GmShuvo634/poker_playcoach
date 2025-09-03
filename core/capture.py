#!/usr/bin/env python3
"""
Capture Service - Multi-table screen capture at 10-15 FPS
"""

import time
import threading
from dataclasses import dataclass
from typing import Tuple, Optional, List
import numpy as np

try:
    import mss
    MSS_AVAILABLE = True
except ImportError:
    MSS_AVAILABLE = False

@dataclass
class Frame:
    img: np.ndarray
    ts: float
    table_id: int

class Ring:
    """Thread-safe ring buffer for latest frame."""
    def __init__(self):
        self._latest: Optional[Frame] = None
        self._lock = threading.Lock()
        
    def put(self, frame: Frame):
        with self._lock:
            self._latest = frame
            
    def get_latest(self) -> Optional[Frame]:
        with self._lock:
            return self._latest

class CaptureService:
    """High-performance multi-table screen capture."""
    
    def __init__(self, regions: List[Tuple[int, int, int, int]], fps: int = 12):
        self.regions = regions  # [(x, y, width, height), ...]
        self.fps = fps
        self.rings = [Ring() for _ in regions]
        self._stop = threading.Event()
        self._running = False
        self._capture_thread = None
        
        if not MSS_AVAILABLE:
            print("⚠️ MSS not available - screen capture disabled")
            self.mss_enabled = False
        else:
            self.mss_enabled = True
    
    def start(self):
        """Start capture service."""
        if self._running:
            return
            
        self._running = True
        self._stop.clear()
        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._capture_thread.start()
        print(f"✅ Capture service started: {len(self.regions)} tables at {self.fps} FPS")
    
    def stop(self):
        """Stop capture service."""
        self._running = False
        self._stop.set()
        if self._capture_thread:
            self._capture_thread.join(timeout=1.0)
        print("⏹ Capture service stopped")
    
    def get_latest_frame(self, table_id: int) -> Optional[Frame]:
        """Get latest frame for specific table."""
        if 0 <= table_id < len(self.rings):
            return self.rings[table_id].get_latest()
        return None
    
    def get_all_latest_frames(self) -> List[Optional[Frame]]:
        """Get latest frames for all tables."""
        return [ring.get_latest() for ring in self.rings]
    
    def _capture_loop(self):
        """Main capture loop - runs in background thread."""
        if not self.mss_enabled:
            print("⚠️ Screen capture disabled - MSS not available")
            return
            
        try:
            with mss.mss() as sct:
                interval = 1.0 / max(1, self.fps)
                
                while not self._stop.is_set():
                    t0 = time.time()
                    
                    try:
                        # Capture all regions
                        for table_id, region in enumerate(self.regions):
                            x, y, width, height = region
                            
                            # Grab screenshot
                            monitor = {"left": x, "top": y, "width": width, "height": height}
                            shot = sct.grab(monitor)
                            
                            # Convert to numpy array (BGR format for OpenCV)
                            img = np.array(shot)[:, :, :3]  # BGRA -> BGR
                            
                            # Store in ring buffer
                            frame = Frame(img=img, ts=time.time(), table_id=table_id)
                            self.rings[table_id].put(frame)
                        
                        # Maintain target FPS
                        elapsed = time.time() - t0
                        if elapsed < interval:
                            time.sleep(interval - elapsed)
                            
                    except Exception as e:
                        print(f"❌ Capture error: {e}")
                        time.sleep(0.1)  # Brief pause on error
        except Exception as e:
            print(f"❌ MSS initialization failed: {e}")
            self.mss_enabled = False

class TableRegionManager:
    """Manages table region definitions and calibration."""
    
    def __init__(self):
        self.table_regions = []
        self.default_regions = [
            (100, 100, 800, 600),   # Table 1
            (950, 100, 800, 600),   # Table 2  
            (100, 750, 800, 600),   # Table 3
            (950, 750, 800, 600),   # Table 4
        ]
    
    def get_regions(self) -> List[Tuple[int, int, int, int]]:
        """Get configured table regions."""
        if self.table_regions:
            return self.table_regions
        else:
            # Return first default region for single table
            return [self.default_regions[0]]
    
    def add_region(self, x: int, y: int, width: int, height: int):
        """Add a new table region."""
        self.table_regions.append((x, y, width, height))
    
    def clear_regions(self):
        """Clear all configured regions."""
        self.table_regions.clear()
