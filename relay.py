import socket
import threading

PORT = 5000

def forward_data(src, dst, direction_name):
    """Reads data from source and pushes it to destination."""
    try:
        while True:
            data = src.recv(4096)
            if not data: 
                print(f"[{direction_name}] Disconnected cleanly.")
                break
            dst.sendall(data)
    except Exception as e:
        print(f"[{direction_name}] Connection dropped: {e}")
    finally:
        # The moment ONE side fails, we aggressively close BOTH sockets.
        # This forces the other thread (which is stuck waiting for data) to wake up, crash, and clean itself up.
        try: src.close()
        except: pass
        try: dst.close()
        except: pass

def start_relay():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # This prevents the "Address already in use" error if the script restarts quickly
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server.bind(('0.0.0.0', PORT))
    server.listen(2)
    print(f"🚀 Cloud Relay listening on Port {PORT}...")

    while True:
        try:
            print("\n--- Waiting for new session ---")
            print("1. Waiting for Host (Ubuntu)...")
            host_conn, host_addr = server.accept()
            print(f"✅ Host connected: {host_addr}")

            print("2. Waiting for Viewer (Mac)...")
            viewer_conn, viewer_addr = server.accept()
            print(f"✅ Viewer connected: {viewer_addr}")

            print("🔗 Both connected! Starting stream...")

            # Spin up the two bidirectional threads
            host_to_viewer = threading.Thread(target=forward_data, args=(host_conn, viewer_conn, "Host->Viewer"))
            viewer_to_host = threading.Thread(target=forward_data, args=(viewer_conn, host_conn, "Viewer->Host"))

            host_to_viewer.start()
            viewer_to_host.start()

            # The main loop pauses here until BOTH threads die (meaning someone disconnected)
            host_to_viewer.join()
            viewer_to_host.join()

        except Exception as e:
            print(f"Relay critical error: {e}")
        finally:
            print("🧹 Cleaning up old connections and resetting...")
            try: host_conn.close() 
            except: pass
            try: viewer_conn.close() 
            except: pass

if __name__ == '__main__':
    start_relay()