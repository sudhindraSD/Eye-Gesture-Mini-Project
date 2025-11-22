"""
🔮 NEUROMANCER - Gesture Automation Dashboard
Refactored Main Application with Cyberpunk UI
"""

import customtkinter as ctk
import time

# Import configuration
import config

# Import modular components
from gesture_detector import GestureDetector
from hardware_controller import HardwareController
from gui_manager_cyberpunk import NeuromancerGUI as GUIManager

# Import database manager
try:
    from db_manager import GestureDB
    DB_AVAILABLE = True
except:
    DB_AVAILABLE = False
    print("⚠️ Database module not available - running without DB")


class GestureAutomationApp:
    """Main application orchestrator"""
    
    def __init__(self, root):
        """Initialize all components"""
        self.root = root
        
        # Initialize modules
        print("🚀 Initializing Gesture Automation Dashboard...")
        print(f"   Using config: EYE_THRESHOLD={config.EYE_THRESHOLD}, PORT={config.SERIAL_PORT}")
        
        # 1. GUI Manager
        print("   ├─ Loading GUI...")
        self.gui = GUIManager(root)
        print("   │  ✓ GUI created successfully")
        
        # 2. Gesture Detector
        print("   ├─ Initializing Computer Vision...")
        self.detector = GestureDetector(
            ear_threshold=config.EYE_THRESHOLD,
            blink_frames=config.BLINK_FRAMES,
            double_blink_window=config.DOUBLE_BLINK_WINDOW,
            head_turn_threshold=config.HEAD_TURN_THRESHOLD,
            stare_duration=config.STARE_DURATION
        )
        print("   │  ✓ Detector created successfully")
        
        # 3. Hardware Controller
        print("   ├─ Connecting to Hardware...")
        self.hardware = HardwareController(port=config.SERIAL_PORT, baudrate=config.SERIAL_BAUDRATE)
        
        # 4. Database Connection
        print("   └─ Setting up Database...")
        self.db = None
        if DB_AVAILABLE:
            self.db = GestureDB()
            if self.db.connect():
                # Load existing DB data into charts
                print("   │  ├─ Loading historical data...")
                self.gui.load_db_data(self.db)
                print("   │  └─ Historical data loaded")
        
        print("✅ System Ready!\n")
        
        # Application state
        self.running = True
        self.frame_count = 0
        self.shutdown_countdown = 0
        self.last_countdown_update = 0
        
        # Start main loop
        self.update()
    
    def update(self):
        """Main update loop - coordinates all modules"""
        if not self.running:
            return
        
        # 1. GET FRAME & DETECT GESTURES
        frame, gesture_data = self.detector.process_frame()
        
        if frame is None or gesture_data is None:
            print("⚠️ No frame/data from detector!")
            self.root.after(10, self.update)
            return
        
        print(f"📊 Frame OK, EAR: {gesture_data['ear']:.3f}, Gesture: {gesture_data['type']}")
        
        # Calculate countdown if in shutdown mode
        if gesture_data.get('waiting_for_shutdown', False):
            import time
            current_time = time.time()
            time_in_shutdown = current_time - self.detector.shutdown_start_time
            gesture_data['shutdown_countdown'] = config.STARE_DURATION - time_in_shutdown
        else:
            gesture_data['shutdown_countdown'] = 0
        
        # 2. UPDATE VIDEO DISPLAY
        stats = self.detector.get_stats()
        self.gui.update_video_frame(frame, gesture_data, stats)
        
        # 3. UPDATE METRICS
        stats = self.detector.get_stats()
        self.gui.update_metrics(
            stats['total_blinks'],
            stats['last_gesture'],
            gesture_data['ear']
        )
        
        # 4. UPDATE CHARTS (Throttled: Every 30 frames / ~1 sec)
        self.frame_count += 1
        if self.frame_count % 30 == 0:
            self.gui.update_charts(gesture_data['ear'], gesture_data['type'])
        
        # 5. HANDLE GESTURES
        if gesture_data['type']:
            self.handle_gesture(gesture_data)
        
        # 6. UPDATE IDLE TIMER STATUS & COUNTDOWN
        if self.detector.is_connected():
            time_since_blink = gesture_data['time_since_blink']
            
            # If in shutdown warning mode, show countdown
            if gesture_data.get('waiting_for_shutdown', False):
                # Calculate remaining time for shutdown cancellation
                import time
                current_time = time.time()
                time_in_shutdown = current_time - self.detector.shutdown_start_time
                remaining = config.STARE_DURATION - time_in_shutdown
                
                if remaining > 0:
                    # Update status bar
                    self.gui.update_status(f"🔴 STARE {remaining:.1f}s TO CANCEL (or BLINK to EXIT)", '#ff0000')
                    # Update OLED with countdown number
                    countdown_int = int(remaining) + 1
                    self.hardware.oled_display(f"STARE: {countdown_int}s")
                    self.gui.update_hardware_states(
                        self.hardware.get_led_status(),
                        self.hardware.get_matrix_pattern(),
                        f"STARE: {countdown_int}s"
                    )
                else:
                    self.gui.update_status("System: RESTARTING...", '#00ff00')
            elif time_since_blink > 4.0:
                color = config.get_idle_status_color(time_since_blink)
                self.gui.update_status(f"IDLE: {time_since_blink:.1f}s / {config.STARE_DURATION}s", color)
            else:
                self.gui.update_status("System: ARMED", config.COLOR_ACCENT)
        
        # Schedule next update
        self.root.after(config.UPDATE_INTERVAL, self.update)
    
    def handle_gesture(self, gesture_data):
        """Handle detected gestures and update hardware"""
        gesture_type = gesture_data['type']
        current_time = time.time()
        
        # Debounce beeps (min 0.3s between beeps - reduced for better responsiveness)
        if not hasattr(self, 'last_beep_time'):
            self.last_beep_time = 0
            
        can_beep = (current_time - self.last_beep_time) > 0.3
        time_since_last = current_time - self.last_beep_time
        print(f"   ├─ 🕐 Time since last beep: {time_since_last:.2f}s | Can beep: {can_beep}")
        
        print(f"🎯 Gesture: {gesture_type}")
        
        # Log to database
        if self.db:
            self.db.log_gesture(gesture_type, gesture_data['ear'])
            print(f"   └─ 💾 Logged to DB: {gesture_type} | EAR: {gesture_data['ear']:.3f}")
        
        # GESTURE ACTIONS
        
        if gesture_type == "CONNECTED":
            # Flash all hardware
            self.hardware.all_on()
            if can_beep:
                self.hardware.beep_success()
                self.last_beep_time = current_time
                print("   └─ 🔊 BEEP: SUCCESS")
            else:
                print("   └─ 🔇 BEEP: Debounced (too soon)")
            self.hardware.oled_display("CONNECTED!")
            self.gui.update_hardware_states(True, "1"*32, "CONNECTED!")
            self.gui.update_status("System: CONNECTED", '#00ff00')
            
            # Turn off after 1 second
            self.root.after(1000, lambda: self._clear_connection())
        
        elif gesture_type == "LEFT_TURN":
            # Toggle LED
            self.hardware.led_toggle()
            led_state = self.hardware.get_led_status()
            text = "LED ON" if led_state else "LED OFF"
            
            self.hardware.oled_display(text)
            if can_beep:
                self.hardware.beep_short()
                self.last_beep_time = current_time
                print("   └─ 🔊 BEEP: SHORT")
            else:
                print("   └─ 🔇 BEEP: Debounced (too soon)")
            
            self.gui.update_hardware_states(
                led_state,
                self.hardware.get_matrix_pattern(),
                text
            )
        
        elif gesture_type == "RIGHT_TURN":
            # Toggle Matrix
            self.hardware.matrix_toggle()
            matrix = self.hardware.get_matrix_pattern()
            text = "MATRIX ON" if matrix else "MATRIX OFF"
            
            self.hardware.oled_display(text)
            if can_beep:
                self.hardware.beep_short()
                self.last_beep_time = current_time
                print("   └─ 🔊 BEEP: SHORT")
            else:
                print("   └─ 🔇 BEEP: Debounced (too soon)")
            
            self.gui.update_hardware_states(
                self.hardware.get_led_status(),
                matrix,
                text
            )
        
        elif gesture_type == "DOUBLE_BLINK":
            # MAX POWER - turn everything on PERMANENTLY
            self.hardware.all_on()
            if can_beep:
                self.hardware.beep_long()
                self.last_beep_time = current_time
                print("   └─ 🔊 BEEP: LONG")
            else:
                print("   └─ 🔇 BEEP: Debounced (too soon)")
            self.hardware.oled_display("MAX POWER!")
            self.gui.update_hardware_states(True, "1"*32, "MAX POWER!")
            self.gui.update_status("System: MAX POWER MODE", '#ff00ff')
        
        elif gesture_type == "SHUTDOWN_WARNING":
            # Show warning - DO NOT shutdown yet, wait for blink or cancel
            self.shutdown_countdown = config.STARE_DURATION
            self.hardware.oled_display("BLINK TO EXIT")
            self.gui.update_hardware_states(
                self.hardware.get_led_status(),
                self.hardware.get_matrix_pattern(),
                "BLINK TO EXIT"
            )
            self.gui.update_status(f"🔴 STARE {config.STARE_DURATION:.0f}s TO CANCEL (or BLINK to EXIT)", '#ff0000')
        
        elif gesture_type == "SHUTDOWN_CANCELLED":
            # Cancel shutdown - flash all devices
            self.hardware.all_on()
            if can_beep:
                self.hardware.beep_short()
                self.last_beep_time = current_time
                print("   └─ 🔊 BEEP: SHORT")
            else:
                print("   └─ 🔇 BEEP: Debounced (too soon)")
            self.hardware.oled_display("CANCELLED!")
            self.gui.update_hardware_states(True, "1"*32, "CANCELLED!")
            self.gui.update_status("System: SHUTDOWN CANCELLED", '#00ff00')
            
            # Turn off after 1 second and return to ARMED
            self.root.after(1000, lambda: self._clear_connection())
        
        elif gesture_type == "SHUTDOWN":
            # Execute shutdown
            self.shutdown()
    
    def _clear_connection(self):
        """Clear connection flash"""
        self.hardware.all_off()
        self.hardware.oled_display("ARMED")
        self.gui.update_hardware_states(False, "", "ARMED")
    
    def shutdown(self):
        """Clean shutdown"""
        print("💤 Shutting down...")
        self.running = False
        
        # Show goodbye
        self.hardware.shutdown_sequence()
        self.gui.update_hardware_states(False, "", "GOODBYE")
        self.gui.update_status("System: SHUTTING DOWN", '#ff0000')
        
        # Cleanup after 1 second
        self.root.after(1000, self.cleanup)
    
    def cleanup(self):
        """Release all resources"""
        print("🧹 Cleaning up...")
        
        # Close detector
        if hasattr(self, 'detector'):
            self.detector.cleanup()
        
        # Close hardware
        if hasattr(self, 'hardware'):
            self.hardware.cleanup()
        
        # Close database
        if self.db:
            self.db.close()
        
        # Close GUI
        self.root.quit()
        self.root.destroy()
        
        print("✅ Goodbye!")


def main():
    """🚀 Entry point - Initialize Neuromancer Dashboard"""
    root = ctk.CTk()
    app = GestureAutomationApp(root)
    
    # Handle window close
    def on_closing():
        app.shutdown()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
