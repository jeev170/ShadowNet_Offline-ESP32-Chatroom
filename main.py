import network
import socket
import json
import time
from machine import Pin

# ========= Wi-Fi AP CONFIG =========
AP_SSID = "ESP32_HUB_CHAT"
AP_PASSWORD = "12345678"   # 8+ chars required

# ========= GLOBAL STATE =========
chat_messages = []   # list of {username, message, timestamp, system}
connections = {}     # conn_id -> {"username": str or None, "last_seen": t}
conn_counter = 0

led = Pin(2, Pin.OUT)

# ========= WIFI AP MODE =========
def start_ap():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=AP_SSID, password=AP_PASSWORD, authmode=network.AUTH_WPA_WPA2_PSK)
    print("AP started:")
    print("  SSID:", AP_SSID)
    print("  PASSWORD:", AP_PASSWORD)
    print("  IP:", ap.ifconfig()[0])
    led.value(1)
    return ap.ifconfig()[0]

# ========= HTTP HELPERS =========
def parse_http_request(data):
    try:
        text = data.decode('utf-8')
        lines = text.split("\r\n")
        request_line = lines[0].split(" ")
        method = request_line[0]
        path = request_line[1]

        headers = {}
        body = ""
        empty_found = False
        for line in lines[1:]:
            if line == "" and not empty_found:
                empty_found = True
                continue
            if not empty_found:
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip().lower()] = v.strip()
            else:
                body += line

        return method, path, headers, body
    except Exception as e:
        print("Parse error:", e)
        return None, None, None, None

def http_response(status, content_type, body, cors=True):
    if isinstance(body, str):
        body_bytes = body.encode()
    else:
        body_bytes = body
    headers = "HTTP/1.1 " + status + "\r\n"
    if cors:
        headers += "Access-Control-Allow-Origin: *\r\n"
        headers += "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
        headers += "Access-Control-Allow-Headers: Content-Type\r\n"
    headers += "Content-Type: " + content_type + "\r\n"
    headers += "Content-Length: " + str(len(body_bytes)) + "\r\n"
    headers += "Connection: close\r\n\r\n"
    return headers.encode() + body_bytes

# ========= CHAT LOGIC =========
def add_system_message(text):
    global chat_messages
    msg = {
        "username": "SYSTEM",
        "message": text,
        "timestamp": time.time(),
        "system": True
    }
    chat_messages.append(msg)
    if len(chat_messages) > 100:
        chat_messages = chat_messages[-100:]

def add_user_message(username, text):
    global chat_messages
    msg = {
        "username": username,
        "message": text,
        "timestamp": time.time(),
        "system": False
    }
    chat_messages.append(msg)
    if len(chat_messages) > 100:
        chat_messages = chat_messages[-100:]

def handle_api_register(body):
    global conn_counter, connections
    conn_counter += 1
    conn_id = "c" + str(conn_counter)
    connections[conn_id] = {
        "username": None,
        "last_seen": time.time()
    }
    return {"success": True, "conn_id": conn_id}, "200 OK"

def handle_api_join(body):
    try:
        data = json.loads(body or "{}")
        conn_id = data.get("conn_id")
        username = data.get("username")

        if not conn_id or conn_id not in connections:
            return {"error": "Invalid conn_id"}, "400 Bad Request"
        if not username:
            return {"error": "Username required"}, "400 Bad Request"

        connections[conn_id]["username"] = username
        connections[conn_id]["last_seen"] = time.time()

        # System message: join
        add_system_message(f"{username} joined the chat")

        # prepare initial messages + user list
        users = [c["username"] for c in connections.values() if c["username"]]
        return {
            "success": True,
            "messages": chat_messages[-50:],
            "users": users,
            "msg_count": len(chat_messages)
        }, "200 OK"
    except Exception as e:
        print("join error:", e)
        return {"error": "Server error"}, "500 Internal Server Error"

def handle_api_message(body):
    try:
        data = json.loads(body or "{}")
        conn_id = data.get("conn_id")
        text = data.get("message", "").strip()

        if not conn_id or conn_id not in connections:
            return {"error": "Invalid conn_id"}, "400 Bad Request"
        if not text:
            return {"error": "Empty message"}, "400 Bad Request"

        username = connections[conn_id]["username"]
        if not username:
            return {"error": "User not joined"}, "400 Bad Request"

        add_user_message(username, text)
        connections[conn_id]["last_seen"] = time.time()
        return {"success": True}, "200 OK"
    except Exception as e:
        print("msg error:", e)
        return {"error": "Server error"}, "500 Internal Server Error"

def handle_api_updates(body):
    try:
        data = json.loads(body or "{}")
        conn_id = data.get("conn_id")
        last_id = int(data.get("last_msg_id", 0))

        if not conn_id or conn_id not in connections:
            return {"error": "Invalid conn_id"}, "400 Bad Request"

        connections[conn_id]["last_seen"] = time.time()

        # new messages from index last_id
        new_msgs = chat_messages[last_id:]
        users = [c["username"] for c in connections.values() if c["username"]]

        return {
            "messages": new_msgs,
            "users": users,
            "msg_count": len(chat_messages)
        }, "200 OK"
    except Exception as e:
        print("updates error:", e)
        return {"error": "Server error"}, "500 Internal Server Error"

def handle_api_leave(body):
    try:
        data = json.loads(body or "{}")
        conn_id = data.get("conn_id")
        if conn_id in connections:
            username = connections[conn_id].get("username")
            if username:
                add_system_message(f"{username} left the chat")
            del connections[conn_id]
        return {"success": True}, "200 OK"
    except Exception as e:
        print("leave error:", e)
        return {"error": "Server error"}, "500 Internal Server Error"

def handle_api_health():
    return {
        "status": "online",
        "users": len([c for c in connections.values() if c["username"]]),
        "messages": len(chat_messages)
    }, "200 OK"

# ========= STATIC FILE (index.html) =========
def load_index_html():
    try:
        with open("index.html", "r") as f:
            return f.read()
    except:
        # fallback minimal page
        return "<html><body><h3>ESP32 Chat UI missing index.html</h3></body></html>"

# ========= MAIN SERVER LOOP =========
def start_server():
    ip = start_ap()
    print("Open on phone: http://" + ip)

    index_html = load_index_html()

    addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(addr)
    s.listen(5)
    s.settimeout(0.1)
    print("HTTP server listening on port 80")

    while True:
        try:
            conn, remote = s.accept()
        except OSError:
            # no incoming connection
            time.sleep(0.05)
            continue

        try:
            conn.settimeout(2.0)
            data = conn.recv(2048)
            if not data:
                conn.close()
                continue

            method, path, headers, body = parse_http_request(data)
            if method is None:
                conn.close()
                continue

            # CORS preflight
            if method == "OPTIONS":
                resp = http_response("200 OK", "text/plain", "")
                conn.send(resp)
                conn.close()
                continue

            # ROUTES
            if method == "GET" and (path == "/" or path.startswith("/index")):
                resp = http_response("200 OK", "text/html; charset=utf-8", index_html, cors=False)

            elif method == "GET" and path == "/api/health":
                body_obj, status = handle_api_health()
                resp = http_response(status, "application/json", json.dumps(body_obj))

            elif method == "POST" and path == "/api/register":
                body_obj, status = handle_api_register(body)
                resp = http_response(status, "application/json", json.dumps(body_obj))

            elif method == "POST" and path == "/api/join":
                body_obj, status = handle_api_join(body)
                resp = http_response(status, "application/json", json.dumps(body_obj))

            elif method == "POST" and path == "/api/message":
                body_obj, status = handle_api_message(body)
                resp = http_response(status, "application/json", json.dumps(body_obj))

            elif method == "POST" and path == "/api/updates":
                body_obj, status = handle_api_updates(body)
                resp = http_response(status, "application/json", json.dumps(body_obj))

            elif method == "POST" and path == "/api/leave":
                body_obj, status = handle_api_leave(body)
                resp = http_response(status, "application/json", json.dumps(body_obj))

            else:
                resp = http_response("404 Not Found", "application/json",
                                     json.dumps({"error": "Not found"}))

            conn.send(resp)
            conn.close()

        except Exception as e:
            print("Request error:", e)
            try:
                conn.close()
            except:
                pass
            continue

# ========= ENTRY =========
start_server()
