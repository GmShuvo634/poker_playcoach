#!/usr/bin/env python3
import json
import time
from pathlib import Path

try:
    import cv2
    import numpy as np
    import mss
    VISION_AVAILABLE = True
except ImportError:
    cv2 = None
    np = None
    mss = None
    VISION_AVAILABLE = False

def test_screen_capture():
    print("🔍 Testing Screen Capture...")
    
    if not VISION_AVAILABLE or cv2 is None or np is None or mss is None:
        print("❌ Computer vision libraries not available")
        return False
    
    calibration_file = Path("calibration/pokerstars_table.json")
    if not calibration_file.exists():
        print("❌ No calibration found! Run simple_calibrate.py first")
        return False
    
    with open(calibration_file, 'r') as f:
        calibration = json.load(f)
    
    print("✅ Calibration loaded")
    
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            print(f"📺 Screen size: {monitor['width']}x{monitor['height']}")
            
            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            
            print(f"📸 Screenshot captured: {img.shape}")
            
            debug_path = "debug_screenshot.png"
            cv2.imwrite(debug_path, img)
            print(f"💾 Debug screenshot saved: {debug_path}")
            
            hero_regions = calibration["regions"]["hero_cards"]
            print(f"🃏 Testing {len(hero_regions)} card regions...")
            
            for i, region in enumerate(hero_regions):
                x, y, w, h = region
                print(f"   Card {i+1}: x={x}, y={y}, w={w}, h={h}")
                
                if x + w <= img.shape[1] and y + h <= img.shape[0]:
                    card_area = img[y:y+h, x:x+w]
                    
                    card_path = f"debug_card_{i+1}.png"
                    cv2.imwrite(card_path, card_area)
                    print(f"   💾 Card region saved: {card_path}")
                    
                    gray = cv2.cvtColor(card_area, cv2.COLOR_BGR2GRAY)
                    # Convert OpenCV matrix to numpy array and calculate mean brightness
                    gray_array = np.asarray(gray, dtype=np.float32)
                    avg_brightness = float(np.mean(gray_array))
                    
                    print(f"   📊 Average brightness: {avg_brightness:.1f}")
                    
                    if avg_brightness > 200:
                        print(f"   ✅ Card {i+1}: Bright region (possible card)")
                    elif avg_brightness > 100:
                        print(f"   ⚠️  Card {i+1}: Medium brightness")
                    else:
                        print(f"   ❌ Card {i+1}: Dark region (no card)")
                else:
                    print(f"   ❌ Card {i+1}: Region outside screen bounds!")
            
            pot_region = calibration["regions"]["pot_area"]
            x, y, w, h = pot_region
            print(f"💰 Testing pot region: x={x}, y={y}, w={w}, h={h}")
            
            if x + w <= img.shape[1] and y + h <= img.shape[0]:
                pot_area = img[y:y+h, x:x+w]
                pot_path = "debug_pot.png"
                cv2.imwrite(pot_path, pot_area)
                print(f"💾 Pot region saved: {pot_path}")
            else:
                print("❌ Pot region outside screen bounds!")
            
            print("\n🎯 RESULTS:")
            print("1. Open the debug images to see what the system is capturing")
            print("2. debug_screenshot.png shows your full screen")
            print("3. debug_card_1.png and debug_card_2.png show the card regions")
            print("4. debug_pot.png shows the pot region")
            print("5. If these don't show your poker table, recalibrate with simple_calibrate.py")
            
            return True
            
    except Exception as e:
        print(f"❌ Screen capture failed: {e}")
        return False

def main():
    print("🔬 SCREEN CAPTURE TEST")
    print("=" * 30)
    
    print("📋 Prerequisites:")
    print("✅ Terminal has screen recording permission")
    print("✅ PokerStars should be open and visible")
    print("")
    
    if test_screen_capture():
        print("\n✅ Screen capture test completed!")
        print("💡 Check the debug images to see what's being captured")
    else:
        print("\n❌ Screen capture test failed!")
        print("💡 Make sure Terminal has screen recording permission")

if __name__ == "__main__":
    main()
