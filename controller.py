import pyautogui
import ctypes

class MouseController:
    """
    Handles all mouse and keyboard interactions using pyautogui and ctypes.
    """
    def __init__(self):
        # FAILSAFE=False allows moving the mouse to corners without crashing the script
        pyautogui.FAILSAFE = False
        # PAUSE=0 makes actions instant (no delay between commands)
        pyautogui.PAUSE = 0
        self.screen_width, self.screen_height = pyautogui.size()
        
    def move_cursor(self, x, y):
        """
        Move mouse cursor to position (x, y).
        Uses ctypes for faster movement than pyautogui.
        """
        # Ensure coordinates are within screen bounds to prevent errors
        x = int(max(0, min(x, self.screen_width - 1)))
        y = int(max(0, min(y, self.screen_height - 1)))
        ctypes.windll.user32.SetCursorPos(x, y)
    
    def left_click(self):
        """Perform a left mouse click."""
        pyautogui.click(button='left')
    
    def scroll(self, amount):
        """
        Scroll the screen.
        :param amount: Positive for UP, Negative for DOWN.
        """
        pyautogui.scroll(amount)
        
    def volume_control(self, direction):
        """
        Adjust system volume.
        :param direction: 'up' or 'down'
        """
        if direction == 'up':
            pyautogui.press('volumeup')
        elif direction == 'down':
            pyautogui.press('volumedown')
            
    def presentation_control(self, action):
        """
        Control presentation slides (e.g., PowerPoint).
        :param action: 'next' (Right Arrow) or 'previous' (Left Arrow)
        """
        if action == 'next':
            pyautogui.press('right')
        elif action == 'previous':
            pyautogui.press('left')

    def get_screen_size(self):
        """Returns the screen width and height in pixels."""
        return self.screen_width, self.screen_height

    def trigger_shortcut(self, keys):
        """
        Trigger a keyboard shortcut.
        :param keys: String like 'ctrl+c' or 'alt+tab'
        """
        try:
            # Handle multiple keys like 'ctrl+c'
            key_list = keys.split('+')
            pyautogui.hotkey(*key_list)
        except Exception as e:
            print(f"Error triggering shortcut: {e}")

    def open_application(self, path):
        """
        Open an executable file or application.
        :param path: Absolute path to the executable.
        """
        import subprocess
        try:
            subprocess.Popen(path)
        except Exception as e:
            print(f"Error opening app: {e}")