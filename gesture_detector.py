"""
Gesture Detector Module
Handles all computer vision and gesture recognition logic using MediaPipe
"""

import cv2
import mediapipe as mp
from scipy.spatial import distance
import time
from collections import deque


class GestureDetector:
    """Detects gestures using MediaPipe Face Mesh"""
    
    def __init__(self, ear_threshold=0.21, blink_frames=2, double_blink_window=1.0, 
                 head_turn_threshold=20, stare_duration=8.0):
        """Initialize gesture detection parameters"""
        # MediaPipe setup
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # OpenCV video capture
        self.cap = cv2.VideoCapture(0)
        
        # Detection thresholds
        self.EYE_THRESHOLD = ear_threshold
        self.BLINK_FRAMES = blink_frames
        self.DOUBLE_BLINK_WINDOW = double_blink_window
        self.HEAD_TURN_THRESHOLD = head_turn_threshold
        self.STARE_DURATION = stare_duration
        
        # State variables
        self.TOTAL_BLINKS = 0
        self.FRAMES_COUNTER = 0
        self.last_blink_time = time.time()
        self.blink_times = []
        self.system_connected = False
        self.last_gesture = "None"
        self.waiting_for_shutdown = False
        self.shutdown_start_time = None
        self.in_head_turn = False
        
        # Eye landmark indices for MediaPipe Face Mesh
        self.LEFT_EYE = [33, 160, 158, 133, 153, 144]
        self.RIGHT_EYE = [362, 385, 387, 263, 373, 380]
    
    def calculate_ear(self, eye_coords):
        """Calculate Eye Aspect Ratio (EAR) for blink detection"""
        vertical1 = distance.euclidean(eye_coords[1], eye_coords[5])
        vertical2 = distance.euclidean(eye_coords[2], eye_coords[4])
        horizontal = distance.euclidean(eye_coords[0], eye_coords[3])
        ear = (vertical1 + vertical2) / (2.0 * horizontal)
        return ear
    
    def calculate_head_yaw(self, landmarks, width, height):
        """Calculate head rotation angle (left/right turn)"""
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
    
    def process_frame(self):
        """
        Process one frame from camera and detect gestures
        Returns: (frame, gesture_data)
        gesture_data = {
            'type': str,  # 'CONNECTED', 'LEFT_TURN', 'RIGHT_TURN', 'DOUBLE_BLINK', etc.
            'ear': float,
            'head_yaw': float,
            'blink_detected': bool,
            'time_since_blink': float
        }
        """
        ret, frame = self.cap.read()
        if not ret:
            return None, None
        
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        gesture_data = {
            'type': None,
            'ear': 0.25,
            'head_yaw': 0,
            'blink_detected': False,
            'time_since_blink': 0,
            'waiting_for_shutdown': self.waiting_for_shutdown,
            'frame': frame
        }
        
        if not results.multi_face_landmarks:
            return frame, gesture_data
        
        face_landmarks = results.multi_face_landmarks[0]
        h, w, _ = frame.shape
        
        # Extract eye coordinates
        left_eye_coords = [(face_landmarks.landmark[i].x * w, 
                           face_landmarks.landmark[i].y * h) 
                          for i in self.LEFT_EYE]
        right_eye_coords = [(face_landmarks.landmark[i].x * w, 
                            face_landmarks.landmark[i].y * h) 
                           for i in self.RIGHT_EYE]
        
        # Calculate EAR
        left_ear = self.calculate_ear(left_eye_coords)
        right_ear = self.calculate_ear(right_eye_coords)
        avg_ear = (left_ear + right_ear) / 2
        gesture_data['ear'] = avg_ear
        
        # Store eye coords for visualization
        gesture_data['left_eye_coords'] = left_eye_coords
        gesture_data['right_eye_coords'] = right_eye_coords
        
        # Calculate head yaw
        head_yaw = self.calculate_head_yaw(face_landmarks, w, h)
        gesture_data['head_yaw'] = head_yaw
        
        current_time = time.time()
        blink_detected = False
        
        # Reset shutdown timer on significant head movement
        if abs(head_yaw) > 15:
            self.last_blink_time = current_time
        
        # Blink detection
        if avg_ear < self.EYE_THRESHOLD:
            self.FRAMES_COUNTER += 1
            print(f"📉 EAR: {avg_ear:.3f} (Counter: {self.FRAMES_COUNTER}/{self.BLINK_FRAMES})")
        else:
            if self.FRAMES_COUNTER >= self.BLINK_FRAMES:
                blink_detected = True
                self.TOTAL_BLINKS += 1
                self.last_blink_time = current_time
                self.blink_times.append(current_time)
                gesture_data['blink_detected'] = True
                print(f"✓ BLINK DETECTED #{self.TOTAL_BLINKS} - EAR: {avg_ear:.3f}")
            
            self.FRAMES_COUNTER = 0
        
        # Calculate time since last blink
        time_since_last_blink = current_time - self.last_blink_time
        gesture_data['time_since_blink'] = time_since_last_blink
        
        # GESTURE DETECTION LOGIC
        
        # 1. CONNECTION (first blink)
        if not self.system_connected and blink_detected:
            self.system_connected = True
            self.last_gesture = "CONNECTED"
            gesture_data['type'] = "CONNECTED"
            print("🎉 SYSTEM CONNECTED!")
            return frame, gesture_data
        
        # 2. SHUTDOWN DETECTION - Enter warning mode after 8s stare
        if self.system_connected and not self.waiting_for_shutdown:
            if time_since_last_blink > self.STARE_DURATION:
                self.waiting_for_shutdown = True
                self.shutdown_start_time = current_time
                gesture_data['type'] = "SHUTDOWN_WARNING"
                gesture_data['waiting_for_shutdown'] = True
                print("⚠️ 8 SECONDS STARE - BLINK TO SHUTDOWN OR STARE 8 MORE TO CANCEL!")
                return frame, gesture_data
        
        # 3. HANDLE SHUTDOWN MODE ACTIONS
        if self.waiting_for_shutdown:
            time_in_shutdown_mode = current_time - self.shutdown_start_time
            
            # Option 1: User blinks - EXECUTE SHUTDOWN
            if blink_detected:
                gesture_data['type'] = "SHUTDOWN"
                gesture_data['waiting_for_shutdown'] = False
                print("💤 SHUTDOWN BLINK DETECTED - CLOSING!")
                return frame, gesture_data
            
            # Option 2: User stares for ANOTHER 8 seconds - CANCEL SHUTDOWN
            elif time_in_shutdown_mode > self.STARE_DURATION:
                self.waiting_for_shutdown = False
                self.shutdown_start_time = None
                self.last_blink_time = current_time
                gesture_data['type'] = "SHUTDOWN_CANCELLED"
                gesture_data['waiting_for_shutdown'] = False
                print("✅ DOUBLE STARE - SHUTDOWN CANCELLED!")
                return frame, gesture_data
        
        # 4. NORMAL GESTURES (when connected and not in shutdown)
        if self.system_connected and not self.waiting_for_shutdown:
            
            # Check for double blink
            if len(self.blink_times) >= 2:
                if (self.blink_times[-1] - self.blink_times[-2]) < self.DOUBLE_BLINK_WINDOW:
                    self.blink_times.clear()
                    self.last_blink_time = current_time
                    gesture_data['type'] = "DOUBLE_BLINK"
                    print("⚡ DOUBLE BLINK - MAX POWER")
                    return frame, gesture_data
            
            # Check for head turns (toggle gestures)
            if not self.in_head_turn and head_yaw < -self.HEAD_TURN_THRESHOLD:
                self.in_head_turn = True
                self.last_blink_time = current_time
                gesture_data['type'] = "LEFT_TURN"
                print("← LEFT TURN")
                return frame, gesture_data
            
            elif not self.in_head_turn and head_yaw > self.HEAD_TURN_THRESHOLD:
                self.in_head_turn = True
                self.last_blink_time = current_time
                gesture_data['type'] = "RIGHT_TURN"
                print("→ RIGHT TURN")
                return frame, gesture_data
            
            # Reset turn flag when head returns to center
            if abs(head_yaw) < 10:
                self.in_head_turn = False
        
        return frame, gesture_data
    
    def is_connected(self):
        """Check if system is connected"""
        return self.system_connected
    
    def get_stats(self):
        """Get current detection statistics"""
        return {
            'total_blinks': self.TOTAL_BLINKS,
            'last_gesture': self.last_gesture,
            'system_connected': self.system_connected
        }
    
    def cleanup(self):
        """Release resources"""
        if self.cap:
            self.cap.release()
        self.face_mesh.close()
