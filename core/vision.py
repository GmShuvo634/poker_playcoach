#!/usr/bin/env python3
"""
Vision System - Card detection and OCR
"""

from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict, Union
import os
import glob

try:
    import cv2
    import numpy as np
    import pytesseract
    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False

@dataclass
class Read:
    value: Union[str, float, None]
    conf: float

class CardDetector:
    """OpenCV template matching for card detection."""
    
    def __init__(self, template_dir: str):
        self.templates = {}
        self.load_templates(template_dir)
        self.match_threshold = 0.8
        
    def load_templates(self, template_dir: str):
        """Load card templates for matching."""
        if not VISION_AVAILABLE:
            return
            
        # Create basic card templates if directory doesn't exist
        if not os.path.exists(template_dir):
            os.makedirs(template_dir, exist_ok=True)
            self.create_basic_templates(template_dir)
        
        # Load existing templates
        template_files = glob.glob(os.path.join(template_dir, "*.png"))
        
        for template_file in template_files:
            card_name = os.path.splitext(os.path.basename(template_file))[0]
            template = cv2.imread(template_file, cv2.IMREAD_GRAYSCALE)
            
            if template is not None:
                self.templates[card_name] = template
        
        print(f"✅ Loaded {len(self.templates)} card templates")
    
    def create_basic_templates(self, template_dir: str):
        """Create basic card templates (placeholder for real templates)."""
        if not VISION_AVAILABLE:
            return
            
        # Create simple rectangular templates for each card
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        suits = ['s', 'h', 'd', 'c']
        
        for rank in ranks:
            for suit in suits:
                # Create a simple template (white rectangle with black border)
                template = np.ones((50, 35), dtype=np.uint8) * 255
                cv2.rectangle(template, (0, 0), (34, 49), 0, 2)
                
                # Add simple rank indicator
                cv2.putText(template, rank, (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
                
                card_name = f"{rank}{suit}"
                template_path = os.path.join(template_dir, f"{card_name}.png")
                cv2.imwrite(template_path, template)
        
        print(f"✅ Created {len(ranks) * len(suits)} basic card templates")
    
    def read_card(self, roi_img) -> Read:
        """Detect card using template matching."""
        if not VISION_AVAILABLE or roi_img is None or roi_img.size == 0:
            return Read(value=None, conf=0.0)
        
        try:
            # Convert to grayscale if needed
            if len(roi_img.shape) == 3:
                gray_roi = cv2.cvtColor(roi_img, cv2.COLOR_BGR2GRAY)
            else:
                gray_roi = roi_img
            
            best_match = None
            best_conf = 0.0
            
            # Try each template
            for card_name, template in self.templates.items():
                try:
                    # Match template
                    result = cv2.matchTemplate(gray_roi, template, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, _ = cv2.minMaxLoc(result)
                    
                    if max_val > best_conf:
                        best_conf = max_val
                        best_match = card_name
                        
                except Exception as e:
                    continue
            
            # Return best match if above threshold
            if best_conf >= self.match_threshold:
                return Read(value=best_match, conf=best_conf)
            else:
                return Read(value=None, conf=best_conf)
                
        except Exception as e:
            return Read(value=None, conf=0.0)

class TextOCR:
    """Tesseract OCR for pot sizes and stack amounts."""
    
    def __init__(self):
        self.digit_config = '--psm 8 -c tessedit_char_whitelist=0123456789.,$'
        
    def read_amount(self, roi_img) -> Read:
        """Extract numeric amount from image region."""
        if not VISION_AVAILABLE or roi_img is None or roi_img.size == 0:
            return Read(value=None, conf=0.0)
        
        try:
            # Preprocess for better OCR
            if len(roi_img.shape) == 3:
                gray = cv2.cvtColor(roi_img, cv2.COLOR_BGR2GRAY)
            else:
                gray = roi_img
            
            # Enhance contrast
            gray = cv2.convertScaleAbs(gray, alpha=1.5, beta=30)
            
            # Run OCR
            text = pytesseract.image_to_string(gray, config=self.digit_config)
            text = text.strip().replace('\n', '').replace(' ', '')
            
            # Parse amount
            amount = self.parse_amount(text)
            
            if amount is not None:
                # Confidence based on text clarity
                conf = min(len(text) / 10.0, 0.95)
                return Read(value=amount, conf=conf)
            else:
                return Read(value=None, conf=0.0)
                
        except Exception as e:
            return Read(value=None, conf=0.0)
    
    def parse_amount(self, text: str) -> Optional[float]:
        """Parse amount from OCR text."""
        if not text:
            return None
            
        # Remove currency symbols and commas
        cleaned = text.replace('$', '').replace(',', '').replace('€', '')
        
        try:
            # Try to parse as float
            amount = float(cleaned)
            return amount if 0 <= amount <= 1000000 else None
        except ValueError:
            # Try to extract digits
            digits = ''.join(c for c in cleaned if c.isdigit() or c == '.')
            if digits:
                try:
                    return float(digits)
                except ValueError:
                    return None
        return None

class DealerDetector:
    """Detect dealer button position."""
    
    def __init__(self):
        self.button_template = None
        self.create_button_template()
    
    def create_button_template(self):
        """Create dealer button template."""
        if not VISION_AVAILABLE:
            return
            
        # Create circular dealer button template
        self.button_template = np.zeros((20, 20), dtype=np.uint8)
        cv2.circle(self.button_template, (10, 10), 8, 255, -1)
        cv2.circle(self.button_template, (10, 10), 8, 0, 2)
    
    def locate(self, frame_img) -> Read:
        """Find dealer button position."""
        if not VISION_AVAILABLE or frame_img is None or self.button_template is None:
            return Read(value=None, conf=0.0)
        
        try:
            # Convert to grayscale
            if len(frame_img.shape) == 3:
                gray = cv2.cvtColor(frame_img, cv2.COLOR_BGR2GRAY)
            else:
                gray = frame_img
            
            # Template matching
            result = cv2.matchTemplate(gray, self.button_template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            
            if max_val > 0.6:
                # Convert pixel position to seat number (simplified)
                x, y = max_loc
                seat = self.pixel_to_seat(x, y, gray.shape)
                return Read(value=seat, conf=max_val)
            else:
                return Read(value=None, conf=max_val)
                
        except Exception as e:
            return Read(value=None, conf=0.0)
    
    def pixel_to_seat(self, x: int, y: int, img_shape: Tuple[int, int]) -> int:
        """Convert pixel coordinates to seat number."""
        height, width = img_shape
        
        # Simple seat mapping (6-max table)
        if y < height * 0.3:  # Top
            if x < width * 0.5:
                return 1  # Top left
            else:
                return 2  # Top right
        elif y > height * 0.7:  # Bottom
            if x < width * 0.3:
                return 6  # Bottom left
            elif x > width * 0.7:
                return 5  # Bottom right
            else:
                return 0  # Hero position
        else:  # Middle
            if x < width * 0.2:
                return 4  # Middle left
            else:
                return 3  # Middle right

class VisionPipeline:
    """Coordinated vision processing pipeline."""
    
    def __init__(self, template_dir: str):
        self.card_detector = CardDetector(template_dir)
        self.text_ocr = TextOCR()
        self.dealer_detector = DealerDetector()
        
    def process_frame(self, frame, calibration: dict) -> dict:
        """Process complete frame and return all reads."""
        if not VISION_AVAILABLE:
            return {"error": "Vision not available"}
        
        try:
            img = frame.img
            reads = {
                "table_id": frame.table_id,
                "timestamp": frame.ts,
                "hole_cards": [],
                "board_cards": [],
                "pot_amount": None,
                "stacks": {},
                "dealer_seat": None
            }
            
            # Read hole cards
            for i, hole_roi in enumerate(calibration.get("hole_card_rois", [])):
                x, y, w, h = hole_roi
                if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                    roi = img[y:y+h, x:x+w]
                    card_read = self.card_detector.read_card(roi)
                    reads["hole_cards"].append({
                        "position": i,
                        "card": card_read.value,
                        "confidence": card_read.conf
                    })
            
            # Read board cards
            for i, board_roi in enumerate(calibration.get("board_card_rois", [])):
                x, y, w, h = board_roi
                if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                    roi = img[y:y+h, x:x+w]
                    card_read = self.card_detector.read_card(roi)
                    reads["board_cards"].append({
                        "position": i,
                        "card": card_read.value,
                        "confidence": card_read.conf
                    })
            
            # Read pot amount
            pot_roi = calibration.get("pot_roi")
            if pot_roi:
                x, y, w, h = pot_roi
                if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                    roi = img[y:y+h, x:x+w]
                    pot_read = self.text_ocr.read_amount(roi)
                    reads["pot_amount"] = {
                        "amount": pot_read.value,
                        "confidence": pot_read.conf
                    }
            
            # Read stack amounts
            for seat, stack_roi in calibration.get("stack_rois", {}).items():
                x, y, w, h = stack_roi
                if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                    roi = img[y:y+h, x:x+w]
                    stack_read = self.text_ocr.read_amount(roi)
                    reads["stacks"][seat] = {
                        "amount": stack_read.value,
                        "confidence": stack_read.conf
                    }
            
            # Detect dealer button
            dealer_read = self.dealer_detector.locate(img)
            reads["dealer_seat"] = {
                "seat": dealer_read.value,
                "confidence": dealer_read.conf
            }
            
            return reads
            
        except Exception as e:
            return {"error": str(e)}