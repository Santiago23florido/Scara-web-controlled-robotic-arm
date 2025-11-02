
---

## System Overview

### **Low-Level Control (MicroPython)**
Located in: `scara_control/`

The MicroPython code runs directly on the microcontroller (e.g., Raspberry Pi Pico) and performs:
- Real-time motor control using PWM
- Quadrature encoder reading with hardware interrupt routines
- Servo actuation for the end-effector
- Closed-loop **position and velocity control**
- Execution of autonomous control modes, including:
  - **Static Hold Mode**
  - **Manual Joint Control Mode**
  - **Homing Mode**
  - **Position Control Mode**
  - **Linear Trajectory Execution**
  - **Circular Trajectory Execution**
  - **Automated Routine Mode**

This layer ensures **precision**, stability, and direct actuator control.

---

### **High-Level Control (Arduino `.ino`)**
Located in: `scara_code/scara.ino`

The Arduino acts as the **interaction controller**, responsible for:
- Receiving user commands from the web interface via serial communication
- Sending mode change commands to the MicroPython controller
- Computing inverse kinematics when needed
- Forwarding cartesian or direct joint commands to the SCARA low-level control
- Managing and validating control state transitions

This layer coordinates the robot’s **behavioral logic** and communication.

---

## Web Interface
The web UI provides intuitive control over the SCARA robot.  
The interface includes buttons to select operating modes and a visual workspace panel.

### Key Control Modes Available in the Web UI:

| Mode | Description |
|------|-------------|
| **Static Mode** | Robot holds its current position with active control. |
| **Manual Mode** | Joint speeds are controlled manually. |
| **Position Control Mode** | The user sends target joint angles or Cartesian positions. |
| **Homing Mode** | The robot moves to its mechanical reference zero. |
| **Linear Trajectory Mode** | The arm follows a predefined straight-line path. |
| **Circular Trajectory Mode** | The arm follows a circular path in the workspace. |
| **Routine Mode** | Executes an automated demonstration sequence. |

### ✅ **Line Following Mode (Video Demo Included)**
The system includes a **Line Following Control Mode**, where the end-effector traces a predefined geometric path continuously.  
This behavior is demonstrated in the video included in this repository.

### ✅ **Cartesian Workspace Control (X-Y Selection Panel)**
The web interface features an **X-Y coordinate grid** that allows the user to directly select the desired end-effector position.

- Clicking a point on the grid calculates the corresponding joint angles through **inverse kinematics**.
- The position command is transmitted to the Arduino.
- The Arduino forwards the command to the low-level MicroPython controller for motion execution.

This provides **precise, intuitive end-effector control** without requiring knowledge of joint angles.

---

## Hardware Configuration
- 2 × DC motors with quadrature encoders (Joint 1 & Joint 2)
- 1 × Micro servo for end-effector tool control
- Motor drivers (H-bridge type)
- Raspberry Pi Pico → *Low-level motor + encoder + control algorithms*
- Arduino Uno/Nano → *High-level command handling + web communication*
- Node.js Web Server → *Browser control and serial bridge*

---

## Running the Web Control System

```bash
cd SCARA
npm install
node server.js
