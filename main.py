"""
Gesture Automation Dashboard - Main Application
Professional Tkinter GUI with MediaPipe Integration
"""

import tkinter as tk
from tkinter import ttk
import cv2
from PIL import Image, ImageTk
import mediapipe as mp
from scipy.spatial import distance
import serial
import serial.tools.list_ports
import numpy as np
import time
from datetime import datetime
from collections import deque
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import threading

# Import database manager
try:
    from db_manager import GestureDB
    DB_AVAILABLE = True
except:
    DB_AVAILABLE = False
    print("⚠️ Database module not available - running without DB")


class GestureDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Gesture Automation Dashboard")
        self.root.geometry("1400x800")
        self.root.configure(bg='#1e1e1e')
        
        # Initialize database
        self.db = None
        if DB_AVAILABLE:
            self.db = GestureDB(password='mantralaya@2006')  # MySQL password
            self.db.connect()
        
        # MediaPipe setup
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # OpenCV video capture
        self.cap = cv2.VideoCapture(0)
        
        # Serial connection (SimulIDE)
        self.ser = None
        try:
            self.ser = serial.Serial("COM2", 115200, timeout=1)
            print(f"✅ Connected to {self.ser.port}")
        except:
            print("⚠️ COM2 not available - running without SimulIDE")
        
        # Gesture detection variables
        self.EYE_THRESHOLD = 0.21
        self.BLINK_FRAMES = 2  # Reduced from 3 to 2 for faster blink detection
        self.DOUBLE_BLINK_WINDOW = 1.0
        self.HEAD_TURN_THRESHOLD = 20
        self.STARE_DURATION = 8.0  # 8 seconds for shutdown
        
        self.TOTAL_BLINKS = 0
        self.FRAMES_COUNTER = 0
        self.last_blink_time = time.time()
        self.blink_times = []
        self.system_connected = False
        self.last_gesture = "None"
        self.waiting_for_shutdown = False
        self.shutdown_start_time = None
        self.in_head_turn = False  # Track if currently in a turn gesture
        
        # UI state
        self.bulb_glow = False
        self.bulb_glow_start = 0
        self.current_ear = 0.25
        
        # Hardware states
        self.led_status = False  # LED on/off
        self.matrix_pattern = ""  # Matrix pattern (binary string)
        self.oled_text = "READY"  # OLED display text
        
        # Analytics data
        self.gesture_history = deque(maxlen=100)
        self.ear_history = deque(maxlen=50)
        self.gestures_per_minute = deque(maxlen=10)
        
        # Create GUI
        self.create_gui()
        
        # Start video update loop
        self.update_frame()
        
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
        
        # Status overlay (text on video)
        self.status_label = tk.Label(left_panel, text="System: INITIALIZING", 
                                     bg='#2d2d2d', fg='#ffff00', font=('Courier', 12, 'bold'))
        self.status_label.pack(pady=5)
        
        # RIGHT PANEL - Analytics & Feedback
        right_panel = tk.Frame(main_container, bg='#2d2d2d', relief=tk.RAISED, bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Hardware Simulation Container - 3 devices in a row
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
        self.draw_bulb()
        
        # Device 2: LED Matrix (8x32)
        matrix_frame = tk.Frame(devices_frame, bg='#1e1e1e', relief=tk.RAISED, bd=2)
        matrix_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        
        matrix_label = tk.Label(matrix_frame, text="🟦 MATRIX", bg='#1e1e1e', fg='#00aaff', 
                               font=('Arial', 10, 'bold'))
        matrix_label.pack(pady=5)
        
        self.matrix_canvas = tk.Canvas(matrix_frame, width=150, height=150, bg='#000000', highlightthickness=0)
        self.matrix_canvas.pack(pady=5)
        self.draw_matrix()
        
        # Device 3: OLED Display
        oled_frame = tk.Frame(devices_frame, bg='#1e1e1e', relief=tk.RAISED, bd=2)
        oled_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        
        oled_label = tk.Label(oled_frame, text="📟 OLED", bg='#1e1e1e', fg='#00ff00', 
                             font=('Arial', 10, 'bold'))
        oled_label.pack(pady=5)
        
        self.oled_canvas = tk.Canvas(oled_frame, width=150, height=150, bg='#000000', highlightthickness=0)
        self.oled_canvas.pack(pady=5)
        self.oled_text = "READY"
        self.draw_oled()
        
        # Metrics display
        metrics_frame = tk.Frame(right_panel, bg='#2d2d2d')
        metrics_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.metrics_label = tk.Label(metrics_frame, 
                                      text=f"Blinks: 0 | Last: None | EAR: 0.25",
                                      bg='#2d2d2d', fg='#ffffff', font=('Courier', 10))
        self.metrics_label.pack()
        
        # Charts container
        charts_frame = tk.Frame(right_panel, bg='#2d2d2d')
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # EAR Confidence Chart (Bar)
        self.fig1 = Figure(figsize=(3, 2), facecolor='#2d2d2d')
        self.ax1 = self.fig1.add_subplot(111, facecolor='#1e1e1e')
        self.ax1.set_title('EAR Confidence', color='#00ff00', fontsize=10)
        self.ax1.set_ylim(0, 0.4)
        self.ax1.tick_params(colors='#ffffff', labelsize=8)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, charts_frame)
        self.canvas1.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Gestures Timeline Chart (Line)
        self.fig2 = Figure(figsize=(3, 2), facecolor='#2d2d2d')
        self.ax2 = self.fig2.add_subplot(111, facecolor='#1e1e1e')
        self.ax2.set_title('Gesture Activity', color='#00ff00', fontsize=10)
        self.ax2.set_xlabel('Time (s)', color='#ffffff', fontsize=8)
        self.ax2.tick_params(colors='#ffffff', labelsize=8)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, charts_frame)
        self.canvas2.get_tk_widget().pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)
        
    def draw_bulb(self, glowing=False):
        """Draw the bulb visual feedback"""
        self.bulb_canvas.delete("all")
        center_x, center_y = 100, 100
        radius = 60
        
        if glowing:
            # Glow effect - concentric circles
            for i in range(5, 0, -1):
                alpha = i * 10
                r = radius + (i * 10)
                color = f'#{255:02x}{255:02x}{alpha:02x}'
                self.bulb_canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    fill='', outline='#ffff00', width=2
                )
            
            # Bright yellow bulb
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
    
    def draw_matrix(self):
        """Draw LED Matrix 8x32 display"""
        self.matrix_canvas.delete("all")
        
        # Draw 8x32 LED grid
        led_size = 4
        gap = 1
        
        if self.matrix_pattern:
            # Display pattern based on binary string
            for col in range(min(len(self.matrix_pattern), 32)):
                if self.matrix_pattern[col] == '1':
                    # Draw vertical bar for this column (8 LEDs)
                    for row in range(8):
                        x = col * (led_size + gap) + 10
                        y = row * (led_size + gap) + 20
                        self.matrix_canvas.create_rectangle(
                            x, y, x + led_size, y + led_size,
                            fill='#ff8800', outline='#ff8800'
                        )
                else:
                    # Draw dark LED
                    for row in range(8):
                        x = col * (led_size + gap) + 10
                        y = row * (led_size + gap) + 20
                        self.matrix_canvas.create_rectangle(
                            x, y, x + led_size, y + led_size,
                            fill='#222222', outline='#222222'
                        )
        else:
            # All LEDs off
            for col in range(32):
                for row in range(8):
                    x = col * (led_size + gap) + 10
                    y = row * (led_size + gap) + 20
                    self.matrix_canvas.create_rectangle(
                        x, y, x + led_size, y + led_size,
                        fill='#222222', outline='#222222'
                    )
    
    def draw_oled(self):
        """Draw OLED Display with text"""
        self.oled_canvas.delete("all")
        
        # Draw OLED screen background
        self.oled_canvas.create_rectangle(5, 5, 145, 145, fill='#001a33', outline='#0066cc', width=2)
        
        # Draw text in center
        self.oled_canvas.create_text(75, 75, text=self.oled_text, 
                                     fill='#00ffff', font=('Courier', 10, 'bold'))
    
    def trigger_bulb_glow(self):
        """Activate bulb glow for 0.5 seconds"""
        self.bulb_glow = True
        self.bulb_glow_start = time.time()
        self.draw_bulb(glowing=True)
    
    def update_hardware(self, led_on, matrix_pattern, oled_text):
        """Update all hardware states and redraw"""
        self.led_status = led_on
        self.matrix_pattern = matrix_pattern
        self.oled_text = oled_text
        self.draw_bulb(glowing=led_on)
        self.draw_matrix()
        self.draw_oled()
    
    def calculate_ear(self, eye_coords):
        """Calculate Eye Aspect Ratio"""
        vertical1 = distance.euclidean(eye_coords[1], eye_coords[5])
        vertical2 = distance.euclidean(eye_coords[2], eye_coords[4])
        horizontal = distance.euclidean(eye_coords[0], eye_coords[3])
        ear = (vertical1 + vertical2) / (2.0 * horizontal)
        return ear
    
    def calculate_head_yaw(self, landmarks, width, height):
        """Calculate head rotation angle"""
        nose_tip = landmarks.landmark[1]
        left_eye = landmarks.landmark[33]
        right_eye = landmarks.landmark[263]
        
        nose_x = nose_tip.x * width
        left_eye_x = left_eye.x * width
        right_eye_x = right_eye.x * width
        
        eye_center_x = (left_eye_x + right_eye_x) / 2
        offset = nose_x - eye_center_x
        face_width = abs(right_eye_x - left_eye_x)
        
        if face_width > 0:
            yaw_angle = (offset / face_width) * 90
            return yaw_angle
        return 0
    
    def log_to_db(self, gesture_type):
        """Log gesture to database"""
        if self.db:
            self.db.log_gesture(gesture_type, self.current_ear)
        
        # Add to history for charts
        self.gesture_history.append({
            'time': time.time(),
            'gesture': gesture_type
        })
    
    def update_charts(self):
        """Update matplotlib charts"""
        # Chart 1: EAR Bar Chart
        self.ax1.clear()
        self.ax1.set_title('EAR Confidence', color='#00ff00', fontsize=10)
        self.ax1.set_ylim(0, 0.4)
        self.ax1.axhline(y=self.EYE_THRESHOLD, color='r', linestyle='--', linewidth=1)
        
        if len(self.ear_history) > 0:
            self.ax1.bar(range(len(self.ear_history)), list(self.ear_history), 
                        color='#00aaff', width=1)
        
        self.ax1.tick_params(colors='#ffffff', labelsize=8)
        self.canvas1.draw()
        
        # Chart 2: Gesture Timeline
        self.ax2.clear()
        self.ax2.set_title('Gesture Activity (Last 60s)', color='#00ff00', fontsize=10)
        self.ax2.set_xlabel('Time (s)', color='#ffffff', fontsize=8)
        
        if len(self.gesture_history) > 0:
            current_time = time.time()
            times = [current_time - g['time'] for g in self.gesture_history]
            counts = list(range(len(self.gesture_history)))
            
            self.ax2.plot(times, counts, color='#00ff00', linewidth=2)
            self.ax2.fill_between(times, counts, alpha=0.3, color='#00ff00')
        
        self.ax2.tick_params(colors='#ffffff', labelsize=8)
        self.ax2.invert_xaxis()
        self.canvas2.draw()
    
    def update_frame(self):
        """Main video processing loop"""
        ret, frame = self.cap.read()
        
        if ret:
            frame = cv2.flip(frame, 1)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(frame_rgb)
            
            current_time = time.time()
            blink_detected = False
            head_yaw = 0
            
            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                h, w, _ = frame.shape
                
                # Get eye coordinates
                LEFT_EYE = [33, 160, 158, 133, 153, 144]
                RIGHT_EYE = [362, 385, 387, 263, 373, 380]
                
                left_eye_coords = [(face_landmarks.landmark[i].x * w, 
                                   face_landmarks.landmark[i].y * h) for i in LEFT_EYE]
                right_eye_coords = [(face_landmarks.landmark[i].x * w,
                                    face_landmarks.landmark[i].y * h) for i in RIGHT_EYE]
                
                left_ear = self.calculate_ear(left_eye_coords)
                right_ear = self.calculate_ear(right_eye_coords)
                avg_ear = (left_ear + right_ear) / 2.0
                self.current_ear = avg_ear
                self.ear_history.append(avg_ear)
                
                head_yaw = self.calculate_head_yaw(face_landmarks, w, h)
                
                # Reset shutdown timer ONLY on significant head movement (actual gestures)
                # Ignore tiny natural movements (human wobble < 15 degrees)
                if abs(head_yaw) > 15:  # Only reset on actual head turns
                    self.last_blink_time = current_time  # Reset idle timer
                
                # Blink detection
                if avg_ear < self.EYE_THRESHOLD:
                    self.FRAMES_COUNTER += 1
                    print(f"📉 EAR: {avg_ear:.3f} (Counter: {self.FRAMES_COUNTER}/{self.BLINK_FRAMES})")
                else:
                    if self.FRAMES_COUNTER >= self.BLINK_FRAMES:
                        blink_detected = True
                        self.TOTAL_BLINKS += 1
                        self.last_blink_time = current_time  # Reset idle timer on ANY blink
                        self.blink_times.append(current_time)
                        
                        print(f"✓ BLINK DETECTED #{self.TOTAL_BLINKS} - EAR: {avg_ear:.3f} - Timer reset at {time.strftime('%H:%M:%S')}")
                    
                    self.FRAMES_COUNTER = 0
                
                # Gesture detection logic - CONNECT on first blink
                if not self.system_connected and blink_detected:
                    self.system_connected = True
                    self.last_gesture = "CONNECTED"
                    self.log_to_db("CONNECTED")
                    
                    print("🎉 SYSTEM CONNECTED! First blink detected successfully!")
                    
                    # Update hardware states
                    self.led_status = True
                    self.matrix_pattern = "11111111111111111111111111111111"
                    self.oled_text = "CONNECTED!"
                    self.draw_bulb(glowing=True)
                    self.draw_matrix()
                    self.draw_oled()
                    
                    if self.ser:
                        try:
                            self.ser.write(b"LEDON\n")
                            self.ser.write(b"MXBAR:11111111111111111111111111111111\n")
                            self.ser.write(b"BEEP:SUCCESS\n")
                            self.ser.write(b"OLED:STYLE4:CONNECTED!\n")
                            time.sleep(1)
                            self.ser.write(b"LEDOFF\n")
                            self.ser.write(b"MXCLEAR\n")
                        except:
                            pass
                    
                    # Turn off after 1 second - clear everything to OFF state
                    def clear_connection_flash():
                        self.led_status = False
                        self.matrix_pattern = ""
                        self.oled_text = "ARMED"
                        self.draw_bulb(glowing=False)
                        self.draw_matrix()
                        self.draw_oled()
                        if self.ser:
                            try:
                                self.ser.write(b"LEDOFF\n")
                                self.ser.write(b"MXCLEAR\n")
                                self.ser.write(b"OLED:STYLE4:ARMED\n")
                            except:
                                pass
                    
                    self.root.after(1000, clear_connection_flash)
                
                # Check for long stare (5 seconds without blinking)
                time_since_last_blink = current_time - self.last_blink_time
                
                # First stare - enter shutdown warning mode
                if self.system_connected and not self.waiting_for_shutdown and time_since_last_blink > self.STARE_DURATION:
                    self.waiting_for_shutdown = True
                    self.shutdown_start_time = current_time
                    print("⚠️ 8 SECONDS STARE DETECTED - BLINK TO SHUTDOWN OR STARE 8 MORE SECONDS TO CANCEL!")
                    self.last_gesture = "SHUTDOWN WARNING"
                    self.oled_text = "BLINK TO EXIT"
                    self.draw_oled()
                
                # If in shutdown mode, check for actions
                if self.waiting_for_shutdown:
                    time_in_shutdown_mode = current_time - self.shutdown_start_time
                    
                    # Option 1: User blinks - SHUTDOWN
                    if blink_detected:
                        print("💤 SHUTDOWN BLINK DETECTED - CLOSING APPLICATION!")
                        self.last_gesture = "SHUTTING DOWN"
                        
                        # Clear all hardware
                        self.led_status = False
                        self.matrix_pattern = ""
                        self.oled_text = "GOODBYE"
                        self.draw_bulb(glowing=False)
                        self.draw_matrix()
                        self.draw_oled()
                        
                        if self.ser:
                            try:
                                self.ser.write(b"LEDOFF\n")
                                self.ser.write(b"MXCLEAR\n")
                                self.ser.write(b"OLED:STYLE4:GOODBYE\n")
                            except:
                                pass
                        
                        self.root.after(500, self.cleanup)
                        return  # Stop the update loop
                    
                    # Option 2: User stares for ANOTHER 8 seconds - CANCEL SHUTDOWN
                    elif time_in_shutdown_mode > self.STARE_DURATION:
                        print("✅ DOUBLE STARE DETECTED - SHUTDOWN CANCELLED! SYSTEM RESTARTING!")
                        self.waiting_for_shutdown = False
                        self.shutdown_start_time = None
                        self.last_gesture = "SHUTDOWN CANCELLED"
                        self.last_blink_time = current_time  # Reset timer
                        
                        # Flash all devices to confirm cancel
                        self.led_status = True
                        self.matrix_pattern = "11111111111111111111111111111111"
                        self.oled_text = "CANCELLED!"
                        self.draw_bulb(glowing=True)
                        self.draw_matrix()
                        self.draw_oled()
                        
                        if self.ser:
                            try:
                                self.ser.write(b"LEDON\n")
                                self.ser.write(b"MXBAR:11111111111111111111111111111111\n")
                                self.ser.write(b"BEEP:SHORT\n")
                                self.ser.write(b"OLED:STYLE4:CANCELLED!\n")
                            except:
                                pass
                        
                        # Keep system CONNECTED and ARMED - turn off devices after 1 second but stay active
                        self.system_connected = True  # Ensure system stays connected
                        self.root.after(1000, lambda: self.update_hardware(False, "", "ARMED"))
                
                elif self.system_connected and not self.waiting_for_shutdown:
                    # Check for double blink - TEMPORARY FLASH ONLY (doesn't change toggle states)
                    if len(self.blink_times) >= 2:
                        if (self.blink_times[-1] - self.blink_times[-2]) < self.DOUBLE_BLINK_WINDOW:
                            self.last_gesture = "DOUBLE BLINK"
                            self.log_to_db("DOUBLE_BLINK")
                            self.blink_times.clear()
                            self.last_blink_time = current_time  # Reset idle timer
                            
                            print("⚡ DOUBLE BLINK - MAX POWER MODE (permanent until next gesture)")
                            
                            # PERMANENTLY set all devices to MAX POWER
                            self.led_status = True
                            self.matrix_pattern = "11111111111111111111111111111111"
                            self.oled_text = "MAX POWER!"
                            
                            # Update dashboard
                            self.draw_bulb(glowing=True)
                            self.draw_matrix()
                            self.draw_oled()
                            
                            # Update SimulIDE hardware
                            if self.ser:
                                try:
                                    self.ser.write(b"LEDON\n")
                                    self.ser.write(b"MXBAR:11111111111111111111111111111111\n")
                                    self.ser.write(b"BEEP:LONG\n")
                                    self.ser.write(b"OLED:STYLE4:MAX POWER!\n")
                                    print("📡 SimulIDE: LED ON, Matrix FULL, OLED 'MAX POWER!'")
                                except Exception as e:
                                    print(f"❌ Serial error: {e}")
                    
                    # Check for head turns (NO BLINK NEEDED) - Toggle devices
                    # LEFT TURN - Toggle LED on/off
                    if not self.in_head_turn and head_yaw < -self.HEAD_TURN_THRESHOLD:
                        self.last_gesture = "LEFT TURN"
                        self.log_to_db("LEFT_TURN")
                        self.in_head_turn = True
                        self.last_blink_time = current_time  # Reset idle timer
                        
                        # TOGGLE LED status
                        self.led_status = not self.led_status
                        led_text = "LED ON" if self.led_status else "LED OFF"
                        self.oled_text = led_text
                        self.draw_bulb(glowing=self.led_status)
                        self.draw_oled()
                        
                        if self.ser:
                            try:
                                if self.led_status:
                                    self.ser.write(b"LEDON\n")
                                else:
                                    self.ser.write(b"LEDOFF\n")
                                self.ser.write(b"BEEP:SHORT\n")
                                self.ser.write(f"OLED:STYLE4:{led_text}\n".encode())
                            except:
                                pass
                    
                    # RIGHT TURN - Toggle Matrix on/off
                    elif not self.in_head_turn and head_yaw > self.HEAD_TURN_THRESHOLD:
                        self.last_gesture = "RIGHT TURN"
                        self.log_to_db("RIGHT_TURN")
                        self.in_head_turn = True
                        self.last_blink_time = current_time  # Reset idle timer
                        
                        # TOGGLE Matrix status
                        if self.matrix_pattern:
                            # Matrix is ON, turn it OFF
                            self.matrix_pattern = ""
                            matrix_text = "MATRIX OFF"
                        else:
                            # Matrix is OFF, turn it ON - Full 32 columns for 8x32 matrix
                            self.matrix_pattern = "11111111111111111111111111111111"  # 32 columns
                            matrix_text = "MATRIX ON"
                        
                        self.oled_text = matrix_text
                        self.draw_matrix()
                        self.draw_oled()
                        
                        if self.ser:
                            try:
                                if self.matrix_pattern:
                                    # Send full 32-bit pattern for complete matrix
                                    self.ser.write(b"MXBAR:11111111111111111111111111111111\n")
                                    print("📊 Matrix ON - Sent 32-column pattern to SimulIDE")
                                else:
                                    self.ser.write(b"MXCLEAR\n")
                                    print("📊 Matrix OFF - Cleared")
                                self.ser.write(b"BEEP:SHORT\n")
                                self.ser.write(f"OLED:STYLE4:{matrix_text}\n".encode())
                            except Exception as e:
                                print(f"❌ Serial error: {e}")
                    
                    # Reset head turn flag when head returns to center (but DON'T reset idle timer)
                    if abs(head_yaw) < self.HEAD_TURN_THRESHOLD / 2:
                        self.in_head_turn = False
                        # Don't reset timer here - allow shutdown if just sitting still
                
                # Draw eye landmarks
                for coord in left_eye_coords + right_eye_coords:
                    cv2.circle(frame, (int(coord[0]), int(coord[1])), 2, (0, 255, 0), -1)
                
                # Display info on frame
                cv2.putText(frame, f"Blinks: {self.TOTAL_BLINKS} | Yaw: {head_yaw:.1f} deg", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(frame, f"Gesture: {self.last_gesture}", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                cv2.putText(frame, f"EAR: {avg_ear:.3f}", 
                           (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # Show connection status
                status_text = "ARMED" if self.system_connected else "WAITING"
                status_color = (0, 255, 0) if self.system_connected else (0, 0, 255)
                cv2.putText(frame, f"Status: {status_text}", 
                           (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
                
                # Show head turn indicators on sides
                if head_yaw < -self.HEAD_TURN_THRESHOLD:
                    cv2.putText(frame, "<< LEFT TURN", 
                               (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
                elif head_yaw > self.HEAD_TURN_THRESHOLD:
                    cv2.putText(frame, "RIGHT TURN >>", 
                               (frame.shape[1] - 200, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
                
                # Show stare timer - ALWAYS show when connected
                if self.system_connected and not self.waiting_for_shutdown:
                    time_since_last_blink = current_time - self.last_blink_time
                    timer_color = (0, 255, 0)  # Green
                    
                    # Change color as approaching shutdown
                    if time_since_last_blink > self.STARE_DURATION * 0.5:
                        timer_color = (0, 165, 255)  # Orange
                    if time_since_last_blink > self.STARE_DURATION * 0.75:
                        timer_color = (0, 0, 255)  # Red
                    
                    # Show timer with reset indicator
                    timer_text = f"IDLE: {time_since_last_blink:.1f}s / {self.STARE_DURATION}s"
                    if blink_detected:
                        timer_text = "IDLE: 0.0s / 8.0s [RESET!]"
                        timer_color = (0, 255, 0)
                    
                    cv2.putText(frame, timer_text, 
                               (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.7, timer_color, 2)
            
            # Draw shutdown warning overlay
            if self.waiting_for_shutdown:
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 200), -1)
                frame = cv2.addWeighted(frame, 0.5, overlay, 0.5, 0)
                
                # Calculate time in shutdown mode
                time_in_shutdown = current_time - self.shutdown_start_time
                
                # Main warning text
                warning_text = "BLINK NOW TO SHUTDOWN!"
                text_size = cv2.getTextSize(warning_text, cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)[0]
                text_x = (frame.shape[1] - text_size[0]) // 2
                text_y = (frame.shape[0] + text_size[1]) // 2 - 40
                cv2.putText(frame, warning_text, (text_x, text_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
                
                # Cancel instruction
                cancel_text = f"OR STARE {self.STARE_DURATION - time_in_shutdown:.1f}s MORE TO CANCEL"
                cancel_size = cv2.getTextSize(cancel_text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
                cancel_x = (frame.shape[1] - cancel_size[0]) // 2
                cancel_y = text_y + 60
                cv2.putText(frame, cancel_text, (cancel_x, cancel_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            # Update bulb glow state
            if self.bulb_glow and (current_time - self.bulb_glow_start) > 0.5:
                self.bulb_glow = False
                self.draw_bulb(glowing=False)
            
            # Convert frame to ImageTk format
            img = Image.fromarray(frame)
            imgtk = ImageTk.PhotoImage(image=img)
            self.video_canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)
            self.video_canvas.imgtk = imgtk
            
            # Update status label
            status_text = f"System: {'ARMED' if self.system_connected else 'WAITING'} | " \
                         f"Gesture: {self.last_gesture} | Blinks: {self.TOTAL_BLINKS}"
            self.status_label.config(text=status_text)
            
            # Update metrics
            self.metrics_label.config(
                text=f"Blinks: {self.TOTAL_BLINKS} | Last: {self.last_gesture} | EAR: {self.current_ear:.3f}"
            )
        
        # Update charts every 30 frames (~1 second)
        if self.TOTAL_BLINKS % 5 == 0:
            self.update_charts()
        
        # Schedule next update
        self.root.after(10, self.update_frame)
    
    def cleanup(self):
        """Clean up resources on exit"""
        if self.cap:
            self.cap.release()
        if self.ser:
            self.ser.close()
        if self.db:
            self.db.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = GestureDashboard(root)
    
    # Handle window close
    def on_closing():
        app.cleanup()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
