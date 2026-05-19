import socket
import cv2
import numpy as np
import mss
import struct
import threading
import pyautogui
import time
 
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
 
def input_listener(conn):
	buffer = ""
	try:
		while True:
			data = conn.recv(1024).decode('utf-8')
			if not data:
				break
			buffer += data
 
			while '\n' in buffer:
				command, buffer = buffer.split('\n', 1)
 
				if command.startswith("CLICK:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.click(x=x, y=y)
					print(f"Executed LClick at {x}, {y}")
 
				elif command.startswith("MOUSEDOWN:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.mouseDown(x=x, y=y)
 
				elif command.startswith("MOUSEUP:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.mouseUp(x=x, y=y)
 
				elif command.startswith("MOUSEMOVE:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.moveTo(x=x, y=y)
 
				elif command.startswith("HOVER:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.moveTo(x=x, y=y)
 
 
				elif command.startswith("RCLICK:"):
					coords = command.split(":")[1]
					x, y = map(int, coords.split(","))
					pyautogui.rightClick(x=x, y=y)
					print(f"Executed RClick at {x}, {y}")
 
				elif command.startswith("SCROLL:"):
					direction = int(command.split(":")[1])
					pyautogui.scroll(direction * 10)
 
				elif command.startswith("SPKEY:"):
					k = command.split(":")[1]
					pyautogui.press(k)
					print(f"Executed Keypress: {k}")
 
				elif command.startswith("KEY:"):
					k = command.split(":")[1]
					pyautogui.press(k)
					print(f"Executed Keypress: {k}")
	except Exception as e:
		print(f"Input listener stopped: {e}")
 
def start_server():
	while True:
		try:
			EC2_PUBLIC_IP = '52.90.154.161'
			PORT = 5000
			conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
			try:
				conn.connect((EC2_PUBLIC_IP, 5000)) 
				print(f"Connected to cloud Relay!")
			except ConnectionRefusedError:
				print("Connection Refused")
				return
 
			input_thread = threading.Thread(target=input_listener, args=(conn,))
			input_thread.daemon = True
			input_thread.start()
 
			with mss.MSS() as sct:
				monitor = sct.monitors[0]
 
				while True:
						loop_start= time.time()
						img = np.array(sct.grab(monitor))
 
						img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
						width = int(img_bgr.shape[1]* 0.5)
						height = int(img_bgr.shape[0]* 0.5)
						img_resized = cv2.resize(img_bgr, (width, height), interpolation=cv2.INTER_LINEAR)
 
						_, encoded_img = cv2.imencode('.jpg', img_resized, [cv2.IMWRITE_JPEG_QUALITY, 45])
						data = encoded_img.tobytes()
 
						size = len(data)
						conn.sendall(struct.pack(">L", size) + data)
 
						elapsed = time.time() - loop_start
						if elapsed < 0.05:
							time.sleep(0.05 - elapsed)
		except Exception as e:
			print(f"Connection closed:")
		finally:
			try: conn.close()
			except: pass
			time.sleep(3)
 
if __name__ == '__main__':
	start_server()