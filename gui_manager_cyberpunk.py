"""
🔮 NEUROMANCER GUI MANAGER - Cyberpunk Dashboard
High-Fidelity Sci-Fi Control Center Interface using CustomTkinter
"""

import customtkinter as ctk
import tkinter as tk
from PIL import Image, ImageTk
import cv2
from collections import deque
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np
import math
import time


# 🎨 CYBERPUNK COLOR PALETTE
class CyberTheme:
    BG_DARK = "#0a0a0a"
    BG_CARD = "#1a1a1a"
    BG_PANEL = "#2B2B2B"
    BORDER = "#3a3a3a"
    
    NEON_CYAN = "#00ffff"
    NEON_ORANGE = "#ff6b35"
    NEON_GREEN = "#39ff14"
    NEON_RED = "#ff073a"
    NEON_GOLD = "#FFD700"
    NEON_PURPLE = "#bf00ff"
    
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#888888"
    TEXT_ACCENT = "#00ffff"
    
    DESTRUCTIVE = "#C0392B"


class NeuromancerGUI:
    """🚀 Futuristic Gesture Control Dashboard"""
    
    def __init__(self, root):
        """Initialize the cyberpunk interface"""
        self.root = root
        
        # Configure CustomTkinter theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        
        # Window setup
        self.root.title("◢ NEUROMANCER VISION SYSTEM ◣")
        self.root.geometry("1600x900")
        self.root.configure(fg_color=CyberTheme.BG_DARK)
        
        # State tracking
        self.led_status = False
        self.matrix_pattern = ""
        self.oled_text = "READY"
        self.current_gesture = "IDLE"
        
        # Analytics data
        self.ear_history = deque(maxlen=50)
        self.gesture_history = deque(maxlen=100)
        
        # Animation state
        self.bulb_glow_intensity = 0.0
        self.pulse_phase = 0.0
        
        # Build the interface
        self._create_layout()
        
        # Start animations
        self._animate_pulse()
    
    def load_db_data(self, db):
        """Load existing database data to populate gesture chart"""
        if db and db.conn:
            try:
                # Query gesture counts from database
                query = """
                SELECT gesture_type, COUNT(*) as count 
                FROM gesture_logs 
                WHERE timestamp >= NOW() - INTERVAL 1 HOUR
                GROUP BY gesture_type
                """
                db.cursor.execute(query)
                results = db.cursor.fetchall()
                
                # Map DB gesture types to chart categories
                gesture_map = {
                    'CONNECTED': 'BLINK',
                    'LEFT_TURN': 'LEFT',
                    'RIGHT_TURN': 'RIGHT',
                    'DOUBLE_BLINK': 'DOUBLE'
                }
                
                # Update gesture counts
                for gesture_type, count in results:
                    if gesture_type in gesture_map:
                        chart_category = gesture_map[gesture_type]
                        self.gesture_counts[chart_category] = count
                
                print(f"📊 Loaded DB data: {self.gesture_counts}")
                
                # Initial chart render
                self._render_gesture_chart()
                
            except Exception as e:
                print(f"⚠️ Could not load DB data: {e}")
    
    def _render_gesture_chart(self):
        """Render the gesture frequency chart"""
        gestures = list(self.gesture_counts.keys())
        counts = list(self.gesture_counts.values())
        
        self.ax2.clear()
        bars = self.ax2.bar(gestures, counts, color=[
            CyberTheme.NEON_CYAN,
            CyberTheme.NEON_ORANGE, 
            CyberTheme.NEON_ORANGE,
            CyberTheme.NEON_PURPLE
        ], edgecolor=CyberTheme.NEON_GREEN, linewidth=2)
        
        # Styling
        self.ax2.set_title("📊 GESTURE FREQUENCY (Last Hour)", color=CyberTheme.NEON_ORANGE, 
                          fontsize=12, fontweight='bold', pad=10)
        self.ax2.set_xlabel("Gesture Type", color=CyberTheme.NEON_CYAN, fontsize=10)
        self.ax2.set_ylabel("Count", color=CyberTheme.NEON_CYAN, fontsize=10)
        self.ax2.tick_params(colors=CyberTheme.NEON_GREEN, labelsize=9)
        self.ax2.set_facecolor(CyberTheme.BG_DARK)
        self.ax2.spines['bottom'].set_color(CyberTheme.NEON_CYAN)
        self.ax2.spines['left'].set_color(CyberTheme.NEON_CYAN)
        self.ax2.spines['top'].set_visible(False)
        self.ax2.spines['right'].set_visible(False)
        self.ax2.grid(True, alpha=0.2, color=CyberTheme.NEON_GREEN, linestyle='--', axis='y')
        
        # Add count labels on bars
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                self.ax2.text(bar.get_x() + bar.get_width()/2., height,
                            f'{int(height)}',
                            ha='center', va='bottom',
                            color=CyberTheme.NEON_GOLD, fontsize=10, fontweight='bold')
        
        self.canvas2.draw_idle()
        
    def _create_layout(self):
        """🎭 Construct the main dashboard layout - 2x2 Grid"""
        
        # Main container with 2x2 grid
        self.main_grid = ctk.CTkFrame(self.root, fg_color=CyberTheme.BG_DARK)
        self.main_grid.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure 2x2 grid (equal weights for balanced layout)
        self.main_grid.grid_columnconfigure(0, weight=2, minsize=600)  # Left column wider
        self.main_grid.grid_columnconfigure(1, weight=1, minsize=400)  # Right column
        self.main_grid.grid_rowconfigure(0, weight=1, minsize=400)     # Top row
        self.main_grid.grid_rowconfigure(1, weight=1, minsize=300)     # Bottom row
        
        # TOP-LEFT: Vision Stream (Camera)
        self._create_vision_panel()
        
        # TOP-RIGHT: Hardware Status Cards (Bulb, Matrix, OLED)
        self._create_hardware_panel()
        
        # BOTTOM-LEFT: EAR Analytics Chart
        self._create_analytics_card()
        
        # BOTTOM-RIGHT: Gesture Frequency Chart
        self._create_gesture_chart_card()
        
    def _create_vision_panel(self):
        """📹 Create the live video feed panel"""
        
        # Container frame
        self.vision_frame = ctk.CTkFrame(
            self.main_grid,
            fg_color=CyberTheme.BG_PANEL,
            border_color=CyberTheme.NEON_CYAN,
            border_width=2,
            corner_radius=20
        )
        self.vision_frame.grid(row=0, column=0, padx=(0, 5), pady=(0, 5), sticky="nsew")
        
        # Header label with status
        self.vision_header = ctk.CTkLabel(
            self.vision_frame,
            text="⚡ LIVE VISION FEED // SYSTEM ARMED",
            font=("Consolas", 18, "bold"),
            text_color=CyberTheme.NEON_CYAN
        )
        self.vision_header.pack(pady=15, padx=20)
        
        # Video canvas
        self.video_canvas = tk.Canvas(
            self.vision_frame,
            bg=CyberTheme.BG_DARK,
            highlightthickness=0,
            width=960,
            height=720
        )
        self.video_canvas.pack(pady=10, padx=20, expand=True)
        
        # Draw HUD frame around video
        self._draw_hud_frame()
        
    def _draw_hud_frame(self):
        """Draw cyan HUD border on video canvas"""
        w, h = 960, 720
        # Corner brackets (cyberpunk style)
        corner_size = 30
        color = CyberTheme.NEON_CYAN
        
        # Top-left
        self.video_canvas.create_line(0, 0, corner_size, 0, fill=color, width=2)
        self.video_canvas.create_line(0, 0, 0, corner_size, fill=color, width=2)
        
        # Top-right
        self.video_canvas.create_line(w-corner_size, 0, w, 0, fill=color, width=2)
        self.video_canvas.create_line(w, 0, w, corner_size, fill=color, width=2)
        
        # Bottom-left
        self.video_canvas.create_line(0, h-corner_size, 0, h, fill=color, width=2)
        self.video_canvas.create_line(0, h, corner_size, h, fill=color, width=2)
        
        # Bottom-right
        self.video_canvas.create_line(w, h-corner_size, w, h, fill=color, width=2)
        self.video_canvas.create_line(w-corner_size, h, w, h, fill=color, width=2)
        
    def _create_hardware_panel(self):
        """🔧 Create hardware status panel (top-right)"""
        
        # Container for hardware cards
        hardware_container = ctk.CTkFrame(
            self.main_grid,
            fg_color=CyberTheme.BG_DARK,
            border_color=CyberTheme.NEON_PURPLE,
            border_width=2,
            corner_radius=15
        )
        hardware_container.grid(row=0, column=1, padx=(5, 0), pady=(0, 5), sticky="nsew")
        
        # Title
        title = ctk.CTkLabel(
            hardware_container,
            text="⚡ HARDWARE STATUS",
            font=("Consolas", 16, "bold"),
            text_color=CyberTheme.NEON_PURPLE
        )
        title.pack(pady=(15, 10), padx=15)
        
        # Gesture Status (compact)
        self._create_status_compact(hardware_container)
        
        # Smart Bulb Visualization
        self._create_bulb_card_compact(hardware_container)
        
        # LED Matrix Visualization
        self._create_matrix_card_compact(hardware_container)
        
        # OLED Display Visualization
        self._create_oled_card_compact(hardware_container)
        
        # Quit Button
        self._create_quit_button(hardware_container)
        
    def _create_status_compact(self, parent):
        """Compact status display"""
        
        status_frame = ctk.CTkFrame(
            parent,
            fg_color=CyberTheme.BG_CARD,
            corner_radius=10
        )
        status_frame.pack(pady=8, padx=15, fill="x")
        
        # Gesture label
        self.gesture_label = ctk.CTkLabel(
            status_frame,
            text="IDLE",
            font=("Roboto", 20, "bold"),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.gesture_label.pack(pady=(10, 5))
        
        # Blink counter
        self.blink_label = ctk.CTkLabel(
            status_frame,
            text="Blinks: 0",
            font=("Segoe UI", 11),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.blink_label.pack(pady=(0, 10))
    
    def _create_status_card(self):
        """🎯 Status and gesture detection card"""
        
        card = ctk.CTkFrame(
            self.telemetry_container,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.BORDER,
            border_width=1,
            corner_radius=15
        )
        card.pack(pady=10, padx=10, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="⚡ SYSTEM STATUS",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_CYAN
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # Gesture label (BIG)
        self.gesture_label = ctk.CTkLabel(
            card,
            text="IDLE",
            font=("Roboto", 30, "bold"),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.gesture_label.pack(pady=10, padx=10)
        
        # Blink counter
        self.blink_label = ctk.CTkLabel(
            card,
            text="Blinks: 0",
            font=("Segoe UI", 16),
            text_color=CyberTheme.TEXT_PRIMARY
        )
        self.blink_label.pack(pady=5, padx=10)
        
        # EAR Progress Bar
        ear_frame = ctk.CTkFrame(card, fg_color=CyberTheme.BG_CARD)
        ear_frame.pack(pady=10, padx=10, fill="x")
        
        ctk.CTkLabel(
            ear_frame,
            text="👁 EYE ASPECT RATIO",
            font=("Segoe UI", 12),
            text_color=CyberTheme.TEXT_SECONDARY
        ).pack(anchor="w", padx=5, pady=(0, 5))
        
        self.ear_progress = ctk.CTkProgressBar(
            ear_frame,
            height=20,
            corner_radius=10,
            progress_color=CyberTheme.NEON_CYAN,
            fg_color=CyberTheme.BG_PANEL
        )
        self.ear_progress.pack(fill="x", padx=5)
        self.ear_progress.set(0.3)
        
        # EAR Value text
        self.ear_value_label = ctk.CTkLabel(
            ear_frame,
            text="EAR: 0.300",
            font=("Consolas", 12),
            text_color=CyberTheme.NEON_CYAN
        )
        self.ear_value_label.pack(pady=(5, 0))
        
    def _create_bulb_card_compact(self, parent):
        """Compact smart bulb visualization"""
        
        card = ctk.CTkFrame(
            parent,
            fg_color=CyberTheme.BG_CARD,
            corner_radius=10
        )
        card.pack(pady=8, padx=15, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="💡 SMART BULB",
            font=("Segoe UI", 12, "bold"),
            text_color=CyberTheme.NEON_GOLD
        )
        title.pack(pady=(8, 5), padx=10)
        
        # Bulb canvas (smaller for compact view)
        self.bulb_canvas = tk.Canvas(
            card,
            bg=CyberTheme.BG_DARK,
            highlightthickness=0,
            width=120,
            height=120
        )
        self.bulb_canvas.pack(pady=8, padx=10)
        
        # Status label
        self.bulb_status_label = ctk.CTkLabel(
            card,
            text="● OFFLINE",
            font=("Segoe UI", 10),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.bulb_status_label.pack(pady=(0, 8))
        
        # Draw initial bulb
        self._draw_cyberpunk_bulb_compact(glowing=False)
    
    def _draw_cyberpunk_bulb_compact(self, glowing=False):
        """Draw compact bulb"""
        self.bulb_canvas.delete("all")
        cx, cy = 60, 60
        
        if glowing:
            # Glow rings
            for i in range(4):
                radius = 35 + i * 8
                alpha = 0.3 - (i * 0.06)
                color = CyberTheme.NEON_GOLD
                self.bulb_canvas.create_oval(
                    cx - radius, cy - radius, cx + radius, cy + radius,
                    outline=color, width=2
                )
            
            # Light rays
            for angle in range(0, 360, 45):
                import math
                rad = math.radians(angle)
                x1 = cx + 30 * math.cos(rad)
                y1 = cy + 30 * math.sin(rad)
                x2 = cx + 50 * math.cos(rad)
                y2 = cy + 50 * math.sin(rad)
                self.bulb_canvas.create_line(x1, y1, x2, y2, fill=CyberTheme.NEON_GOLD, width=2)
            
            # Core
            self.bulb_canvas.create_oval(
                cx - 25, cy - 25, cx + 25, cy + 25,
                fill=CyberTheme.NEON_GOLD, outline=CyberTheme.NEON_ORANGE, width=3
            )
        else:
            # Off state
            self.bulb_canvas.create_oval(
                cx - 25, cy - 25, cx + 25, cy + 25,
                fill=CyberTheme.BG_DARK, outline=CyberTheme.BORDER, width=2
            )
    
    def _create_bulb_card(self):
        """💡 Smart Bulb visualization card"""
        
        card = ctk.CTkFrame(
            self.telemetry_container,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.BORDER,
            border_width=1,
            corner_radius=15
        )
        card.pack(pady=10, padx=10, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="💡 SMART BULB STATUS",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_ORANGE
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # Bulb canvas
        self.bulb_canvas = tk.Canvas(
            card,
            bg=CyberTheme.BG_CARD,
            highlightthickness=0,
            width=150,
            height=150
        )
        self.bulb_canvas.pack(pady=10, padx=10)
        
        # Draw initial bulb
        self._draw_cyberpunk_bulb(glowing=False)
        
        # Status text
        self.bulb_status_label = ctk.CTkLabel(
            card,
            text="● OFFLINE",
            font=("Segoe UI", 16, "bold"),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.bulb_status_label.pack(pady=(0, 10))
        
    def _draw_cyberpunk_bulb(self, glowing=False):
        """Draw a futuristic bulb icon with glow effect"""
        self.bulb_canvas.delete("all")
        
        cx, cy = 75, 75  # Center
        
        if glowing:
            # Outer glow rings (multiple layers for depth)
            for i in range(5, 0, -1):
                radius = 50 + i*10
                alpha = int(30 / i)  # Fading effect
                color = f"#{alpha:02x}{alpha:02x}{alpha//2:02x}"
                self.bulb_canvas.create_oval(
                    cx-radius, cy-radius, cx+radius, cy+radius,
                    fill="", outline=CyberTheme.NEON_GOLD, width=2
                )
            
            # Glowing bulb body
            self.bulb_canvas.create_oval(
                cx-40, cy-40, cx+40, cy+40,
                fill=CyberTheme.NEON_GOLD,
                outline=CyberTheme.NEON_ORANGE,
                width=3
            )
            
            # Light rays
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                x1 = cx + 45 * math.cos(rad)
                y1 = cy + 45 * math.sin(rad)
                x2 = cx + 65 * math.cos(rad)
                y2 = cy + 65 * math.sin(rad)
                self.bulb_canvas.create_line(
                    x1, y1, x2, y2,
                    fill=CyberTheme.NEON_GOLD,
                    width=3
                )
        else:
            # Dark bulb (OFF state)
            self.bulb_canvas.create_oval(
                cx-40, cy-40, cx+40, cy+40,
                fill=CyberTheme.BG_PANEL,
                outline=CyberTheme.BORDER,
                width=3
            )
        
        # Bulb base (always visible)
        self.bulb_canvas.create_rectangle(
            cx-15, cy+40, cx+15, cy+55,
            fill=CyberTheme.TEXT_SECONDARY,
            outline=""
        )
    
    def _create_matrix_card_compact(self, parent):
        """Compact LED matrix visualization"""
        
        card = ctk.CTkFrame(
            parent,
            fg_color=CyberTheme.BG_CARD,
            corner_radius=10
        )
        card.pack(pady=8, padx=15, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="🔲 LED MATRIX 8×32",
            font=("Segoe UI", 12, "bold"),
            text_color=CyberTheme.NEON_GREEN
        )
        title.pack(pady=(8, 5), padx=10)
        
        # Matrix canvas (compact)
        self.matrix_canvas = tk.Canvas(
            card,
            bg=CyberTheme.BG_DARK,
            highlightthickness=1,
            highlightbackground=CyberTheme.NEON_GREEN,
            width=280,
            height=70
        )
        self.matrix_canvas.pack(pady=8, padx=10)
        
        # Status label
        self.matrix_status_label = ctk.CTkLabel(
            card,
            text="● INACTIVE",
            font=("Segoe UI", 10),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.matrix_status_label.pack(pady=(0, 8))
        
        # Draw initial matrix
        self._draw_cyberpunk_matrix_compact(pattern="")
    
    def _draw_cyberpunk_matrix_compact(self, pattern=""):
        """Draw compact 8x32 LED matrix"""
        self.matrix_canvas.delete("all")
        
        rows, cols = 8, 32
        led_size = 6
        gap = 2
        start_x, start_y = 10, 5
        
        for row in range(rows):
            for col in range(cols):
                x = start_x + col * (led_size + gap)
                y = start_y + row * (led_size + gap)
                
                if pattern and col < len(pattern) and pattern[col] == '1':
                    # LED ON
                    self.matrix_canvas.create_oval(
                        x, y, x + led_size, y + led_size,
                        fill=CyberTheme.NEON_GREEN, outline="#ffffff", width=1
                    )
                else:
                    # LED OFF
                    self.matrix_canvas.create_oval(
                        x, y, x + led_size, y + led_size,
                        fill="#1a1a1a", outline="#333333", width=1
                    )
    
    def _create_matrix_card(self):
        """🔲 LED Matrix 8x32 visualization card"""
        
        card = ctk.CTkFrame(
            self.telemetry_container,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.BORDER,
            border_width=1,
            corner_radius=15
        )
        card.pack(pady=10, padx=10, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="🔲 LED MATRIX 8×32",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_GREEN
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # Matrix canvas (8 rows x 32 columns)
        self.matrix_canvas = tk.Canvas(
            card,
            bg=CyberTheme.BG_CARD,
            highlightthickness=0,
            width=320,
            height=80
        )
        self.matrix_canvas.pack(pady=10, padx=10)
        
        # Draw initial matrix (all OFF)
        self._draw_cyberpunk_matrix(pattern="")
        
        # Status text
        self.matrix_status_label = ctk.CTkLabel(
            card,
            text="● INACTIVE",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.TEXT_SECONDARY
        )
        self.matrix_status_label.pack(pady=(0, 10))
    
    def _draw_cyberpunk_matrix(self, pattern=""):
        """Draw LED matrix with cyberpunk styling"""
        self.matrix_canvas.delete("all")
        
        rows = 8
        cols = 32
        led_size = 8
        gap = 2
        start_x = 10
        start_y = 5
        
        # Draw grid
        for row in range(rows):
            for col in range(cols):
                x = start_x + col * (led_size + gap)
                y = start_y + row * (led_size + gap)
                
                # Determine if this LED should be ON
                is_on = False
                if pattern and len(pattern) >= cols:
                    # Pattern is for one row (32 bits)
                    # Light up all rows with the same pattern
                    if col < len(pattern) and pattern[col] == '1':
                        is_on = True
                
                if is_on:
                    # LED ON - Bright green with glow
                    # Outer glow
                    self.matrix_canvas.create_oval(
                        x-1, y-1, x+led_size+1, y+led_size+1,
                        fill=CyberTheme.NEON_GREEN,
                        outline=CyberTheme.NEON_GREEN,
                        width=0
                    )
                    # Inner bright LED
                    self.matrix_canvas.create_oval(
                        x, y, x+led_size, y+led_size,
                        fill="#ffffff",
                        outline=CyberTheme.NEON_GREEN,
                        width=1
                    )
                else:
                    # LED OFF - Dark with subtle outline
                    self.matrix_canvas.create_oval(
                        x, y, x+led_size, y+led_size,
                        fill=CyberTheme.BG_PANEL,
                        outline=CyberTheme.BORDER,
                        width=1
                    )
    
    def _create_oled_card_compact(self, parent):
        """Compact OLED display visualization"""
        
        card = ctk.CTkFrame(
            parent,
            fg_color=CyberTheme.BG_CARD,
            corner_radius=10
        )
        card.pack(pady=8, padx=15, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="📺 OLED DISPLAY",
            font=("Segoe UI", 12, "bold"),
            text_color=CyberTheme.NEON_CYAN
        )
        title.pack(pady=(8, 5), padx=10)
        
        # OLED canvas (compact)
        self.oled_canvas = tk.Canvas(
            card,
            bg="#000000",
            highlightthickness=2,
            highlightbackground=CyberTheme.NEON_CYAN,
            width=200,
            height=80
        )
        self.oled_canvas.pack(pady=8, padx=10)
        
        # Draw initial OLED
        self._draw_cyberpunk_oled_compact(text="READY")
    
    def _draw_cyberpunk_oled_compact(self, text=""):
        """Draw compact OLED display"""
        self.oled_canvas.delete("all")
        
        # Display text
        self.oled_canvas.create_text(
            100, 40,
            text=text[:16],  # Limit to 16 chars
            fill=CyberTheme.NEON_CYAN,
            font=("Consolas", 14, "bold")
        )
        
        # Scan lines for CRT effect
        for y in range(0, 80, 3):
            self.oled_canvas.create_line(
                0, y, 200, y,
                fill="#001a1a", width=1
            )
    
    def _create_oled_card(self):
        """📺 OLED Display visualization card"""
        
        card = ctk.CTkFrame(
            self.telemetry_container,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.BORDER,
            border_width=1,
            corner_radius=15
        )
        card.pack(pady=10, padx=10, fill="x")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="📺 OLED DISPLAY",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_PURPLE
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # OLED canvas (128x64 simulation)
        self.oled_canvas = tk.Canvas(
            card,
            bg="#000000",  # Pure black like real OLED
            highlightthickness=2,
            highlightbackground=CyberTheme.NEON_CYAN,
            width=240,
            height=100
        )
        self.oled_canvas.pack(pady=10, padx=10)
        
        # Draw initial OLED
        self._draw_cyberpunk_oled(text="READY")
    
    def _draw_cyberpunk_oled(self, text=""):
        """Draw OLED display with text"""
        self.oled_canvas.delete("all")
        
        if not text:
            text = "READY"
        
        # Draw text in center (cyan on black, OLED style)
        self.oled_canvas.create_text(
            120, 50,
            text=text,
            font=("Consolas", 18, "bold"),
            fill=CyberTheme.NEON_CYAN,
            anchor="center"
        )
        
        # Add scan lines for CRT effect (subtle)
        for y in range(0, 100, 4):
            self.oled_canvas.create_line(
                0, y, 240, y,
                fill="#001a1a",
                width=1
            )
        
    def _create_analytics_card(self):
        """📈 Analytics chart card (bottom-left)"""
        
        card = ctk.CTkFrame(
            self.main_grid,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.NEON_CYAN,
            border_width=2,
            corner_radius=15
        )
        card.grid(row=1, column=0, padx=(0, 5), pady=(5, 0), sticky="nsew")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="📊 EAR ANALYTICS",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_PURPLE
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # Matplotlib figure with dark theme (sized for grid cell)
        plt.style.use('dark_background')
        self.fig = Figure(figsize=(6, 3.5), dpi=90, facecolor=CyberTheme.BG_CARD)
        self.ax = self.fig.add_subplot(111, facecolor=CyberTheme.BG_CARD)
        
        # Style the plot - bigger sizes for larger chart
        self.ax.set_ylim(0, 0.5)
        self.ax.set_title('Eye Aspect Ratio (Real-Time)', color=CyberTheme.NEON_CYAN, fontsize=14, fontweight='bold', pad=10)
        self.ax.set_xlabel('Frame Count', color=CyberTheme.NEON_CYAN, fontsize=11)
        self.ax.set_ylabel('EAR Value', color=CyberTheme.NEON_CYAN, fontsize=11)
        self.ax.tick_params(colors=CyberTheme.TEXT_SECONDARY, labelsize=10)
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['bottom'].set_color(CyberTheme.NEON_CYAN)
        self.ax.spines['left'].set_color(CyberTheme.NEON_CYAN)
        self.ax.grid(True, alpha=0.2, color=CyberTheme.NEON_GREEN, linestyle='--')
        
        # Embed in tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, master=card)
        self.canvas.get_tk_widget().pack(pady=5, padx=10, fill="both", expand=True)
        
        # Initialize empty plot with thicker line
        self.line, = self.ax.plot([], [], color=CyberTheme.NEON_CYAN, linewidth=2.5, label='EAR')
        # Threshold line
        self.ax.axhline(y=0.21, color=CyberTheme.NEON_RED, linestyle='--', linewidth=2, alpha=0.7, label='Blink Threshold')
        self.ax.legend(loc='upper right', fontsize=9, facecolor=CyberTheme.BG_DARK, edgecolor=CyberTheme.NEON_CYAN)
        
    def _create_gesture_chart_card(self):
        """📊 Gesture frequency bar chart (bottom-right)"""
        
        card = ctk.CTkFrame(
            self.main_grid,
            fg_color=CyberTheme.BG_CARD,
            border_color=CyberTheme.NEON_ORANGE,
            border_width=2,
            corner_radius=15
        )
        card.grid(row=1, column=1, padx=(5, 0), pady=(5, 0), sticky="nsew")
        
        # Title
        title = ctk.CTkLabel(
            card,
            text="📊 GESTURE FREQUENCY",
            font=("Segoe UI", 14, "bold"),
            text_color=CyberTheme.NEON_ORANGE
        )
        title.pack(pady=(10, 5), padx=10, anchor="w")
        
        # Matplotlib bar chart (sized for grid cell)
        self.fig2 = Figure(figsize=(5, 3.5), dpi=90, facecolor=CyberTheme.BG_CARD)
        self.ax2 = self.fig2.add_subplot(111, facecolor=CyberTheme.BG_CARD)
        
        # Style the plot
        self.ax2.set_title('Recent Gestures', color=CyberTheme.NEON_ORANGE, fontsize=10)
        self.ax2.tick_params(colors=CyberTheme.TEXT_SECONDARY, labelsize=8)
        self.ax2.spines['top'].set_visible(False)
        self.ax2.spines['right'].set_visible(False)
        self.ax2.spines['bottom'].set_color(CyberTheme.BORDER)
        self.ax2.spines['left'].set_color(CyberTheme.BORDER)
        self.ax2.grid(True, alpha=0.1, color=CyberTheme.BORDER, axis='y')
        
        # Embed in tkinter
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=card)
        self.canvas2.get_tk_widget().pack(pady=5, padx=10, fill="both", expand=True)
        
        # Initialize empty bar chart
        self.gesture_counts = {'BLINK': 0, 'LEFT': 0, 'RIGHT': 0, 'DOUBLE': 0}
        
    def _create_quit_button(self, parent):
        """🔴 Destructive quit button"""
        
        self.quit_btn = ctk.CTkButton(
            parent,
            text="⏻ SHUTDOWN",
            font=("Segoe UI", 12, "bold"),
            fg_color=CyberTheme.DESTRUCTIVE,
            hover_color="#A93226",
            corner_radius=10,
            height=35,
            command=self._handle_quit
        )
        self.quit_btn.pack(pady=15, padx=15, fill="x", side="bottom")
        
    def _handle_quit(self):
        """Handle quit button"""
        self.root.quit()
        
    def _animate_pulse(self):
        """Subtle pulsing animation for active elements"""
        self.pulse_phase += 0.05
        if self.pulse_phase > 2 * math.pi:
            self.pulse_phase = 0
        
        # Update vision header with pulse
        intensity = 0.5 + 0.5 * math.sin(self.pulse_phase)
        # Schedule next frame
        self.root.after(50, self._animate_pulse)
        
    # ========== PUBLIC API ==========
    
    def update_video_frame(self, frame, gesture_data=None, stats=None):
        """Update video canvas with new frame"""
        if frame is None:
            return
        
        # Draw HUD overlays on frame
        if gesture_data and stats:
            frame = self._draw_video_hud(frame, gesture_data, stats)
        
        # Convert to PhotoImage
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb_frame)
        img = img.resize((960, 720))
        photo = ImageTk.PhotoImage(image=img)
        
        # Update canvas
        self.video_canvas.create_image(480, 360, image=photo)
        self.video_canvas.image = photo  # Keep reference
        
    def _draw_video_hud(self, frame, data, stats):
        """Draw HUD overlays on video frame"""
        h, w, _ = frame.shape
        
        # Get data
        head_yaw = data.get('head_yaw', 0)
        ear = data.get('ear', 0)
        blinks = stats.get('total_blinks', 0)
        gesture = stats.get('last_gesture', 'IDLE')
        waiting_shutdown = data.get('waiting_for_shutdown', False)
        countdown = data.get('shutdown_countdown', 0)
        
        # Draw eye landmarks
        if 'left_eye_coords' in data and 'right_eye_coords' in data:
            for coord in data['left_eye_coords'] + data['right_eye_coords']:
                cv2.circle(frame, (int(coord[0]), int(coord[1])), 2, (0, 255, 255), -1)
        
        # Shutdown countdown (BIG AND BOLD)
        if waiting_shutdown and countdown > 0:
            countdown_int = int(countdown)
            
            # Big red countdown number
            text = f"{countdown_int}"
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 8, 15)[0]
            text_x = (w - text_size[0]) // 2
            text_y = (h + text_size[1]) // 2
            
            # Red background
            padding = 50
            cv2.rectangle(frame,
                         (text_x - padding, text_y - text_size[1] - padding),
                         (text_x + text_size[0] + padding, text_y + padding),
                         (10, 10, 200), -1)
            
            # Countdown number
            cv2.putText(frame, text, (text_x, text_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 8, (0, 0, 255), 15)
            
            # Warning text
            warning = "STARE TO CANCEL OR BLINK TO EXIT"
            warning_size = cv2.getTextSize(warning, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 3)[0]
            warning_x = (w - warning_size[0]) // 2
            cv2.putText(frame, warning,
                       (warning_x, text_y - text_size[1] - 80),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        else:
            # Normal HUD info
            cv2.putText(frame, f"Blinks: {blinks} | Yaw: {head_yaw:.1f}°",
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(frame, f"Gesture: {gesture}",
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            cv2.putText(frame, f"EAR: {ear:.3f}",
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        return frame
        
    def update_metrics(self, blinks, gesture, ear):
        """Update status metrics"""
        # Update blink count
        self.blink_label.configure(text=f"Blinks: {blinks}")
        
        # Update gesture with color coding
        self.current_gesture = gesture
        
        if gesture == "IDLE":
            color = CyberTheme.TEXT_SECONDARY
        elif gesture == "CONNECTED":
            color = CyberTheme.NEON_GREEN
        elif "BLINK" in gesture:
            color = CyberTheme.NEON_CYAN
        elif "TURN" in gesture:
            color = CyberTheme.NEON_ORANGE
        else:
            color = CyberTheme.NEON_PURPLE
            
        self.gesture_label.configure(text=gesture, text_color=color)
        
    def update_hardware_states(self, led_on, matrix_pattern, oled_text):
        """Update hardware visualization"""
        self.led_status = led_on
        self.matrix_pattern = matrix_pattern
        self.oled_text = oled_text
        
        # Update bulb (compact version)
        self._draw_cyberpunk_bulb_compact(glowing=led_on)
        
        # Update bulb status text
        if led_on:
            self.bulb_status_label.configure(
                text="● ONLINE",
                text_color=CyberTheme.NEON_GREEN
            )
        else:
            self.bulb_status_label.configure(
                text="● OFFLINE",
                text_color=CyberTheme.TEXT_SECONDARY
            )
        
        # Update matrix (compact version)
        self._draw_cyberpunk_matrix_compact(pattern=matrix_pattern)
        
        # Update matrix status text
        if matrix_pattern:
            self.matrix_status_label.configure(
                text="● ACTIVE",
                text_color=CyberTheme.NEON_GREEN
            )
        else:
            self.matrix_status_label.configure(
                text="● INACTIVE",
                text_color=CyberTheme.TEXT_SECONDARY
            )
        
        # Update OLED display (compact version)
        self._draw_cyberpunk_oled_compact(text=oled_text)
            
    def update_status(self, text, color):
        """Update vision header status"""
        # Update header with status
        self.vision_header.configure(
            text=f"⚡ LIVE VISION FEED // {text.upper()}"
        )
        
    def update_charts(self, ear, gesture_type):
        """Update analytics chart"""
        self.ear_history.append(ear)
        
        if len(self.ear_history) > 1:
            # Update line data
            x_data = list(range(len(self.ear_history)))
            y_data = list(self.ear_history)
            
            self.line.set_data(x_data, y_data)
            self.ax.set_xlim(0, len(self.ear_history))
            
            # Redraw
            self.canvas.draw_idle()
        
        # Update gesture frequency bar chart
        # Map gesture types to bar chart categories
        gesture_map = {
            'CONNECTED': 'BLINK',
            'LEFT_TURN': 'LEFT',
            'RIGHT_TURN': 'RIGHT',
            'DOUBLE_BLINK': 'DOUBLE'
        }
        
        if gesture_type and gesture_type in gesture_map:
            chart_category = gesture_map[gesture_type]
            self.gesture_counts[chart_category] += 1
            self._render_gesture_chart()
