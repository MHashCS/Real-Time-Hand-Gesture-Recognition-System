import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
from gesture_engine import GestureEngine
import threading
import time

class GestureApp(ctk.CTk):
    """
    The main GUI application for the Hand Gesture Control Center.
    It handles the window, buttons, settings, and the video feed display.
    """
    def __init__(self):
        super().__init__()

        # --- WINDOW SETUP ---
        self.title("Hand Gesture Control Center")
        self.geometry("1100x700")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # --- ENGINE INITIALIZATION ---
        # The engine handles all the computer vision and logic
        self.engine = GestureEngine()
        self.cap = None # Camera object
        self.is_running = False
        self.is_loading = False

        # --- LAYOUT CONFIGURATION ---
        # Column 0: Sidebar (Controls)
        # Column 1: Main Area (Video Feed)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR (CONTROLS) ---
        self.sidebar_frame = ctk.CTkScrollableFrame(self, width=250, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Gesture Control", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Toggles for different gesture modes
        self.switch_mouse = ctk.CTkSwitch(self.sidebar_frame, text="Mouse Control", command=self.update_settings)
        self.switch_mouse.grid(row=1, column=0, padx=20, pady=10, sticky="w")
        self.switch_mouse.select()

        self.switch_volume = ctk.CTkSwitch(self.sidebar_frame, text="Volume Control", command=self.update_settings)
        self.switch_volume.grid(row=2, column=0, padx=20, pady=10, sticky="w")
        self.switch_volume.select()

        self.switch_swipe = ctk.CTkSwitch(self.sidebar_frame, text="Swipe Control", command=self.update_settings)
        self.switch_swipe.grid(row=3, column=0, padx=20, pady=10, sticky="w")
        self.switch_swipe.select()

        self.switch_scroll = ctk.CTkSwitch(self.sidebar_frame, text="Scroll Control", command=self.update_settings)
        self.switch_scroll.grid(row=4, column=0, padx=20, pady=10, sticky="w")
        self.switch_scroll.select()

        # Separator Line
        self.separator = ctk.CTkProgressBar(self.sidebar_frame, height=2)
        self.separator.grid(row=5, column=0, padx=20, pady=20, sticky="ew")
        self.separator.set(1)

        # Status & Buttons
        self.status_label = ctk.CTkLabel(self.sidebar_frame, text="Status: Stopped", text_color="red")
        self.status_label.grid(row=6, column=0, padx=20, pady=10)

        self.btn_start = ctk.CTkButton(self.sidebar_frame, text="Start Camera", command=self.toggle_camera_thread, fg_color="green")
        self.btn_start.grid(row=7, column=0, padx=20, pady=10)

        self.btn_guide = ctk.CTkButton(self.sidebar_frame, text="User Guide", command=self.open_guide, fg_color="gray")
        self.btn_guide.grid(row=8, column=0, padx=20, pady=10)

        # --- CUSTOM GESTURES SECTION ---
        self.custom_frame = ctk.CTkScrollableFrame(self.sidebar_frame, fg_color="transparent", height=200)
        self.custom_frame.grid(row=9, column=0, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(self.custom_frame, text="Custom Gestures", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        
        # Fist Gesture Configuration
        ctk.CTkLabel(self.custom_frame, text="Fist (0 Fingers):").pack(anchor="w")
        self.palm_action = ctk.CTkOptionMenu(self.custom_frame, values=["None", "Shortcut", "Open App"], command=self.update_custom_ui)
        self.palm_action.pack(fill="x", pady=2)
        
        self.palm_frame = ctk.CTkFrame(self.custom_frame, fg_color="transparent")
        self.palm_frame.pack(fill="x", pady=2)
        
        self.palm_entry = ctk.CTkEntry(self.palm_frame, placeholder_text="Value")
        self.palm_entry.pack(side="left", fill="x", expand=True)
        # Bind events to capture key presses for shortcuts
        self.palm_entry.bind("<FocusIn>", lambda e: self.start_recording(self.palm_entry, self.palm_action))
        self.palm_entry.bind("<Key>", lambda e: self.record_key(e, self.palm_entry))
        
        self.palm_browse = ctk.CTkButton(self.palm_frame, text="...", width=30, command=lambda: self.browse_file(self.palm_entry))
        
        # Three Fingers Gesture Configuration
        ctk.CTkLabel(self.custom_frame, text="3 Fingers (Index-Ring):").pack(anchor="w", pady=(10,0))
        self.three_action = ctk.CTkOptionMenu(self.custom_frame, values=["None", "Shortcut", "Open App"], command=self.update_custom_ui)
        self.three_action.pack(fill="x", pady=2)
        
        self.three_frame = ctk.CTkFrame(self.custom_frame, fg_color="transparent")
        self.three_frame.pack(fill="x", pady=2)
        
        self.three_entry = ctk.CTkEntry(self.three_frame, placeholder_text="Value")
        self.three_entry.pack(side="left", fill="x", expand=True)
        self.three_entry.bind("<FocusIn>", lambda e: self.start_recording(self.three_entry, self.three_action))
        self.three_entry.bind("<Key>", lambda e: self.record_key(e, self.three_entry))
        
        self.three_browse = ctk.CTkButton(self.three_frame, text="...", width=30, command=lambda: self.browse_file(self.three_entry))
        
        self.btn_save_custom = ctk.CTkButton(self.custom_frame, text="Save Actions", command=self.save_custom_actions, fg_color="#555555")
        self.btn_save_custom.pack(pady=10)

        # Initialize Custom UI state (hide/show fields based on selection)
        self.update_custom_ui()

        # --- MAIN AREA (VIDEO FEED) ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=5, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        self.video_label = ctk.CTkLabel(self.main_frame, text="")
        self.video_label.pack(expand=True, fill="both")

        self.loading_label = ctk.CTkLabel(self.main_frame, text="Loading...", font=ctk.CTkFont(size=24))
        
        # Open Guide on Startup
        self.after(500, self.open_guide)
        
        # --- GESTURE OVERLAY (TRANSPARENT WINDOW) ---
        # This window floats on top to show which gesture is currently active
        self.overlay = ctk.CTkToplevel(self)
        self.overlay.title("Overlay")
        self.overlay.geometry("400x100+50+50")
        self.overlay.overrideredirect(True) # Remove title bar
        self.overlay.attributes("-topmost", True)
        self.overlay.attributes("-transparentcolor", "black") # Make black transparent
        self.overlay.config(bg="black")
        
        self.overlay_label = ctk.CTkLabel(self.overlay, text="", font=("Arial", 30, "bold"), text_color="cyan", bg_color="black")
        self.overlay_label.pack(expand=True, fill="both")
        self.overlay.withdraw() # Hide initially

    def update_custom_ui(self, _=None):
        """Updates the visibility of input fields based on the selected action type."""
        # Palm UI Logic
        if self.palm_action.get() == "Open App":
            self.palm_browse.pack(side="right", padx=(5,0))
            self.palm_entry.configure(state="normal")
        elif self.palm_action.get() == "Shortcut":
            self.palm_browse.pack_forget()
            self.palm_entry.configure(state="normal")
        else:
            self.palm_browse.pack_forget()
            self.palm_entry.configure(state="disabled")

        # Three Fingers UI Logic
        if self.three_action.get() == "Open App":
            self.three_browse.pack(side="right", padx=(5,0))
            self.three_entry.configure(state="normal")
        elif self.three_action.get() == "Shortcut":
            self.three_browse.pack_forget()
            self.three_entry.configure(state="normal")
        else:
            self.three_browse.pack_forget()
            self.three_entry.configure(state="disabled")

    def browse_file(self, entry_widget):
        """Opens a file dialog to select an executable."""
        file_path = ctk.filedialog.askopenfilename(filetypes=[("Executables", "*.exe"), ("All Files", "*.*")])
        if file_path:
            entry_widget.delete(0, "end")
            entry_widget.insert(0, file_path)

    def start_recording(self, entry_widget, action_widget):
        """Prepares the entry field to record a keyboard shortcut."""
        if action_widget.get() == "Shortcut":
            entry_widget.delete(0, "end")
            entry_widget.configure(placeholder_text="Press keys...")

    def record_key(self, event, entry_widget):
        """Captures key presses and formats them as a shortcut string (e.g., 'ctrl+c')."""
        # Check if the corresponding action is set to Shortcut
        is_shortcut = False
        if entry_widget == self.palm_entry and self.palm_action.get() == "Shortcut": is_shortcut = True
        if entry_widget == self.three_entry and self.three_action.get() == "Shortcut": is_shortcut = True
        
        if not is_shortcut: return

        keys = []
        # Check modifiers
        if event.state & 0x0004: keys.append("ctrl") # Control
        if event.state & 0x0001: keys.append("shift") # Shift
        if event.state & 0x20000: keys.append("alt") # Alt
        
        # Add the main key if it's not a modifier itself
        if event.keysym.lower() not in ["control_l", "control_r", "shift_l", "shift_r", "alt_l", "alt_r"]:
            keys.append(event.keysym.lower())
        
        shortcut_text = "+".join(keys)
        
        if shortcut_text:
            entry_widget.delete(0, "end")
            entry_widget.insert(0, shortcut_text)
            return "break" # Stop the event from propagating

    def save_custom_actions(self):
        """Saves the configured custom actions to the engine."""
        # Open Palm / Fist
        p_type = self.palm_action.get().lower().replace(" ", "")
        p_val = self.palm_entry.get()
        if p_type == "none": p_type = "none"
        elif p_type == "openapp": p_type = "app"
        
        self.engine.set_custom_action("open_palm", p_type, p_val)
        
        # Three Fingers
        t_type = self.three_action.get().lower().replace(" ", "")
        t_val = self.three_entry.get()
        if t_type == "none": t_type = "none"
        elif t_type == "openapp": t_type = "app"
        
        self.engine.set_custom_action("three_fingers", t_type, t_val)
        
        print(f"Saved: Palm={p_type}:{p_val}, 3Fingers={t_type}:{t_val}")

    def update_settings(self):
        """Updates the engine settings based on the toggle switches."""
        self.engine.set_config("mouse", self.switch_mouse.get())
        self.engine.set_config("volume", self.switch_volume.get())
        self.engine.set_config("swipe", self.switch_swipe.get())
        self.engine.set_config("scroll", self.switch_scroll.get())

    def open_guide(self):
        """Opens a popup window with the user manual."""
        guide_window = ctk.CTkToplevel(self)
        guide_window.title("User Manual")
        guide_window.geometry("400x500")
        guide_window.attributes("-topmost", True)
        
        ctk.CTkLabel(guide_window, text="Gesture Guide", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        guide_text = (
            "1. Mouse Control:\n"
            "   - Index Finger Only: Move Cursor\n"
            "   - Pinch (Thumb+Index): Click\n\n"
            "2. Volume Control:\n"
            "   - Show Palm: Move Clockwise for Volume Up\n"
            "   - Show Palm: Move Anticlockwise for Volume Down\n\n"
            "3. Swipe Control:\n"
            "   - Show 4 Fingers: Move Clockwise for Swipe Right\n"
            "   - Show 4 Fingers: Move Anticlockwise for Swipe Left\n\n"
            "4. Scroll Control:\n"
            "   - Show two Fingers: Move Clockwise for Scroll Up\n"
            "   - Show two Fingers: Move Anticlockwise for Scroll Down\n\n"
            "5. Stop:\n"
            "   - Use the 'Stop Camera' button."
        )
        
        ctk.CTkLabel(guide_window, text=guide_text, justify="left", padx=20).pack(pady=10, fill="both", expand=True)
        ctk.CTkButton(guide_window, text="Got it!", command=guide_window.destroy).pack(pady=20)

    def toggle_camera_thread(self):
        """Starts the camera in a separate thread to prevent freezing the UI."""
        if self.is_loading: return
        threading.Thread(target=self.toggle_camera, daemon=True).start()

    def toggle_camera(self):
        """Handles the logic for starting and stopping the camera."""
        self.is_loading = True
        self.btn_start.configure(state="disabled")
        
        # Show Loading
        self.video_label.pack_forget()
        self.loading_label.pack(expand=True)
        
        if not self.is_running:
            # STARTING
            self.cap = cv2.VideoCapture(0)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Check if camera opened successfully
            if self.cap.isOpened():
                self.is_running = True
                self.btn_start.configure(text="Stop Camera", fg_color="red")
                self.status_label.configure(text="Status: Running", text_color="green")
                
                # Hide Loading, Show Video
                self.loading_label.pack_forget()
                self.video_label.pack(expand=True, fill="both")
                
                # Show Overlay
                self.overlay.deiconify()
                
                # Start the video loop in a thread
                threading.Thread(target=self.video_loop, daemon=True).start()
            else:
                self.status_label.configure(text="Error: No Camera", text_color="orange")
                self.loading_label.pack_forget()
                self.video_label.pack(expand=True, fill="both")
        else:
            # STOPPING
            self.is_running = False
            time.sleep(0.5) # Give loop time to exit
            if self.cap:
                self.cap.release()
            
            self.btn_start.configure(text="Start Camera", fg_color="green")
            self.status_label.configure(text="Status: Stopped", text_color="red")
            
            # Hide Loading, Show Video Placeholder (Black Screen)
            self.loading_label.pack_forget()
            
            # Create black placeholder
            black_frame = Image.new('RGB', (640, 480), (0, 0, 0))
            black_imgtk = ctk.CTkImage(light_image=black_frame, dark_image=black_frame, size=(640, 480))
            
            self.video_label.configure(image=black_imgtk)
            self.video_label.image = black_imgtk # Keep reference
            self.video_label.pack(expand=True, fill="both")
            
            # Hide Overlay
            self.overlay.withdraw()

        self.btn_start.configure(state="normal")
        self.is_loading = False

    def video_loop(self):
        """
        Continuously captures frames from the camera, processes them, 
        and updates the GUI.
        """
        while self.is_running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                # Process frame with the engine
                frame, gesture_text = self.engine.process_frame(frame)
                
                # Convert to format compatible with tkinter
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                imgtk = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
                
                # Update GUI safely
                # Note: In complex apps, use after() for thread safety, 
                # but direct update often works for simple image swapping.
                self.video_label.configure(image=imgtk) 
                self.video_label.image = imgtk
                
                # Update Overlay
                self.overlay_label.configure(text=gesture_text)
            else:
                break

    def on_closing(self):
        """Cleanup when closing the window."""
        self.is_running = False
        if self.cap:
            self.cap.release()
        self.destroy()

if __name__ == "__main__":
    app = GestureApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
