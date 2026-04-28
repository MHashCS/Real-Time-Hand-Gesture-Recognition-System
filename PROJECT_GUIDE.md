# Hand Gesture Control - Ultimate Project Guide

Welcome to your **Hand Gesture Control** project! This guide is designed to be your "User Manual" for the code. It explains how everything works and, more importantly, **how to change it to fit your needs**.

---

## 1. Project Overview (The "Big Picture")
This project turns your webcam into a controller. It sees your hand, understands what you are doing, and tells your computer to react (like moving the mouse or changing volume).

### How it Works
1.  **See**: The Camera captures video.
2.  **Think**: The AI (`gesture_engine.py`) looks for a hand and counts fingers.
3.  **Act**: The Controller (`controller.py`) presses buttons or moves the mouse on your PC.

---

## 2. File Breakdown (What goes where?)

### 🖥️ `app.py` (The User Interface)
**What it is:** The window you see with buttons and the video feed.
**Key parts:**
*   **`__init__`**: Sets up the window size, title, and theme.
*   **`sidebar_frame`**: The left panel with all the switches.
*   **`toggle_camera`**: Turns the webcam on/off.
*   **`video_loop`**: The heartbeat of the app. It runs constantly, grabbing images and updating the screen.

### 🧠 `gesture_engine.py` (The Brain)
**What it is:** The logic center. It decides "This is a fist" or "This is a peace sign".
**Key parts:**
*   **`config`**: A list of settings you can easily change (Speed, Sensitivity).
*   **`process_frame`**: The main function. It looks at the fingers and decides which gesture is happening.
*   **`get_finger_status`**: A helper that simply returns `[1, 0, 0, 0, 0]` (Thumb is up, others are down).

### 🎮 `controller.py` (The Hands)
**What it is:** The worker. It talks to Windows.
**Key parts:**
*   **`move_cursor`**: Teleports the mouse pointer.
*   **`left_click`**: Clicks.
*   **`volume_control`**: Presses Volume Up/Down keys.

### 🛠️ `utils.py` (The Tools)
**What it is:** Math helper functions.
*   **`KalmanFilter`**: Makes the mouse movement smooth instead of shaky.

---

## 3. How to Modify (The Fun Part)

### 🔧 Scenario A: "The mouse moves too slow!"
1.  Open **`gesture_engine.py`**.
2.  Find the `self.config` section near the top.
3.  Look for `"smooth_factor"`.
    *   **Lower number (e.g., 2)** = Faster, more responsive, but might jitter.
    *   **Higher number (e.g., 10)** = Very smooth, but feels "heavy" or slow.
4.  Try changing it to `3` and see how it feels.

### 🎨 Scenario B: "I want to change the gesture colors"
1.  Open **`gesture_engine.py`**.
2.  Scroll down to `process_frame`.
3.  Look for lines like `color = (0, 255, 0)`.
    *   Colors are in **(Red, Green, Blue)** format, but OpenCV uses **(Blue, Green, Red)**.
    *   **Green**: `(0, 255, 0)`
    *   **Blue**: `(255, 0, 0)`
    *   **Red**: `(0, 0, 255)`
    *   **Yellow**: `(0, 255, 255)`
4.  Change the numbers to pick your favorite color for each mode.

### ➕ Scenario C: "I want to add a new gesture (e.g., Pinky Up)"
1.  Open **`gesture_engine.py`**.
2.  Go to the `process_frame` method.
3.  Find the `elif` blocks where we check gestures.
4.  Add a new block:
    ```python
    # Check if ONLY Pinky is up (Thumb, Index, Middle, Ring are 0)
    elif fingers == [0, 0, 0, 0, 1]:
        gesture_text = "Pinky Power!"
        color = (0, 0, 255) # Red
        # Do something cool here:
        print("Pinky is up!")
    ```

### 🖱️ Scenario D: "I want the 'Fist' to Minimize Windows instead of Scroll"
1.  Open **`controller.py`** and add a new function:
    ```python
    def minimize_all(self):
        pyautogui.hotkey('win', 'd') # Windows shortcut for "Show Desktop"
    ```
2.  Open **`gesture_engine.py`**.
3.  Find the **Fist** section (Gesture 5).
4.  Replace the action code with:
    ```python
    if self.click_cooldown == 0:
        self.controller.minimize_all()
        self.click_cooldown = 30 # Wait 30 frames so it doesn't spam
    ```

---

## 4. Common Issues & Fixes

*   **"The app crashes immediately!"**
    *   Check if your webcam is plugged in.
    *   Make sure no other app (Zoom, Teams) is using the camera.

*   **"It thinks I'm clicking when I'm not!"**
    *   Go to `gesture_engine.py` -> `self.config`.
    *   Decrease `"click_threshold"` (e.g., from 25 to 15). This means you have to pinch *tighter* to click.

*   **"The mouse is drifting!"**
    *   This is usually lighting. Ensure your hand is well-lit and the background isn't too cluttered.

---
**Enjoy building your AI Controller!** 🚀
