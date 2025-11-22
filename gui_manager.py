"""
GUI Manager Module  
Handles all Tkinter UI components, visualization, and charts
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import cv2
from collections import deque
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class GUIManager:
    """Manages the Tkinter dashboard UI"""
    
    def __init__(self, root):
        """Initialize GUI components"""
        self.root = root
        self.root.title("Gesture Automation Dashboard")
        self.root.geometry("1400x800")
        self.root.configure(bg='#1e1e1e')
        
        # State for hardware visualization
        self.led_status = False
        self.matrix_pattern = ""
        self.oled_text = "READY"
        
        # Analytics data
        self.ear_history = deque(maxlen=50)
        self.gesture_history = deque(maxlen=100)
        
        # Create GUI layout
        self.create_gui()
        
        # Draw initial hardware states
        self.draw_bulb(glowing=False)
        self.draw_matrix(pattern="")
        self.draw_oled(text="READY")
    
    def create_gui(self):
        """Build the main GUI layout"""
        # Main container
        main_container = tk.Frame(self.root, bg='#1e1e1e')
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # LEFT PANEL - Video Feed
        left_panel = tk.Frame(main_container, bg='#2d2d2d', relief=tk.RAISED, bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        video_label = tk.Label(left_panel, text="📹 LIVE CAMERA FEED", 
                              bg='#2d2d2d', fg='#00ff00', font=('Arial', 14, 'bold'))
        video_label.pack(pady=10)
        
        self.video_canvas = tk.Canvas(left_panel, width=640, height=480, bg='#000000')
        self.video_canvas.pack(padx=10, pady=10)
        
        # Status overlay
        self.status_label = tk.Label(left_panel, text="System: INITIALIZING", 
                                     bg='#2d2d2d', fg='#ffff00', font=('Courier', 12, 'bold'))
        self.status_label.pack(pady=5)
        
        # RIGHT PANEL - Analytics & Hardware
        right_panel = tk.Frame(main_container, bg='#2d2d2d', relief=tk.RAISED, bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Hardware Simulation Container
        hardware_container = tk.Frame(right_panel, bg='#2d2d2d')
        hardware_container.pack(fill=tk.X, padx=10, pady=10)
        
        hardware_title = tk.Label(hardware_container, text="🔧 HARDWARE SIMULATION", 
                                 bg='#2d2d2d', fg='#00ff00', font=('Arial', 12, 'bold'))
        hardware_title.pack(pady=(0, 10))
        
        # Create 3-column grid for devices
        devices_frame = tk.Frame(hardware_container, bg='#2d2d2d')
        devices_frame.pack(fill=tk.X)
        
        # Device 1: LED Bulb
        led_frame = tk.Frame(devices_frame, bg='#1e1e1e', relief=tk.RAISED, bd=2)
        led_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        
        led_label = tk.Label(led_frame, text="💡 LED", bg='#1e1e1e', fg='#ffff00', 
                            font=('Arial', 10, 'bold'))
        led_label.pack(pady=5)
        
        self.bulb_canvas = tk.Canvas(led_frame, width=150, height=150, bg='#1e1e1e', highlightthickness=0)
        self.bulb_canvas.pack(pady=5)
        
        # Device 2: LED Matrix (8x32)
        matrix_frame = tk.Frame(devices_frame, bg='#1e1e1e', relief=tk.RAISED, bd=2)
        matrix_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        
        matrix_label = tk.Label(matrix_frame, text="🟦 MATRIX", bg='#1e1e1e', fg='#00aaff', 
                               font=('Arial', 10, 'bold'))
        matrix_label.pack(pady=5)
        
        self.matrix_canvas = tk.Canvas(matrix_frame, width=150, height=150, bg='#000000', highlightthickness=0)
        self.matrix_canvas.pack(pady=5)
        
        # Device 3: OLED Display
        oled_frame = tk.Frame(devices_frame, bg='#1e1e1e', relief=tk.RAISED, bd=2)
        oled_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        
        oled_label = tk.Label(oled_frame, text="📟 OLED", bg='#1e1e1e', fg='#00ff00', 
                             font=('Arial', 10, 'bold'))
        oled_label.pack(pady=5)
        
        self.oled_canvas = tk.Canvas(oled_frame, width=150, height=150, bg='#000000', highlightthickness=0)
        self.oled_canvas.pack(pady=5)
        
        # Metrics display
        metrics_frame = tk.Frame(right_panel, bg='#2d2d2d')
        metrics_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.metrics_label = tk.Label(metrics_frame, 
                                      text="Blinks: 0 | Last: None | EAR: 0.25",
                                      bg='#2d2d2d', fg='#ffffff', font=('Courier', 10))
        self.metrics_label.pack()
        
        # Charts container
        charts_frame = tk.Frame(right_panel, bg='#2d2d2d')
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # EAR Confidence Chart
        self.fig1 = Figure(figsize=(3, 2), facecolor='#2d2d2d')
        self.ax1 = self.fig1.add_subplot(111, facecolor='#1e1e1e')
        self.ax1.set_title('EAR Confidence', color='#00ff00', fontsize=10)
        self.ax1.set_ylim(0, 0.4)
        self.ax1.tick_params(colors='#ffffff', labelsize=8)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, charts_frame)
        self.canvas1.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Gestures Timeline Chart
        self.fig2 = Figure(figsize=(3, 2), facecolor='#2d2d2d')
        self.ax2 = self.fig2.add_subplot(111, facecolor='#1e1e1e')
        self.ax2.set_title('Gesture Activity', color='#00ff00', fontsize=10)
        self.ax2.set_xlabel('Time (s)', color='#ffffff', fontsize=8)
        self.ax2.tick_params(colors='#ffffff', labelsize=8)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, charts_frame)
        self.canvas2.get_tk_widget().pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)
    
    # HARDWARE VISUALIZATION
    
    def draw_bulb(self, glowing=False):
        """Draw LED bulb visualization"""
        self.bulb_canvas.delete("all")
        center_x, center_y = 75, 75
        radius = 40
        
        if glowing:
            # Glow effect
            for i in range(5, 0, -1):
                r = radius + (i * 8)
                self.bulb_canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    fill='', outline='#ffff00', width=2
                )
            # Bright center
            self.bulb_canvas.create_oval(
                center_x - radius, center_y - radius,
                center_x + radius, center_y + radius,
                fill='#ffff00', outline='#ffaa00', width=3
            )
        else:
            # Grey outline (OFF)
            self.bulb_canvas.create_oval(
                center_x - radius, center_y - radius,
                center_x + radius, center_y + radius,
                fill='', outline='#666666', width=3
            )
    
    def draw_matrix(self, pattern=""):
        """Draw 8x32 LED Matrix visualization"""
        self.matrix_canvas.delete("all")
        
        led_size = 4
        gap = 1
        
        if pattern:
            # Display pattern
            for col in range(min(len(pattern), 32)):
                if pattern[col] == '1':
                    # Draw vertical bar (8 LEDs)
                    for row in range(8):
                        x = col * (led_size + gap) + 10
                        y = row * (led_size + gap) + 20
                        self.matrix_canvas.create_rectangle(
                            x, y, x + led_size, y + led_size,
                            fill='#ff8800', outline='#ff8800'
                        )
        else:
            # Draw empty grid
            for col in range(32):
                for row in range(8):
                    x = col * (led_size + gap) + 10
                    y = row * (led_size + gap) + 20
                    self.matrix_canvas.create_rectangle(
                        x, y, x + led_size, y + led_size,
                        fill='', outline='#333333'
                    )
    
    def draw_oled(self, text="READY"):
        """Draw OLED display visualization"""
        self.oled_canvas.delete("all")
        
        # OLED screen background
        self.oled_canvas.create_rectangle(
            10, 30, 140, 120,
            fill='#001a33', outline='#0066cc', width=2
        )
        
        # Display text
        self.oled_canvas.create_text(
            75, 75,
            text=text,
            fill='#00ffff',
            font=('Courier', 10, 'bold')
        )
    
    # UPDATE METHODS
    
    def update_hardware_states(self, led_on, matrix_pattern, oled_text):
        """Update all hardware visualizations"""
        self.led_status = led_on
        self.matrix_pattern = matrix_pattern
        self.oled_text = oled_text
        
        self.draw_bulb(glowing=led_on)
        self.draw_matrix(pattern=matrix_pattern)
        self.draw_oled(text=oled_text)
    
    def update_video_frame(self, frame, gesture_data=None, stats=None):
        """Update video canvas with new frame and HUD"""
        if frame is None:
            return
        
        # Draw HUD if data is available
        if gesture_data and stats:
            frame = self._draw_hud(frame, gesture_data, stats)
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb_frame)
        img = img.resize((640, 480))
        photo = ImageTk.PhotoImage(image=img)
        
        self.video_canvas.create_image(0, 0, anchor=tk.NW, image=photo)
        self.video_canvas.image = photo  # Keep reference
    
    def _draw_hud(self, frame, data, stats):
        """Draw Heads-Up Display (overlays) on frame"""
        # Unpack data
        head_yaw = data.get('head_yaw', 0)
        ear = data.get('ear', 0)
        last_gesture = stats.get('last_gesture', 'None')
        blinks = stats.get('total_blinks', 0)
        connected = stats.get('system_connected', False)
        waiting_for_shutdown = data.get('waiting_for_shutdown', False)
        shutdown_countdown = data.get('shutdown_countdown', 0)
        
        # 1. Draw eye landmarks
        if 'left_eye_coords' in data and 'right_eye_coords' in data:
            for coord in data['left_eye_coords'] + data['right_eye_coords']:
                cv2.circle(frame, (int(coord[0]), int(coord[1])), 2, (0, 255, 0), -1)
        
        # 2. Display Info
        # Top Left Stats
        cv2.putText(frame, f"Blinks: {blinks} | Yaw: {head_yaw:.1f} deg", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Gesture: {last_gesture}", 
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.putText(frame, f"EAR: {ear:.3f}", 
                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Connection Status with Countdown
        if waiting_for_shutdown and shutdown_countdown > 0:
            # BIG RED COUNTDOWN in center of screen
            h, w, _ = frame.shape
            countdown_text = f"{int(shutdown_countdown)}"
            text_size = cv2.getTextSize(countdown_text, cv2.FONT_HERSHEY_SIMPLEX, 8, 15)[0]
            text_x = (w - text_size[0]) // 2
            text_y = (h + text_size[1]) // 2
            
            # Draw red background rectangle
            padding = 50
            cv2.rectangle(frame, 
                         (text_x - padding, text_y - text_size[1] - padding),
                         (text_x + text_size[0] + padding, text_y + padding),
                         (0, 0, 200), -1)
            
            # Draw countdown number (BIG and BOLD via thickness)
            cv2.putText(frame, countdown_text, 
                       (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 8, (0, 0, 255), 15)
            
            # Warning text above countdown
            warning_text = "STARE TO CANCEL OR BLINK TO EXIT"
            warning_size = cv2.getTextSize(warning_text, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 3)[0]
            warning_x = (w - warning_size[0]) // 2
            cv2.putText(frame, warning_text,
                       (warning_x, text_y - text_size[1] - 80), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
            
            status_text = f"SHUTDOWN MODE: {int(shutdown_countdown)}s"
            status_color = (0, 0, 255)
        else:
            status_text = "ARMED" if connected else "WAITING"
            status_color = (0, 255, 0) if connected else (0, 0, 255)
        
        cv2.putText(frame, f"Status: {status_text}", 
                   (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        # 3. Head Turn Indicators
        if head_yaw < -20: # Threshold hardcoded for visual, or pass from config
            cv2.putText(frame, "<< LEFT TURN", 
                       (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
        elif head_yaw > 20:
            cv2.putText(frame, "RIGHT TURN >>", 
                       (frame.shape[1] - 200, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
        
        # 4. Idle Timer
        if connected and data.get('type') != "SHUTDOWN_WARNING":
            time_since_blink = data.get('time_since_blink', 0)
            timer_color = (0, 255, 0)
            if time_since_blink > 4.0: timer_color = (0, 165, 255) # Orange
            if time_since_blink > 6.0: timer_color = (0, 0, 255)   # Red
            
            timer_text = f"IDLE: {time_since_blink:.1f}s / 8.0s"
            cv2.putText(frame, timer_text, 
                       (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.7, timer_color, 2)
            
        # 5. Shutdown Warning Overlay
        if data.get('waiting_for_shutdown', False):
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 200), -1)
            frame = cv2.addWeighted(frame, 0.5, overlay, 0.5, 0)
            
            warning_text = "BLINK NOW TO SHUTDOWN!"
            text_size = cv2.getTextSize(warning_text, cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)[0]
            text_x = (frame.shape[1] - text_size[0]) // 2
            text_y = (frame.shape[0] + text_size[1]) // 2 - 40
            cv2.putText(frame, warning_text, (text_x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            
            remaining = data.get('shutdown_remaining', 8.0)
            cancel_text = f"OR STARE {remaining:.1f}s TO CANCEL"
            cancel_size = cv2.getTextSize(cancel_text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            cancel_x = (frame.shape[1] - cancel_size[0]) // 2
            cancel_y = text_y + 60
            cv2.putText(frame, cancel_text, (cancel_x, cancel_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                       
        return frame

    def update_status(self, text, color='#ffff00'):
        """Update status label"""
        self.status_label.config(text=text, fg=color)

    def update_metrics(self, blinks, last_gesture, ear):
        """Update metrics display"""
        text = f"Blinks: {blinks} | Last: {last_gesture} | EAR: {ear:.3f}"
        self.metrics_label.config(text=text)
    
    def update_charts(self, ear_value, gesture_type=None):
        """Update EAR and gesture charts"""
        # Add data
        self.ear_history.append(ear_value)
        if gesture_type:
            self.gesture_history.append({'time': len(self.gesture_history), 'type': gesture_type})
        
        # Update EAR chart
        self.ax1.clear()
        self.ax1.set_title('EAR Confidence', color='#00ff00', fontsize=10)
        self.ax1.set_ylim(0, 0.4)
        self.ax1.bar(range(len(self.ear_history)), list(self.ear_history), 
                     color='#00ff00', width=1.0)
        self.ax1.axhline(y=0.21, color='#ff0000', linestyle='--', linewidth=1)
        self.ax1.tick_params(colors='#ffffff', labelsize=8)
        self.canvas1.draw()
        
        # Update gesture timeline
        if len(self.gesture_history) > 0:
            self.ax2.clear()
            self.ax2.set_title('Gesture Activity', color='#00ff00', fontsize=10)
            times = [g['time'] for g in self.gesture_history]
            self.ax2.plot(times, range(len(times)), color='#00aaff', linewidth=2)
            self.ax2.tick_params(colors='#ffffff', labelsize=8)
            self.canvas2.draw()
    
    def get_root(self):
        """Get root window"""
        return self.root


# Test function
if __name__ == "__main__":
    root = tk.Tk()
    gui = GUIManager(root)
    
    # Test hardware visualization
    def test_sequence():
        import time
        
        # Test LED
        gui.update_hardware_states(True, "", "LED ON")
        root.after(1000, lambda: gui.update_hardware_states(False, "", "LED OFF"))
        
        # Test Matrix
        root.after(2000, lambda: gui.update_hardware_states(False, "1"*32, "MATRIX ON"))
        root.after(3000, lambda: gui.update_hardware_states(False, "", "MATRIX OFF"))
        
        # Test MAX POWER
        root.after(4000, lambda: gui.update_hardware_states(True, "1"*32, "MAX POWER!"))
    
    test_sequence()
    root.mainloop()
