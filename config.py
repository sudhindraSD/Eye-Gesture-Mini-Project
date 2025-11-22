"""
Configuration Settings for Gesture Automation Dashboard
Centralized configuration for all thresholds and parameters
"""

# ============================================================================
# GESTURE DETECTION PARAMETERS
# ============================================================================

# Eye Aspect Ratio (EAR) Threshold
# Lower = more sensitive to blinks (easier to detect)
# Higher = less sensitive (harder to trigger false positives)
# Recommended: 0.18 - 0.25
EYE_THRESHOLD = 0.21

# Blink Frame Confirmation
# Number of consecutive frames below EAR threshold to confirm blink
# Lower = faster response but more false positives
# Higher = more accurate but slower response
# Recommended: 2-3 frames
BLINK_FRAMES = 2

# Double Blink Time Window (seconds)
# Maximum time between two blinks to count as double blink
# Lower = must blink faster (harder)
# Higher = easier to trigger double blink
# Recommended: 0.8 - 1.5 seconds
DOUBLE_BLINK_WINDOW = 1.0

# Head Turn Threshold (degrees)
# Minimum head rotation angle to trigger turn gesture
# Lower = easier to trigger (more sensitive)
# Higher = requires more pronounced head turn
# Recommended: 15 - 25 degrees
HEAD_TURN_THRESHOLD = 20

# Head Turn Center Threshold (degrees)
# Maximum angle considered "center" position
# Used to reset turn gesture flag
# Recommended: 8 - 12 degrees
HEAD_CENTER_THRESHOLD = 10

# Stare Duration (seconds)
# Time without blinking to trigger shutdown warning
# Recommended: 5 - 10 seconds
STARE_DURATION = 8.0

# Idle Timer Reset Threshold (degrees)
# Head movement above this angle resets idle timer
# Prevents shutdown during natural head wobble
# Recommended: 12 - 18 degrees
IDLE_RESET_THRESHOLD = 15


# ============================================================================
# HARDWARE CONFIGURATION
# ============================================================================

# Serial Port Settings
SERIAL_PORT = "COM2"           # Virtual serial port for SimulIDE
SERIAL_BAUDRATE = 115200       # Baud rate (must match SimulIDE)
SERIAL_TIMEOUT = 1             # Timeout in seconds

# LED Matrix Configuration
MATRIX_COLUMNS = 32            # 8x32 LED matrix
MATRIX_ROWS = 8

# OLED Display Configuration
OLED_STYLE = 4                 # Display style (1-4)


# ============================================================================
# CAMERA CONFIGURATION
# ============================================================================

# Camera Index
CAMERA_INDEX = 0               # 0 = default camera, 1 = external, etc.

# MediaPipe Face Mesh Settings
MEDIAPIPE_MAX_FACES = 1        # Maximum number of faces to detect
MEDIAPIPE_REFINE_LANDMARKS = True  # Enable iris landmark refinement
MEDIAPIPE_MIN_DETECTION_CONFIDENCE = 0.5  # Detection confidence threshold
MEDIAPIPE_MIN_TRACKING_CONFIDENCE = 0.5   # Tracking confidence threshold


# ============================================================================
# UI CONFIGURATION
# ============================================================================

# Window Settings
WINDOW_TITLE = "Gesture Automation Dashboard"
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 800

# Video Canvas Settings
VIDEO_WIDTH = 640
VIDEO_HEIGHT = 480

# Hardware Simulation Box Size
HARDWARE_BOX_WIDTH = 150
HARDWARE_BOX_HEIGHT = 150

# Update Loop Interval (milliseconds)
UPDATE_INTERVAL = 10           # 10ms = ~100 FPS

# Color Theme (Dark Cyberpunk)
COLOR_BACKGROUND = '#1e1e1e'   # Dark grey background
COLOR_PANEL = '#2d2d2d'        # Panel background
COLOR_ACCENT = '#00ff00'       # Green accent (neon)
COLOR_WARNING = '#ffff00'      # Yellow warning
COLOR_ERROR = '#ff0000'        # Red error
COLOR_INFO = '#00aaff'         # Blue info
COLOR_TEXT = '#ffffff'         # White text


# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================

# MySQL Connection (from .env file)
DB_HOST = 'localhost'
DB_USER = 'root'
DB_DATABASE = 'gesture_db'
# DB_PASSWORD loaded from .env via python-dotenv


# ============================================================================
# ANALYTICS CONFIGURATION
# ============================================================================

# Data History Lengths
EAR_HISTORY_LENGTH = 50        # Number of EAR values to keep
GESTURE_HISTORY_LENGTH = 100   # Number of gestures to keep
GESTURES_PER_MINUTE_LENGTH = 10  # Minutes of gesture rate tracking

# Chart Settings
CHART_EAR_YLIMIT = 0.4         # Y-axis max for EAR chart
CHART_FIGURE_WIDTH = 3         # inches
CHART_FIGURE_HEIGHT = 2        # inches


# ============================================================================
# GESTURE ACTIONS CONFIGURATION
# ============================================================================

# Connection Flash Duration (seconds)
CONNECTION_FLASH_DURATION = 1.0

# Shutdown Confirmation Delay (seconds)
SHUTDOWN_DELAY = 0.5

# Status Message Colors
STATUS_COLORS = {
    'INITIALIZING': COLOR_WARNING,
    'READY': COLOR_ACCENT,
    'ARMED': COLOR_ACCENT,
    'CONNECTED': COLOR_ACCENT,
    'WARNING': COLOR_ERROR,
    'SHUTDOWN': COLOR_ERROR,
    'IDLE_SAFE': COLOR_ACCENT,      # < 4 seconds
    'IDLE_CAUTION': COLOR_WARNING,  # 4-6 seconds
    'IDLE_DANGER': COLOR_ERROR      # > 6 seconds
}


# ============================================================================
# DEBUG CONFIGURATION
# ============================================================================

# Debug Output Flags
DEBUG_PRINT_BLINKS = True      # Print blink detection messages
DEBUG_PRINT_GESTURES = True    # Print gesture detection messages
DEBUG_PRINT_EAR = False        # Print EAR values (verbose!)
DEBUG_PRINT_HEAD_YAW = False   # Print head yaw values (verbose!)
DEBUG_PRINT_SERIAL = True      # Print serial commands


# ============================================================================
# FEATURE FLAGS
# ============================================================================

# Enable/Disable Features
ENABLE_DATABASE = True         # MySQL logging
ENABLE_CHARTS = True           # Matplotlib charts
ENABLE_HARDWARE = True         # Serial hardware control
ENABLE_GESTURE_HISTORY = True  # Track gesture history


# ============================================================================
# ADVANCED SETTINGS (Don't change unless you know what you're doing)
# ============================================================================

# MediaPipe Eye Landmark Indices
LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]

# Face Landmark Indices for Head Pose
NOSE_TIP_INDEX = 1
LEFT_EYE_CENTER_INDEX = 33
RIGHT_EYE_CENTER_INDEX = 263


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_idle_status_color(time_since_blink):
    """Get status color based on idle time"""
    if time_since_blink < 4.0:
        return STATUS_COLORS['IDLE_SAFE']
    elif time_since_blink < 6.0:
        return STATUS_COLORS['IDLE_CAUTION']
    else:
        return STATUS_COLORS['IDLE_DANGER']


def validate_config():
    """Validate configuration values"""
    errors = []
    
    # Validate thresholds
    if not (0.1 <= EYE_THRESHOLD <= 0.35):
        errors.append(f"EYE_THRESHOLD {EYE_THRESHOLD} out of range [0.1, 0.35]")
    
    if not (1 <= BLINK_FRAMES <= 5):
        errors.append(f"BLINK_FRAMES {BLINK_FRAMES} out of range [1, 5]")
    
    if not (10 <= HEAD_TURN_THRESHOLD <= 40):
        errors.append(f"HEAD_TURN_THRESHOLD {HEAD_TURN_THRESHOLD} out of range [10, 40]")
    
    if not (3 <= STARE_DURATION <= 15):
        errors.append(f"STARE_DURATION {STARE_DURATION} out of range [3, 15]")
    
    # Validate hardware
    if SERIAL_BAUDRATE not in [9600, 19200, 38400, 57600, 115200]:
        errors.append(f"SERIAL_BAUDRATE {SERIAL_BAUDRATE} not a standard baud rate")
    
    # Validate UI
    if WINDOW_WIDTH < 800 or WINDOW_HEIGHT < 600:
        errors.append(f"Window size too small: {WINDOW_WIDTH}x{WINDOW_HEIGHT}")
    
    if errors:
        print("⚠️  Configuration Validation Errors:")
        for error in errors:
            print(f"   - {error}")
        return False
    else:
        print("✅ Configuration validated successfully")
        return True


def print_config():
    """Print current configuration"""
    print("\n" + "="*60)
    print("📋 CURRENT CONFIGURATION")
    print("="*60)
    print("\n🎯 Gesture Detection:")
    print(f"   EYE_THRESHOLD: {EYE_THRESHOLD}")
    print(f"   BLINK_FRAMES: {BLINK_FRAMES}")
    print(f"   DOUBLE_BLINK_WINDOW: {DOUBLE_BLINK_WINDOW}s")
    print(f"   HEAD_TURN_THRESHOLD: {HEAD_TURN_THRESHOLD}°")
    print(f"   STARE_DURATION: {STARE_DURATION}s")
    print(f"   IDLE_RESET_THRESHOLD: {IDLE_RESET_THRESHOLD}°")
    
    print("\n🔧 Hardware:")
    print(f"   SERIAL_PORT: {SERIAL_PORT}")
    print(f"   SERIAL_BAUDRATE: {SERIAL_BAUDRATE}")
    print(f"   MATRIX_SIZE: {MATRIX_ROWS}x{MATRIX_COLUMNS}")
    
    print("\n📹 Camera:")
    print(f"   CAMERA_INDEX: {CAMERA_INDEX}")
    print(f"   MEDIAPIPE_MAX_FACES: {MEDIAPIPE_MAX_FACES}")
    
    print("\n🖥️  UI:")
    print(f"   WINDOW_SIZE: {WINDOW_WIDTH}x{WINDOW_HEIGHT}")
    print(f"   VIDEO_SIZE: {VIDEO_WIDTH}x{VIDEO_HEIGHT}")
    print(f"   UPDATE_INTERVAL: {UPDATE_INTERVAL}ms")
    
    print("\n🎨 Theme:")
    print(f"   BACKGROUND: {COLOR_BACKGROUND}")
    print(f"   ACCENT: {COLOR_ACCENT}")
    
    print("="*60 + "\n")


# ============================================================================
# AUTO-VALIDATION ON IMPORT
# ============================================================================

if __name__ == "__main__":
    print_config()
    validate_config()
