# 🔮 NEUROMANCER VISION SYSTEM
## Gesture-Controlled Hardware Automation Dashboard

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-green.svg)](https://mediapipe.dev/)
[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-Latest-purple.svg)](https://github.com/TomSchimansky/CustomTkinter)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A futuristic gesture recognition system that enables touchless control of hardware devices using facial landmarks and eye blink detection. Built with Computer Vision, Machine Learning, and modern UI design.

![System Architecture](https://img.shields.io/badge/Architecture-Modular-brightgreen)
![Status](https://img.shields.io/badge/Status-Active-success)

---

## 🎯 Features

- **Real-time Face Tracking:** 468 facial landmarks detection using MediaPipe
- **Gesture Recognition:**
  - Single Blink (Connection)
  - Double Blink (Max Power Mode)
  - Head Turn Left (LED Control)
  - Head Turn Right (Matrix Control)
  - Long Stare + Blink (Shutdown)
- **Cyberpunk UI:** Dark-themed dashboard with neon accents
- **Hardware Simulation:** SimulIDE integration via serial communication
- **Real-time Analytics:** EAR monitoring and gesture frequency charts
- **Database Logging:** MySQL persistent storage for gesture events

---

## 🖼️ Screenshots

### Main Dashboard
- Live video feed with HUD overlay
- Hardware status visualizations (Smart Bulb, LED Matrix, OLED)
- Real-time EAR chart and gesture frequency graphs

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- MySQL Server 8.0+
- Webcam
- SimulIDE (for hardware simulation)
- VSPE (Virtual Serial Port Emulator)

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/sudhindraSD/Eye-Gesture-Mini-Project.git
cd Eye-Gesture-Mini-Project
```

2. **Create virtual environment:**
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure MySQL:**
```bash
mysql -u root -p
CREATE DATABASE gesture_db;
```

5. **Create `.env` file:**
```bash
echo DB_PASSWORD=your_mysql_password > .env
```

6. **Configure Virtual Serial Ports:**
   - Install VSPE
   - Create pair: COM2 (Python) ↔ COM1 (SimulIDE)

7. **Run the application:**
```bash
python main_refactored.py
```

---

## 📁 Project Structure

```
Eye-Gesture-Mini-Project/
├── main_refactored.py          # Main application orchestrator
├── gesture_detector.py         # Computer vision & gesture recognition
├── gui_manager_cyberpunk.py   # UI rendering & visualizations
├── hardware_controller.py      # Serial communication handler
├── db_manager.py               # MySQL database operations
├── config.py                   # Configuration settings
├── blinkDetection.py           # Legacy blink detection (reference)
├── requirements.txt            # Python dependencies
├── PROJECT_DOCUMENTATION.md    # Comprehensive technical report
├── README.md                   # This file
└── .gitignore                  # Git ignore rules
```

---

## 🎮 How to Use

1. **Start the application** - Run `python main_refactored.py`
2. **Position your face** - 40-60cm from webcam
3. **Perform first blink** - System connects and beeps
4. **Control devices:**
   - **Turn head LEFT** → Toggle LED
   - **Turn head RIGHT** → Toggle LED Matrix
   - **Double blink** → Max power mode (all devices ON)
   - **Stare for 8 seconds + blink** → Shutdown

---

## ⚙️ Configuration

Edit `config.py` to adjust sensitivity:

```python
EYE_THRESHOLD = 0.21          # Blink sensitivity (0.15-0.25)
BLINK_FRAMES = 2              # Confirmation frames (1-5)
HEAD_TURN_THRESHOLD = 20      # Head turn angle (10-30°)
STARE_DURATION = 8.0          # Shutdown timer (3-15s)
```

---

## 🛠️ Technology Stack

| Category | Technology |
|----------|-----------|
| **Language** | Python 3.10+ |
| **Computer Vision** | OpenCV 4.10.0 |
| **ML Framework** | MediaPipe 0.10.14 |
| **GUI** | CustomTkinter |
| **Charts** | Matplotlib 3.9.2 |
| **Database** | MySQL 8.0+ |
| **Serial** | PySerial 3.5 |
| **Math** | NumPy, SciPy |

---

## 📊 System Architecture

```
Camera → MediaPipe → Gesture Detector → Main Orchestrator
                                            ├─→ Database Logger
                                            ├─→ Hardware Controller → SimulIDE
                                            └─→ GUI Manager → User
```

---

## 🎓 Use Cases

1. **Assistive Technology** - Control for individuals with mobility impairments
2. **Medical Interfaces** - Touchless equipment control in sterile environments
3. **Smart Home** - Gesture-based home automation
4. **Driver Monitoring** - Drowsiness detection and alertness tracking

---

## 🔮 Future Enhancements

- [ ] **Multithreading** - Decouple video processing from UI rendering
- [ ] **ESP32 Integration** - Migrate from SimulIDE to physical IoT devices
- [ ] **Advanced Gestures** - Eye winks, eyebrow raise, mouth open detection
- [ ] **Cloud Analytics** - AWS IoT integration for remote monitoring
- [ ] **Mobile App** - Flutter companion app for configuration
- [ ] **Voice Feedback** - Text-to-speech gesture announcements

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| **"No COM ports found"** | Configure VSPE: Create COM2↔COM1 pair |
| **Database connection failed** | Start MySQL: `net start MySQL` |
| **Low FPS** | Close background apps, reduce `MEDIAPIPE_MAX_FACES` |
| **False blinks** | Increase lighting, adjust `EYE_THRESHOLD` |

---

## 📝 Documentation

For detailed technical documentation, architecture diagrams, and implementation details, see:
- [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md) - Complete technical report

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Sudhindra SD**
- GitHub: [@sudhindraSD](https://github.com/sudhindraSD)

---

## 🙏 Acknowledgments

- **MediaPipe** by Google for facial landmark detection
- **CustomTkinter** by Tom Schimansky for modern UI components
- **SimulIDE** for hardware simulation environment
- Research paper: "Real-Time Eye Blink Detection using Facial Landmarks" (Soukupová & Čech, 2016)

---

## 📧 Contact

For questions or support, please open an issue in the GitHub repository.

---

**⭐ If you find this project useful, please give it a star!**
