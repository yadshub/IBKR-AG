import socketio
import time
import sys

# Initialize Socket.IO client
sio = socketio.Client()

@sio.event
def connect():
    print("✅ Connected to Dashboard Server")
    print("Requesting Data Update...")
    sio.emit('request_data_update')

@sio.event
def portfolio_update(data):
    print("\n✅ RECEIVED PORTFOLIO UPDATE EVENT")
    print("-" * 50)
    print(f"Timestamp: {data.get('timestamp')}")
    positions = data.get('positions', [])
    print(f"Position Count: {len(positions)}")
    
    if positions:
        print("\nSAMPLE POSITION [0]:")
        p = positions[0]
        # Print keys to verify data structure
        for k, v in p.items():
            if k == 'sparkline':
                 print(f"  {k}: [Array of {len(v)} items]")
            else:
                 print(f"  {k}: {v}")
    
    print("-" * 50)
    print("Disconnecting...")
    sio.disconnect()
    sys.exit(0)

@sio.event
def disconnect():
    print("Disconnected")

if __name__ == "__main__":
    try:
        sio.connect('http://localhost:5000')
        sio.wait()
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        sio.disconnect()
