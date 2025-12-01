# **ShadowNet – Offline ESP32 Local Chatroom**

ShadowNet is a fully offline, ESP32-based local communication system that allows multiple users to chat with each other **without the need for internet, routers, or external infrastructure**. The ESP32 acts as a **Wi-Fi Access Point, Web Server, and Message Coordinator**, hosting a complete browser-based chat interface accessible from any smartphone or laptop.

This project was developed for **22AIE204 – Computer Networks**.

---

## ⭐ **Features**

* 🛜 **Offline communication** — No internet, no router required
* 📡 **ESP32 Access Point Mode**
* 🌐 **Browser-based UI** (no app installation needed)
* 💬 **Real-time chat with auto-refresh** using lightweight HTTP polling
* 👥 **Online users list** with presence detection
* 🔔 **System alerts** when a user joins or leaves
* 📱 **Responsive UI** for mobile and desktop
* ⚡ **Low power, portable, deployable in remote environments**

---

## 🚀 **How It Works**

ShadowNet runs entirely on a single ESP32:

1. ESP32 starts its own **Wi-Fi network**
2. Hosts a **web interface** (`index.html`) stored in flash
3. Acts as an **HTTP server** handling:

   * `/api/register`
   * `/api/join`
   * `/api/message`
   * `/api/updates`
   * `/api/leave`
   * `/api/health`
4. Maintains an in-memory **message log**, **user list**, and **connection tracking**
5. Clients use **JavaScript polling** to fetch new messages every 2 seconds

Full server logic is implemented in **MicroPython** inside `main.py` .

---

## 📡 **Network Setup**

ESP32 AP credentials used:

```
SSID: ESP32_HUB_CHAT
Password: 12345678
```

After powering the ESP32:

1. Connect your device to *ESP32_HUB_CHAT*
2. Open:

   ```
   http://192.168.4.1/
   ```
3. Enter your name → Join the chatroom
4. Start messaging!

---

## 📂 **Project Structure**

```
/ShadowNet
│── index.html   → Front-end chat interface (HTML, CSS, JS)  :contentReference[oaicite:4]{index=4}
│── main.py      → MicroPython backend server logic          :contentReference[oaicite:5]{index=5}
│── SHADOWNET_REPORT.pdf → Detailed project documentation    :contentReference[oaicite:6]{index=6}
```

---

## 🧠 **Core Functionalities (Backend Logic)**

### ✔ User Registration

Each device receives a unique `conn_id` upon registering.

### ✔ Joining the Chat

Assigns username, sends system message:

```
<username> joined the chat
```

### ✔ Sending Messages

Messages are stored in memory (latest 100 preserved).

### ✔ Polling for Updates

Clients send:

```json
{ "conn_id": "c1", "last_msg_id": 20 }
```

ESP32 returns only *new* messages + updated user list.

### ✔ Leaving the Chat

A system message is broadcast:

```
<username> left the chat
```

---

## 🎨 **Frontend Features (index.html)**

* Real-time message display
* System message formatting
* Online users sidebar
* Connection status indicator
* Auto-scroll message window
* Input box with "Enter to send" support

All logic is handled with clean JavaScript, without any external libraries.

---

## 🛠 **Hardware Requirements**

* ESP32 Dev Board (any model supporting MicroPython)
* USB cable / Power bank
* Smartphones/Laptops with Wi-Fi capability

---

## 💡 **Use Cases**

ShadowNet can be deployed where traditional networks fail:

* Natural disasters
* Remote field research
* Military operations
* Expedition camps
* Offline events
* Classroom / IoT demos

---

## ⚠ Limitations (Current Version)

As noted in your project report:

* Supports ~5–8 stable users due to MicroPython memory limits
* No encryption (HTTP only)
* Wi-Fi range limited to ~15–25 meters
* Polling introduces slight latency
* Messages reset on reboot

---

## 🔮 Future Improvements

Suggested enhancements:

* WebSocket support
* End-to-end encryption
* Multi-ESP32 mesh network
* Persistent message storage
* Mobile app version
* GPS/sensor integration

---
