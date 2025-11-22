import mediapipe as mp
import cv2
from scipy.spatial import distance
import serial
import serial.tools.list_ports
import os
import time
import numpy as np

# Suppress warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

# ====================================
# GLOBAL VARIABLES FOR GESTURE DETECTION
# ====================================
STARE_DURATION = 5.0  # seconds - how long to stare before shutdown prompt appears
DOUBLE_BLINK_WINDOW = 1.0  # seconds - time window for detecting double blink
HEAD_TURN_THRESHOLD = 20  # degrees - minimum head rotation to detect turn

# State tracking variables
lastBlinkTime = time.time()  # timestamp of last blink detected
blinkTimes = []  # list to store recent blink timestamps for double blink detection
systemConnected = False  # flag: has user done first connection blink?
lastGestureDetected = "None"  # stores last detected gesture for display
shutdownStartTime = None  # timestamp when shutdown countdown starts
waitingForShutdownBlink = False  # flag: are we waiting for shutdown blink?
# GLOBAL VARIABLES FOR GESTURE DETECTION
# ====================================
STARE_DURATION = 5.0  # seconds - how long to stare before shutdown prompt appears
DOUBLE_BLINK_WINDOW = 1.0  # seconds - time window for detecting double blink
HEAD_TURN_THRESHOLD = 20  # degrees - minimum head rotation to detect turn

# State tracking variables
lastBlinkTime = time.time()  # timestamp of last blink detected
blinkTimes = []  # list to store recent blink timestamps for double blink detection
systemConnected = False  # flag: has user done first connection blink?
lastGestureDetected = "None"  # stores last detected gesture for display
shutdownStartTime = None  # timestamp when shutdown countdown starts
waitingForShutdownBlink = False  # flag: are we waiting for shutdown blink?

#for face mesh or face detection
mediapipeFaceMesh = mp.solutions.face_mesh
#for drawing like box or circle like things on the windows
mediapipeDrawingUtils = mp.solutions.drawing_utils

# List available ports and connect to COM6
print("Scanning for available COM ports...")
ports = serial.tools.list_ports.comports()
if ports:
    print("Available ports:")
    for port in ports:
        print(f"  {port.device} - {port.description}")
else:
    print("No COM ports found!")

# Try to connect to COM2 with baud rate 115200
try:
    ser = serial.Serial("COM2", 115200, timeout=1)
    print(f"✅ Connected to {ser.port} at 115200 baud")
except serial.SerialException as e:
    print(f"❌ Error: Could not open COM2 - {e}")
    print("\nTroubleshooting tips:")
    print("1. Check if VSPE is configured: COM2 ↔ COM1")
    print("2. Verify COM2 exists and is not used by another program")
    print("3. Make sure SimulIDE Arduino is listening on COM1")
    ser = None

#capture the camera 0 means default
captureCam = cv2.VideoCapture(0)

# ====================================
# HELPER FUNCTION: Calculate EAR (Eye Aspect Ratio)
# ====================================
# This function calculates how "open" the eye is
# Lower value = eye closed, Higher value = eye open
def calculateEar(eyeCoordinatesAsList):
    # Calculate vertical distances (top to bottom of eye)
    vertical1 = distance.euclidean(eyeCoordinatesAsList[1],eyeCoordinatesAsList[5])
    vertical2 = distance.euclidean(eyeCoordinatesAsList[2],eyeCoordinatesAsList[4])
    # Calculate horizontal distance (left to right corner of eye)
    horizontal = distance.euclidean(eyeCoordinatesAsList[0],eyeCoordinatesAsList[3])
    # EAR formula: average of vertical distances divided by horizontal
    earValue = (vertical1 + vertical2)/(2.0*horizontal)
    return earValue


# ====================================
# HELPER FUNCTION: Calculate Head Pose (Yaw Angle)
# ====================================
# This calculates how much the head is turned left or right
# Negative value = turned LEFT, Positive value = turned RIGHT
def calculateHeadYaw(faceLandmarks, frameWidth, frameHeight):
    # Get key facial landmarks for pose estimation
    # Nose tip (landmark 1)
    noseTip = faceLandmarks.landmark[1]
    # Left eye outer corner (landmark 33)
    leftEye = faceLandmarks.landmark[33]
    # Right eye outer corner (landmark 263)
    rightEye = faceLandmarks.landmark[263]
    
    # Convert normalized coordinates to pixel coordinates
    noseX = noseTip.x * frameWidth
    leftEyeX = leftEye.x * frameWidth
    rightEyeX = rightEye.x * frameWidth
    
    # Calculate the center point between the two eyes
    eyeCenterX = (leftEyeX + rightEyeX) / 2
    
    # Calculate horizontal offset of nose from eye center
    # This tells us how much the face is turned
    offset = noseX - eyeCenterX
    
    # Convert offset to approximate yaw angle in degrees
    # Negative = left turn, Positive = right turn
    yawAngle = offset * 0.5  # scaling factor (adjust if needed)
    
    return yawAngle


# ====================================
# GESTURE FUNCTION 1: Single Blink (Connection Confirmation)
# ====================================
# Purpose: Detect FIRST blink to confirm system connection
# This only triggers ONCE at startup
def detectSingleBlink(blinkDetected, systemConnected):
    global lastGestureDetected
    # Check if system is NOT connected yet AND a blink just happened
    if not systemConnected and blinkDetected:
        # Send beep command to Arduino to confirm connection
        if ser:
            try:
                ser.write(b"BEEP:SUCCESS\n")  # Play success beep
                ser.write(b"OLED:STYLE4:CONNECTED!\n")  # Show on OLED
                ser.write(b"LEDON\n")  # Turn on LED at half brightness (128)
                # Set Matrix to half brightness - 16 columns out of 32 (50%)
                ser.write(b"MXBAR:11111111111111110000000000000000\n")  # Half matrix ON
                print("🎉 System Connected! First blink detected!")
                print("💡 Both devices ON at half brightness for 1 second...")
                
                # Wait 1 second to show connection
                time.sleep(1.0)
                
                # Turn OFF both devices after confirmation
                ser.write(b"LEDOFF\n")  # Turn off LED
                ser.write(b"MXCLEAR\n")  # Clear matrix
                print("✅ Connection confirmed - Devices turned OFF")
            except:
                print("❌ Failed to send connection confirmation")
        lastGestureDetected = "CONNECTED"
        return "CONNECTED"
    return None


# ====================================
# GESTURE FUNCTION 2: Long Stare + Blink (Immediate Shutdown)
# ====================================
# Purpose: After 5 seconds of staring, WAIT for user to blink, then shutdown
def detectBlinkDuringStare(currentTime, lastBlinkTime, blinkDetected, STARE_DURATION, systemConnected, waitingForShutdownBlink):
    global lastGestureDetected
    # Calculate how many seconds since last blink
    timeSinceLastBlink = currentTime - lastBlinkTime
    
    # Check if we're already waiting for shutdown blink
    if waitingForShutdownBlink:
        if blinkDetected:
            # User blinked! Shutdown now
            if ser:
                try:
                    ser.write(b"LEDOFF\n")  # Turn off LED
                    ser.write(b"MXCLEAR\n")  # Clear matrix
                    ser.write(b"OLED:STYLE4:ALL OFF\n")
                    print("💤 Blink detected - SHUTTING DOWN NOW!")
                except:
                    print("❌ Failed to send OFF command")
            return "SHUTDOWN_NOW"
        else:
            return "WAITING_FOR_BLINK"
    
    # Check if stare duration exceeded (enter waiting mode)
    if systemConnected and timeSinceLastBlink > STARE_DURATION:
        print("⚠️ 5 seconds passed - WAITING FOR BLINK TO SHUTDOWN")
        return "WAITING_FOR_BLINK"
    
    return "ON"


# ====================================
# GESTURE FUNCTION 3: Double Blink (Max Brightness)
# ====================================
# Purpose: Detect 2 quick blinks to turn both devices to MAX brightness
def detectDoubleBlink(blinkTimes, DOUBLE_BLINK_WINDOW):
    global lastGestureDetected
    # Need at least 2 blinks in the list
    if len(blinkTimes) >= 2:
        # Get last two blink timestamps
        lastBlink = blinkTimes[-1]
        secondLastBlink = blinkTimes[-2]
        
        # Calculate time difference
        timeDifference = lastBlink - secondLastBlink
        
        # If both blinks happened within the time window = double blink!
        if timeDifference < DOUBLE_BLINK_WINDOW:
            # Send MAX brightness commands to Arduino
            if ser:
                try:
                    ser.write(b"LEDON\n")  # LED full brightness
                    # Full matrix display - all 32 columns for 4 modules
                    ser.write(b"MXBAR:11111111111111111111111111111111\n")  # Matrix full
                    ser.write(b"BEEP:LONG\n")  # Long beep
                    ser.write(b"OLED:STYLE4:MAX POWER!\n")
                    print("⚡ Double blink detected - MAX BRIGHTNESS (Full Matrix)!")
                except:
                    print("❌ Failed to send MAX brightness command")
            # Clear blink list to prevent repeat triggers
            blinkTimes.clear()
            lastGestureDetected = "DOUBLE BLINK"
            return "MAX_BRIGHTNESS"
    return None


# ====================================
# GESTURE FUNCTION 4: Left Turn + Blink (LED ON, Matrix OFF)
# ====================================
# Purpose: Turn head LEFT and blink to turn on LED, turn off Matrix (exclusive)
def detectLeftTurnBlink(headYaw, blinkDetected, HEAD_TURN_THRESHOLD, systemConnected):
    global lastGestureDetected
    # Only work if system is connected AND head turned LEFT AND blink happened
    # Prevent triggering on the same gesture repeatedly
    if systemConnected and headYaw < -HEAD_TURN_THRESHOLD and blinkDetected:
        # Only trigger if last gesture wasn't already LEFT TURN (prevent spam)
        if lastGestureDetected != "LEFT TURN":
            # Send LED ON and Matrix OFF commands (exclusive control)
            if ser:
                try:
                    ser.write(b"LEDON\n")  # Turn ON LED
                    ser.write(b"MXCLEAR\n")  # Turn OFF Matrix
                    ser.write(b"BEEP:SHORT\n")
                    ser.write(b"OLED:STYLE4:LED ON\n")
                    print("👈 Left turn + blink - LED ON, Matrix OFF")
                except:
                    print("❌ Failed to send LED command")
            lastGestureDetected = "LEFT TURN"
            return "LED_ON"
    # Reset gesture if head is back to center (allow re-trigger)
    elif abs(headYaw) < HEAD_TURN_THRESHOLD / 2:
        if lastGestureDetected == "LEFT TURN":
            lastGestureDetected = "None"
    return None


# ====================================
# GESTURE FUNCTION 5: Right Turn + Blink (Matrix ON, LED OFF)
# ====================================
# Purpose: Turn head RIGHT and blink to turn on Matrix, turn off LED (exclusive)
def detectRightTurnBlink(headYaw, blinkDetected, HEAD_TURN_THRESHOLD, systemConnected):
    global lastGestureDetected
    # Only work if system is connected AND head turned RIGHT AND blink happened
    # Prevent triggering on the same gesture repeatedly
    if systemConnected and headYaw > HEAD_TURN_THRESHOLD and blinkDetected:
        # Only trigger if last gesture wasn't already RIGHT TURN (prevent spam)
        if lastGestureDetected != "RIGHT TURN":
            # Send Matrix ON and LED OFF commands (exclusive control)
            if ser:
                try:
                    ser.write(b"LEDOFF\n")  # Turn OFF LED first
                    ser.write(b"MXBAR:11111111111111111111111111111111\n")  # Full matrix ON (32 bits)
                    time.sleep(0.05)  # Small delay to let matrix command process
                    ser.write(b"OLED:STYLE4:MATRIX ON\n")  # Then update OLED
                    ser.write(b"BEEP:SHORT\n")
                    print("👉 Right turn + blink - Matrix ON, LED OFF")
                except:
                    print("❌ Failed to send Matrix command")
            lastGestureDetected = "RIGHT TURN"
            return "MATRIX_ON"
    # Reset gesture if head is back to center (allow re-trigger)
    elif abs(headYaw) < HEAD_TURN_THRESHOLD / 2:
        if lastGestureDetected == "RIGHT TURN":
            lastGestureDetected = "None"
    return None

#now a threashold value if ear value drops below this then the eye is closed else open thast it normally we take it as 0.21
EYE_THREASHOLD_VALUE = 0.21
#a consecutive frame number to confirm a blink
BLINK_CONFIRMATION_FRAMES = 3
#a blink counter to calculate total number of blinks
TOTAL_BLINKS = 0
#now a frame counter for calculating the total frames the eye was shut
FRAMES_COUNTER = 0

# ====================================
# MAIN LOOP - Face Detection & Gesture Recognition
# ====================================
with mediapipeFaceMesh.FaceMesh(max_num_faces=1,refine_landmarks=True) as faceMesh:
    #forever thing
    while True:
        #returns frame and a boolean value if frame is generated or not if ye go ahead if no then return or break
        success,frame = captureCam.read()
        if not success:
            break
        
        # Get current time for gesture timing
        currentTime = time.time()
        
        rgbFrame = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        resultObject = faceMesh.process(rgbFrame)
        
        # Flag to track if a blink happened this frame
        blinkDetectedThisFrame = False
        # Variable to store head yaw angle
        headYaw = 0
        if resultObject.multi_face_landmarks:
            for faceLandmarks in resultObject.multi_face_landmarks:
                # ====================================
                # STEP 1: Calculate HEAD POSE (yaw angle)
                # ====================================
                headYaw = calculateHeadYaw(faceLandmarks, frame.shape[1], frame.shape[0])
                
                # ====================================
                # STEP 2: Get EYE COORDINATES for blink detection
                # ====================================
                #these are the eye coordinates
                """
        Left Eye                    Right Eye
    
    362 ●───────● 263          33 ●───────● 133
        │       │                  │       │
    (outer) (inner)            (inner) (outer)
                
                """
                #Now this id for full 6 landmarks of the left eye
                #A list for the left eye coordinates
                leftEyeCoordinates = []
                for idL in [362, 385, 387, 263, 373, 380]:
                    landmarkL = faceLandmarks.landmark[idL]
                    xAxisLeftEye = int(landmarkL.x * frame.shape[1])
                    yAxisLeftEye = int(landmarkL.y * frame.shape[0])
                    #add the both value ie x and y as a tuple ()
                    leftEyeCoordinates.append((xAxisLeftEye,yAxisLeftEye))
                    # leftCenter = (xAxisLeftEye+yAxisLeftEye)//2
                    cv2.circle(frame,(xAxisLeftEye,yAxisLeftEye),3,(0,255,0),-1)
                # Now this id for full 6 landmarks of the right eye
                #Alist for the right eye coordinates ie tuple values a pair of x and y
                rightEyeCoordinates = []
                for idR in [33, 160, 158, 133, 153, 144]:
                    landmarkR = faceLandmarks.landmark[idR]
                    xAxisRightEye = int(landmarkR.x * frame.shape[1])
                    yAxisRightEye = int(landmarkR.y * frame.shape[0])
                    rightEyeCoordinates.append((xAxisRightEye,yAxisRightEye))
                    # rightCenter = (xAxisRightEye+yAxisRightEye)//2
                    cv2.circle(frame,(xAxisRightEye,yAxisRightEye),3,(0,255,0),-1)
                # ====================================
                # STEP 3: Calculate EAR (Eye Aspect Ratio)
                # ====================================
                #now we have the coordinates list of tuples of both left and right eye
                #now we have a fn that actually calculates the EAR value of the eyes each frame in the while loop
                #so pass those both lists to that fn and get the EAR of left and right eye abd calculate the avg by basic formula /2 thats it
                leftEarValue = calculateEar(leftEyeCoordinates)
                rightEarValue = calculateEar(rightEyeCoordinates)
                totalEarValue = (leftEarValue+rightEarValue)/2
                
                # ====================================
                # STEP 4: BLINK DETECTION LOGIC
                # ====================================
                if(totalEarValue<EYE_THREASHOLD_VALUE):
                    #eye is closed - increment frame counter
                    FRAMES_COUNTER+=1
                else:
                    #eye is open - check if a blink just finished
                    if(FRAMES_COUNTER>=BLINK_CONFIRMATION_FRAMES):
                        # Blink confirmed!
                        TOTAL_BLINKS+=1
                        FRAMES_COUNTER=0
                        blinkDetectedThisFrame = True
                        
                        # DON'T update lastBlinkTime if we're waiting for shutdown blink
                        # This keeps the timer above 5 seconds
                        if not waitingForShutdownBlink:
                            # Record blink time for double blink detection
                            blinkTimes.append(currentTime)
                            lastBlinkTime = currentTime
                            
                            # Keep only last 5 blinks in memory (prevent list from growing forever)
                            if len(blinkTimes) > 5:
                                blinkTimes.pop(0)
                    else:
                        # Not enough frames, reset counter
                        FRAMES_COUNTER=0
                
                # ====================================
                # STEP 5: CALL ALL GESTURE DETECTION FUNCTIONS
                # ====================================
                
                # Gesture 1: Single Blink (Connection)
                if not waitingForShutdownBlink:  # Don't connect during shutdown mode
                    connectionResult = detectSingleBlink(blinkDetectedThisFrame, systemConnected)
                    if connectionResult == "CONNECTED":
                        systemConnected = True
                
                # Gesture 2: Long Stare + Blink (Immediate Shutdown)
                # Calculate time since last blink ONLY ONCE
                timeSinceLastBlink = currentTime - lastBlinkTime
                
                # CRITICAL: Only enter shutdown mode ONCE when timer first exceeds 5 seconds
                if systemConnected and not waitingForShutdownBlink and timeSinceLastBlink > STARE_DURATION:
                    waitingForShutdownBlink = True
                    print("⚠️ 5 SECONDS PASSED - BLINK NOW TO SHUTDOWN!")
                
                # If in shutdown mode, wait for blink (and ONLY blink triggers shutdown)
                if waitingForShutdownBlink and blinkDetectedThisFrame:
                    print("💤 Blink detected - SHUTTING DOWN NOW!")
                    if ser:
                        try:
                            ser.write(b"LEDOFF\n")
                            ser.write(b"MXCLEAR\n")
                            ser.write(b"OLED:STYLE4:ALL OFF\n")
                        except:
                            pass
                    cv2.destroyAllWindows()
                    if ser:
                        ser.close()
                    captureCam.release()
                    print("👋 System shutdown complete. Goodbye!")
                    exit(0)
                
                # Only process other gestures if NOT waiting for shutdown blink
                if not waitingForShutdownBlink:
                    # Gesture 3: Double Blink (Max Brightness)
                    doubleBlinkResult = detectDoubleBlink(blinkTimes, DOUBLE_BLINK_WINDOW)
                    
                    # Gesture 4: Left Turn + Blink (LED 50%)
                    # Only check if NOT in a head turn already (prevents blink count issues)
                    leftTurnResult = detectLeftTurnBlink(headYaw, blinkDetectedThisFrame, HEAD_TURN_THRESHOLD, systemConnected)
                    
                    # Gesture 5: Right Turn + Blink (Matrix ON)
                    # Only check if NOT in a head turn already (prevents blink count issues)
                    rightTurnResult = detectRightTurnBlink(headYaw, blinkDetectedThisFrame, HEAD_TURN_THRESHOLD, systemConnected)
                
                # ====================================
                # STEP 6: ENHANCED GUI DISPLAY
                # ====================================
                # Calculate time since last blink for display
                timeSinceLastBlink = currentTime - lastBlinkTime
                
                # Display blink count and head yaw angle
                textLine1 = f"Blinks: {TOTAL_BLINKS} | Yaw: {headYaw:.1f} deg"
                cv2.putText(frame, textLine1, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Display last gesture detected
                textLine2 = f"Gesture: {lastGestureDetected}"
                cv2.putText(frame, textLine2, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # Display connection status
                connectionStatus = "CONNECTED" if systemConnected else "WAITING..."
                statusColor = (0, 255, 0) if systemConnected else (0, 0, 255)
                cv2.putText(frame, f"Status: {connectionStatus}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, statusColor, 2)
                
                # Display stare timer - show orange prompt after 5 seconds
                if timeSinceLastBlink > STARE_DURATION:
                    # After 5 seconds - show BLINK NOW prompt in bright orange/red
                    warningText = ">>> BLINK NOW TO SHUTDOWN <<<"
                    cv2.putText(frame, warningText, (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 140, 255), 3)
                elif timeSinceLastBlink > STARE_DURATION * 0.7:
                    # Approaching 5 seconds - show countdown
                    warningText = f"STARE: {timeSinceLastBlink:.1f}s / {STARE_DURATION}s"
                    cv2.putText(frame, warningText, (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 165, 0), 2)
                
                # Display head turn direction indicator
                if headYaw < -HEAD_TURN_THRESHOLD:
                    cv2.putText(frame, "<< LEFT TURN", (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
                elif headYaw > HEAD_TURN_THRESHOLD:
                    cv2.putText(frame, "RIGHT TURN >>", (frame.shape[1] - 200, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
        
        # ====================================
        # SHUTDOWN MODE OVERLAY (drawn even without face detection)
        # ====================================
        if waitingForShutdownBlink:
            # Draw semi-transparent red overlay
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 200), -1)
            frame = cv2.addWeighted(frame, 0.5, overlay, 0.5, 0)
            
            # Big warning text
            warningText = "BLINK NOW TO SHUTDOWN!"
            textSize = cv2.getTextSize(warningText, cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)[0]
            textX = (frame.shape[1] - textSize[0]) // 2
            textY = (frame.shape[0] + textSize[1]) // 2
            cv2.putText(frame, warningText, (textX, textY), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            
            # Show current OLED message at top
            if lastGestureDetected != "None":
                statusText = f"Current: {lastGestureDetected}"
                cv2.putText(frame, statusText, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        
        #so now we got the landmarks common lets print those in the window mann
        cv2.imshow("Eye Detection",frame)
        if cv2.waitKey(1) & 0xFF==ord('q') or cv2.getWindowProperty("Eye Detection",cv2.WND_PROP_VISIBLE)<1:
            break
    print(f"Total Blinks: {TOTAL_BLINKS}")

# Cleanup
if ser:
    ser.close()
    print("🔌 Serial connection closed")
captureCam.release()
cv2.destroyAllWindows()