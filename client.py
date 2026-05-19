import socket
import cv2
import numpy as np
import struct
import time

# --- Update these global variables ---
client_socket = None
mouse_pressed = False
drag_active = False
last_x, last_y = 0, 0
last_hover_x, last_hover_y = 0, 0

# --- The "Twitch" safety limits ---
DRAG_THRESHOLD = 10   # Requires 10 pixels of movement to trigger a drag
HOVER_THRESHOLD = 15  # Only send hover updates every 15 pixels to prevent network lag

def mouse_handler(event, x, y, flags, param):
    global client_socket, mouse_pressed, drag_active
    global last_x, last_y, last_hover_x, last_hover_y
    if client_socket is None: return
    
    real_x, real_y = x * 2, y * 2
    command = ""
    
    if event == cv2.EVENT_LBUTTONDOWN:
        mouse_pressed = True
        drag_active = False 
        last_x, last_y = real_x, real_y # Anchor the exact pixel where the click started
        
    elif event == cv2.EVENT_MOUSEMOVE:
        if mouse_pressed:
            # We are holding the button down. Is it a twitch, or a real drag?
            if not drag_active:
                if abs(real_x - last_x) > DRAG_THRESHOLD or abs(real_y - last_y) > DRAG_THRESHOLD:
                    # It's a real drag! Send the anchor down exactly where we started
                    command = f"MOUSEDOWN:{last_x},{last_y}\n"
                    drag_active = True
            else:
                # We are already actively dragging, update the position
                if abs(real_x - last_x) > DRAG_THRESHOLD or abs(real_y - last_y) > DRAG_THRESHOLD:
                    command = f"MOUSEMOVE:{real_x},{real_y}\n"
                    last_x, last_y = real_x, real_y
        else:
            # --- NEW: We are just hovering! Sync the remote cursor ---
            if abs(real_x - last_hover_x) > HOVER_THRESHOLD or abs(real_y - last_hover_y) > HOVER_THRESHOLD:
                command = f"HOVER:{real_x},{real_y}\n"
                last_hover_x, last_hover_y = real_x, real_y
                
    elif event == cv2.EVENT_LBUTTONUP:
        mouse_pressed = False
        if drag_active:
            command = f"MOUSEUP:{real_x},{real_y}\n"
            drag_active = False
        else:
            # If we never passed the drag threshold, it was just a normal click!
            command = f"CLICK:{last_x},{last_y}\n"

    elif event == cv2.EVENT_RBUTTONDOWN:
        command = f"RCLICK:{real_x},{real_y}\n"
        
    elif event == cv2.EVENT_MOUSEWHEEL:
        direction = 1 if flags > 0 else -1
        command = f"SCROLL:{direction}\n"
        
    if command:
        try:
            client_socket.sendall(command.encode('utf-8'))
        except Exception as e:
            print(f"Input send failed: {e}")

def start_viewer():
    while True:
        try:
            global client_socket
            EC2_PUBLIC_IP = '52.90.154.161'  # <-- Change this!
            PORT = 5000

            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            print(f"Connecting to Cloud Relay at {EC2_PUBLIC_IP}:{PORT}...")
            
            try:
                client_socket.connect((EC2_PUBLIC_IP, PORT))
                print("Connected! Receiving video feed...")
            except Exception as e:
                print(f"Failed to connect: {e}")
                return

            # Setup the OpenCV window and attach the mouse listener FIRST
            cv2.namedWindow('Python Remote Desktop')
            cv2.setMouseCallback('Python Remote Desktop', mouse_handler)

            payload_size = struct.calcsize(">L")
            data = b""
            while True:
                # 1. Receive frame size
                while len(data) < payload_size:
                    packet = client_socket.recv(4096)
                    if not packet: break
                    data += packet
                if len(data) < payload_size: break

                packed_msg_size = data[:payload_size]
                data = data[payload_size:]
                msg_size = struct.unpack(">L", packed_msg_size)[0]

                # 2. Receive image bytes
                while len(data) < msg_size:
                    packet = client_socket.recv(4096)
                    if not packet: break
                    data += packet

                frame_data = data[:msg_size]
                data = data[msg_size:]

                # 3. Decode and display
                img_array = np.frombuffer(frame_data, dtype=np.uint8)
                frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                if frame is not None:
                    cv2.imshow('Python Remote Desktop', frame)
                
                # 4. Keyboard Input Handling
                key = cv2.waitKey(1) & 0xFF
                if key != 255:  
                    if key == ord('q'): 
                        break
                    elif key in [8, 127]: # Mac Delete / Backspace
                        client_socket.sendall(b"SPKEY:backspace\n")
                    elif key == 13: # Enter/Return key
                        client_socket.sendall(b"SPKEY:enter\n")
                    elif key == 32: # Spacebar
                        client_socket.sendall(b"SPKEY:space\n")
                    else:
                        # Normal characters
                        command = f"KEY:{chr(key)}\n"
                        client_socket.sendall(command.encode('utf-8'))
        
        except Exception as e:
            print(f"Stream ended: {e}")
        finally:
            try:
                client_socket.close()
                cv2.destroyAllWindows()
                print("Viewer closed.")
            except: pass
            time.sleep(3)

if __name__ == '__main__':
    start_viewer()