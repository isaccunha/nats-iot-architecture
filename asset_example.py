"""
IoT Asset Simulator (Chaos Engineering)
Simulates a Smart Camera publishing telemetry data to a NATS server via MQTT.
Intentionally injects corrupted data (20% of the time) to test the robustness 
of the Observer's validation middleware.
"""

from paho.mqtt.client import Client
from paho.mqtt.enums import CallbackAPIVersion
import json
import random
import time

# Configuration constants
NATS_SERVER = "demo.nats.io"
MQTT_PORT = 1883
# MQTT uses slashes for hierarchy, which NATS bridges to dot-separated subjects
NATS_SUBJECT = "assets/camera"

# Connecting to the NATS Server via the MQTT protocol
client = Client(callback_api_version=CallbackAPIVersion.VERSION2)
print(f"Connecting to NATS via MQTT on port {MQTT_PORT}...")
client.connect(NATS_SERVER, MQTT_PORT, 60)

# Start the background network loop
client.loop_start()

try:
    print("Starting chaos simulation. Press Ctrl+C to stop.")
    while True:
        # 1. Generate perfectly valid baseline data
        object_detected = random.choice(["car", "person", "bicycle", "motorbike", "scooter"])
        confidence = random.uniform(0.5, 1.0)
        timestamp = time.time()

        # 2. Chaos Engineering: 20% chance to corrupt the payload
        error_chance = random.randrange(100)
        if error_chance <= 20:
            error = random.choice(["object", "confidence", "timestamp"])
            
            # Inject schema-breaking values
            if error == "object":
                object_detected = 1          # Schema expects a string, not an int
            elif error == "confidence":
                confidence = -0.7            # Schema expects a value > 0.0
            elif error == "timestamp":
                timestamp = "saturday"       # Schema expects a float, not a string

        # 3. Assemble the payload dictionary
        camera_data = {
            "object": object_detected,
            "confidence": confidence,
            "timestamp": timestamp
        }

        # 4. Serialize and publish the payload to the network
        payload = json.dumps(camera_data)
        try:
            print(f"Publishing Data to subject (topic) {NATS_SUBJECT}: {payload}")
            info = client.publish(NATS_SUBJECT, payload)
            info.wait_for_publish()
            print("Message successfully published!")
            
            # Wait 2 seconds before the next reading
            time.sleep(2)
        except Exception as e:
            print(f"Error publishing message: {e}")

except KeyboardInterrupt:
    # Graceful shutdown triggered by the user
    print("\nStopping asset simulation...")
finally:
    # Clean up the MQTT connection
    client.loop_stop()
    client.disconnect()
    print("Disconnected safely.")