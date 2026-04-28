import cv2
import mediapipe as mp
import math
from collections import deque
from controller import MouseController
from utils import KalmanFilter, GeometryUtils

class GestureEngine:
    """
    The core engine that processes video frames to detect hands and recognize gestures.
    It uses MediaPipe for hand tracking and maps gestures to mouse/keyboard actions.
    """
    def __init__(self):
        # --- CONFIGURATION ---
        # You can tweak these values to adjust the feel of the controls
        self.config = {
            "camera_width": 1200,
            "camera_height": 600,
            "smooth_factor": 7,      # Higher = smoother but more lag
            "pinch_threshold": 50,   # Distance between thumb and index to trigger pinch
            "click_threshold": 25,   # Distance to trigger click
            "click_cooldown": 10,    # Frames to wait before next click
            "volume_cooldown": 4,    # Frames to wait before next volume change
            "swipe_cooldown": 15,    # Frames to wait before next swipe
            "scroll_speed": 2,       # Multiplier for scroll speed
            "swipe_threshold": 6,    # Angle change required to trigger swipe
            "volume_threshold": 4,   # Angle change required to trigger volume
        }

        # Initialize MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Initialize Controller & Kalman Filter
        self.controller = MouseController()
        self.kf = KalmanFilter(process_noise=0.01, measurement_noise=0.1)
        self.screen_width, self.screen_height = self.controller.get_screen_size()

        # Camera Setup
        self.cam_width = self.config["camera_width"]
        self.cam_height = self.config["camera_height"]

        # State Variables (Used to track gestures over time)
        self.prev_angle = None
        self.prev_hand_y = None
        
        # Cooldowns (Prevent spamming actions)
        self.click_cooldown = 0
        self.volume_cooldown = 0
        self.swipe_cooldown = 0
        
        # History Buffers (For smoothing and calculating averages)
        self.scroll_history = deque(maxlen=20)
        self.prev_scroll_angle = None
        
        self.volume_history = deque(maxlen=20)
        self.prev_volume_angle = None
        
        self.swipe_history = deque(maxlen=20)
        self.prev_swipe_angle = None
        
        # Settings (Toggles controlled by UI)
        self.settings = {
            "mouse": True,
            "volume": True,
            "swipe": True,
            "scroll": True,
            "smoothing": self.config["smooth_factor"],
            "sensitivity": 1.0
        }
        
        # Custom Actions
        self.custom_actions = {
            "open_palm": {"type": "none", "value": ""},
            "three_fingers": {"type": "none", "value": ""}
        }
        self.custom_cooldowns = {
            "open_palm": 0,
            "three_fingers": 0
        }

    def get_finger_status(self, lm_list):
        """
        Determines which fingers are open (1) or closed (0).
        Returns a list: [Thumb, Index, Middle, Ring, Pinky]
        """
        fingers = []
        
        # Thumb: Check if tip is to the right/left of the knuckle (depending on hand)
        # Note: This simple logic assumes right hand or mirrored left hand
        if lm_list[4][0] < lm_list[3][0]: 
            fingers.append(1) # Open
        else:
            fingers.append(0) # Closed
            
        # 4 Fingers: Check if tip is above the knuckle (lower Y value means higher on screen)
        # Tips IDs: 8, 12, 16, 20
        # Knuckle IDs: 6, 10, 14, 18 (Using -2 logic: 8-2=6, etc.)
        for id in [8, 12, 16, 20]:
            if lm_list[id][1] < lm_list[id - 2][1]:
                fingers.append(1) # Open
            else:
                fingers.append(0) # Closed
        return fingers

    def process_frame(self, frame):
        """
        Main loop to process each video frame.
        1. Detects hands.
        2. Identifies gestures.
        3. Executes actions.
        """
        # Flip frame horizontally for a mirror-like experience
        frame = cv2.flip(frame, 1)
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False
        results = self.hands.process(rgb_frame)
        rgb_frame.flags.writeable = True
        
        gesture_text = "Tracking..."
        color = (255, 0, 0) # Default Blue
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw landmarks on the frame
                self.mp_drawing.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                
                # Convert landmarks to pixel coordinates
                lm_list = []
                h, w, c = frame.shape
                self.cam_width, self.cam_height = w, h
                
                for id, lm in enumerate(hand_landmarks.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lm_list.append([cx, cy])
                
                # Get finger states (Open/Closed)
                fingers = self.get_finger_status(lm_list)
                
                # Key Landmark Points
                x1, y1 = lm_list[8]  # Index Finger Tip
                x2, y2 = lm_list[4]  # Thumb Tip
                
                # Calculate distance between Thumb and Index (for Pinch)
                length = GeometryUtils.calculate_distance(lm_list[8], lm_list[4])
                
                # --- GESTURE RECOGNITION LOGIC ---
                
                # 1. MOUSE CONTROL
                # Condition: Index finger open, others closed OR Pinching (Thumb+Index close)
                is_index_only = (fingers == [0, 1, 0, 0, 0])
                is_pinching = (length < self.config["pinch_threshold"] and fingers[1] == 1 and fingers[2] == 0)
                
                if self.settings["mouse"] and (is_index_only or is_pinching):
                    gesture_text = "Mouse"
                    color = (0, 255, 0) # Green
                    self._reset_other_gestures("mouse")
                    
                    # Map camera coordinates to screen coordinates
                    # frame_r reduces the active area to reach corners easily
                    frame_r = 50 
                    x3 = int(min(max((x1 - frame_r) / (self.cam_width - 2 * frame_r), 0), 1) * self.screen_width)
                    y3 = int(min(max((y1 - frame_r) / (self.cam_height - 2 * frame_r), 0), 1) * self.screen_height)
                    
                    # Smooth movement using Kalman Filter
                    self.kf.predict()
                    curr_x, curr_y = self.kf.update(x3, y3)
                    self.controller.move_cursor(int(curr_x), int(curr_y))
                    
                    # Click Action
                    if length < self.config["click_threshold"]:
                        if self.click_cooldown == 0:
                            self.controller.left_click()
                            self.click_cooldown = self.config["click_cooldown"]
                            # Visual feedback for click
                            cv2.circle(frame, ((x1+x2)//2, (y1+y2)//2), 15, (0, 255, 0), cv2.FILLED)

                # 2. VOLUME CONTROL (Open Palm + Rotation)
                # Condition: All 5 fingers open
                elif self.settings["volume"] and fingers == [1, 1, 1, 1, 1]:
                    gesture_text = "Volume"
                    color = (255, 0, 255) # Magenta
                    self._reset_other_gestures("volume")
                    
                    # Use Wrist (0) position to track rotation center
                    cx, cy = lm_list[0]
                    self.volume_history.append((cx, cy))
                    
                    if len(self.volume_history) >= 10:
                        self._process_rotation(self.volume_history, "volume")

                # 3. SWIPE CONTROL (Four Fingers + Rotation)
                # Condition: Thumb closed, 4 fingers open
                elif self.settings["swipe"] and fingers == [0, 1, 1, 1, 1]:
                    gesture_text = "Swipe"
                    color = (255, 255, 0) # Cyan/Yellowish
                    self._reset_other_gestures("swipe")
                    
                    cx, cy = lm_list[0]
                    self.swipe_history.append((cx, cy))
                    
                    if len(self.swipe_history) >= 10:
                        self._process_rotation(self.swipe_history, "swipe")

                # 4. SCROLL CONTROL (Peace Sign + Rotation)
                # Condition: Index and Middle open (Peace sign)
                elif self.settings["scroll"] and fingers == [0, 1, 1, 0, 0]:
                    gesture_text = "Scroll"
                    color = (0, 255, 255) # Yellow
                    self._reset_other_gestures("scroll")
                    
                    cx, cy = lm_list[0]
                    self.scroll_history.append((cx, cy))
                    
                    if len(self.scroll_history) >= 10:
                        self._process_rotation(self.scroll_history, "scroll")

                # 5. CUSTOM GESTURE: FIST
                # Condition: All fingers closed
                elif fingers == [0, 0, 0, 0, 0]:
                    gesture_text = "Fist (Custom)"
                    color = (255, 255, 255) # White
                    self._reset_other_gestures("custom")
                    self.execute_custom_action("open_palm") # Mapped to "open_palm" key internally
                
                # 6. CUSTOM GESTURE: THREE FINGERS
                # Condition: Index, Middle, Ring open
                elif fingers == [0, 1, 1, 1, 0]:
                    gesture_text = "Three Fingers"
                    color = (255, 165, 0) # Orange
                    self._reset_other_gestures("custom")
                    self.execute_custom_action("three_fingers")
                
                else:
                    # No recognized gesture
                    self._reset_other_gestures("none")

        # Update Cooldowns
        if self.click_cooldown > 0: self.click_cooldown -= 1
        if self.swipe_cooldown > 0: self.swipe_cooldown -= 1
        if self.volume_cooldown > 0: self.volume_cooldown -= 1
        
        for key in self.custom_cooldowns:
            if self.custom_cooldowns[key] > 0:
                self.custom_cooldowns[key] -= 1

        # Draw Status Text
        cv2.putText(frame, f"Mode: {gesture_text}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        return frame, gesture_text

    def _reset_other_gestures(self, active_gesture):
        """Helper to reset history/state of gestures not currently active."""
        if active_gesture != "mouse":
            self.prev_angle = None
            self.prev_hand_y = None
        
        if active_gesture != "volume":
            self.volume_history.clear()
            self.prev_volume_angle = None
            
        if active_gesture != "scroll":
            self.scroll_history.clear()
            self.prev_scroll_angle = None
            
        if active_gesture != "swipe":
            self.swipe_history.clear()
            self.prev_swipe_angle = None

    def _process_rotation(self, history, mode):
        """
        Calculates rotation angle from a history of points and triggers actions.
        Used for Volume, Swipe, and Scroll.
        """
        # Calculate centroid of the movement history
        avg_x = sum(p[0] for p in history) / len(history)
        avg_y = sum(p[1] for p in history) / len(history)
        
        # Get current position
        cx, cy = history[-1]
        
        # Calculate angle relative to centroid
        curr_angle = math.degrees(math.atan2(cy - avg_y, cx - avg_x))
        
        prev_angle_attr = f"prev_{mode}_angle"
        prev_angle = getattr(self, prev_angle_attr)
        
        if prev_angle is not None:
            delta = curr_angle - prev_angle
            # Handle angle wrapping (-180 to 180)
            if delta < -180: delta += 360
            elif delta > 180: delta -= 360
            
            threshold = self.config["swipe_threshold"] if mode == "swipe" else self.config["volume_threshold"]
            
            if abs(delta) > threshold:
                if mode == "volume":
                    if delta > 0: # Clockwise
                        if self.volume_cooldown == 0:
                            self.controller.volume_control('up')
                            self.volume_cooldown = self.config["volume_cooldown"]
                    else: # Counter-Clockwise
                        if self.volume_cooldown == 0:
                            self.controller.volume_control('down')
                            self.volume_cooldown = self.config["volume_cooldown"]
                            
                elif mode == "swipe":
                    if delta > 0: # Clockwise
                        if self.swipe_cooldown == 0:
                            self.controller.presentation_control('next')
                            self.swipe_cooldown = self.config["swipe_cooldown"]
                    else: # Counter-Clockwise
                        if self.swipe_cooldown == 0:
                            self.controller.presentation_control('previous')
                            self.swipe_cooldown = self.config["swipe_cooldown"]
                            
                elif mode == "scroll":
                    # Scroll speed proportional to rotation speed
                    scroll_amount = int(delta * self.config["scroll_speed"])
                    self.controller.scroll(-scroll_amount)
                    
        setattr(self, prev_angle_attr, curr_angle)

    def execute_custom_action(self, gesture_name):
        """Executes the action assigned to a custom gesture."""
        if self.custom_cooldowns.get(gesture_name, 0) > 0:
            return

        action_config = self.custom_actions.get(gesture_name)
        if not action_config:
            return

        action_type = action_config.get("type")
        value = action_config.get("value")

        if action_type == "shortcut" and value:
            self.controller.trigger_shortcut(value)
            self.custom_cooldowns[gesture_name] = 30 # ~0.5s
        elif action_type == "app" and value:
            self.controller.open_application(value)
            self.custom_cooldowns[gesture_name] = 60 # ~1s

    def set_custom_action(self, gesture_name, action_type, value):
        """Updates the action for a custom gesture."""
        self.custom_actions[gesture_name] = {"type": action_type, "value": value}

    def set_config(self, key, value):
        """Updates a setting (e.g., toggling mouse control)."""
        if key in self.settings:
            self.settings[key] = value
