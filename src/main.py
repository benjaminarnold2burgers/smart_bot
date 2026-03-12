import cv2
import numpy as np
import mss
import time
import subprocess
import os
import pygetwindow as gw
from directkeys import PressKey, ReleaseKey, DIK_X, DIK_Z, DIK_UP, DIK_DOWN, DIK_LEFT, DIK_RIGHT, DIK_RETURN, DIK_LSHIFT

# A bot to play Super Mario Bros. on an emulator.

EMULATOR_PATH = r"C:\Users\benja\OneDrive\Documents\Python\perfect_Bot\Mesen\Mesen.exe"
ROM_PATH = r"C:\Users\benja\OneDrive\Documents\Python\perfect_Bot\Mario Roms\Super Mario Bros. (PC10).nes"

# Default keyboard controls for Mesen using DirectInput Scan Codes
CONTROLS = {
    'A': DIK_X,      # Jump (mapped to 'x')
    'B': DIK_Z,      # Run/Fire (mapped to 'z')
    'UP': DIK_UP,
    'DOWN': DIK_DOWN,
    'LEFT': DIK_LEFT,
    'RIGHT': DIK_RIGHT,
    'START': DIK_RETURN, # Enter
    'SELECT': DIK_LSHIFT # Left Shift
}

def start_emulator():
    if not os.path.exists(EMULATOR_PATH):
        print(f"Error: Emulator not found at {EMULATOR_PATH}")
        return
    
    if not os.path.exists(ROM_PATH):
        print(f"Error: ROM not found at {ROM_PATH}")
        return

    print(f"Launching emulator with {ROM_PATH}...")
    subprocess.Popen([EMULATOR_PATH, ROM_PATH])

def get_emulator_window():
    try:
        windows = gw.getWindowsWithTitle('Mesen')
        if windows:
            return windows[0]
    except Exception as e:
        print(f"Error finding window: {e}")
    return None

def capture_screen(window):
    if not window:
        return None

    try:
        with mss.mss() as sct:
            monitor = {
                "top": window.top, 
                "left": window.left, 
                "width": window.width, 
                "height": window.height
            }
            
            sct_img = sct.grab(monitor)
            img = np.array(sct_img)
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            
            return img
    except Exception as e:
        return None

def press_key_duration(key, duration=0.1):
    PressKey(key)
    time.sleep(duration)
    ReleaseKey(key)

def detect_danger(frame):
    """
    Analyzes the frame to detect enemies or pits.
    Returns True if danger is detected.
    """
    target_width = 256
    target_height = 240
    small_frame = cv2.resize(frame, (target_width, target_height))
    
    # Sky color range
    lower_sky = np.array([240, 130, 80])
    upper_sky = np.array([255, 160, 110])
    
    # --- 1. Obstacle Detection (Enemies/Pipes) ---
    # Look ahead (x=105 to 140) and above ground (y=160 to 200) - WIDER BOX
    obs_x1, obs_y1 = 105, 160
    obs_x2, obs_y2 = 140, 200
    
    obs_roi = small_frame[obs_y1:obs_y2, obs_x1:obs_x2]
    obs_mask = cv2.inRange(obs_roi, lower_sky, upper_sky)
    
    # If pixels are NOT sky, it's an obstacle
    obs_non_sky = np.count_nonzero(obs_mask == 0)
    obs_ratio = obs_non_sky / (obs_roi.shape[0] * obs_roi.shape[1])
    is_obstacle = obs_ratio > 0.1

    # --- 2. Pit Detection ---
    # Look ahead at ground level (y=210 to 230)
    pit_x1, pit_y1 = 120, 210
    pit_x2, pit_y2 = 140, 230
    
    pit_roi = small_frame[pit_y1:pit_y2, pit_x1:pit_x2]
    pit_mask = cv2.inRange(pit_roi, lower_sky, upper_sky)
    
    # If pixels ARE sky (255), it's a pit!
    pit_sky = np.count_nonzero(pit_mask == 255)
    pit_ratio = pit_sky / (pit_roi.shape[0] * pit_roi.shape[1])
    is_pit = pit_ratio > 0.9 # If 90% is sky, it's a pit

    # --- Debug Drawing ---
    height, width = frame.shape[:2]
    scale_x = width / target_width
    scale_y = height / target_height
    
    # Draw Obstacle Box (Red if danger, Green if safe)
    obs_color = (0, 0, 255) if is_obstacle else (0, 255, 0)
    cv2.rectangle(frame, 
                 (int(obs_x1*scale_x), int(obs_y1*scale_y)), 
                 (int(obs_x2*scale_x), int(obs_y2*scale_y)), 
                 obs_color, 2)

    # Draw Pit Box (Yellow if danger, White if safe)
    pit_color = (0, 255, 255) if is_pit else (255, 255, 255)
    cv2.rectangle(frame, 
                 (int(pit_x1*scale_x), int(pit_y1*scale_y)), 
                 (int(pit_x2*scale_x), int(pit_y2*scale_y)), 
                 pit_color, 2)
    
    if is_obstacle:
        print("Obstacle detected!")
    if is_pit:
        print("Pit detected!")

    return is_obstacle or is_pit

def main():
    print("Starting Super Mario Bros. bot...")
    
    start_emulator()
    
    print("Waiting for emulator to load...")
    time.sleep(5)
    
    emulator_window = get_emulator_window()
    if emulator_window:
        print(f"Found emulator window: {emulator_window.title}")
        try:
            emulator_window.activate()
        except:
            pass
    else:
        print("Emulator window not found!")
        return

    print("Pressing Start...")
    try:
        emulator_window.activate()
        time.sleep(0.5)
    except:
        pass
    press_key_duration(CONTROLS['START'], duration=0.2)
    
    print("Waiting for game to start...")
    time.sleep(3)

    print("Holding Right and Sprint...")
    
    jump_start_time = 0
    is_jumping = False
    JUMP_DURATION = 0.5 # Increased slightly for wider pits

    try:
        while True:
            # Ensure window is active
            try:
                active_window = gw.getActiveWindow()
                if active_window and active_window.title != emulator_window.title:
                    emulator_window.activate()
                    time.sleep(0.1)
            except Exception as e:
                pass

            # Hold down run and sprint
            PressKey(CONTROLS['RIGHT'])
            PressKey(CONTROLS['B'])

            frame = capture_screen(emulator_window)
            
            if frame is None:
                print("Lost window, searching...")
                emulator_window = get_emulator_window()
                if emulator_window:
                    continue
                else:
                    time.sleep(1)
                    continue

            is_danger = detect_danger(frame)
            cv2.imshow('Bot View', frame)
            
            current_time = time.time()
            
            if is_jumping:
                if current_time - jump_start_time > JUMP_DURATION:
                    print("Ending Jump")
                    ReleaseKey(CONTROLS['A'])
                    is_jumping = False
            else:
                if is_danger:
                    print("Jumping!")
                    PressKey(CONTROLS['A'])
                    jump_start_time = current_time
                    is_jumping = True

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    except KeyboardInterrupt:
        pass
    finally:
        print("Releasing keys...")
        ReleaseKey(CONTROLS['RIGHT'])
        ReleaseKey(CONTROLS['B'])
        ReleaseKey(CONTROLS['A'])
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
