import json
import asyncio
from observer.observer import Observer
from observer.connection_manager import ConnectionManager

async def message_handler(msg):
    """
    Asynchronous callback triggered when a completely valid message 
    passes the Observer's strict schema validation.
    
    Args:
        msg (dict): The clean, validated data payload.
    """
    print("Valid data received:")
    for key, value in msg.items():
        print(f"  {key}: {value}")
    print("-" * 30)

async def main():
    """
    Main execution loop for the consumer application.
    Loads the schema, connects to NATS, registers the subject, 
    and listens infinitely until interrupted.
    """
    # Load the strict business rules from the JSON schema
    with open("schema_example.json", "r") as f:
        schema = json.load(f)
 
    # Initialize the network manager with the NATS public demo server
    manager = ConnectionManager("demo.nats.io")
    await manager.connect()
    
    # Initialize the Observer middleware and subscribe to the camera subject
    observer = Observer(manager)
    await observer.subscribe_subject("assets.camera", schema, message_handler)
    
    print("Consumer active. Listening for messages...")
    
    # The infinite async loop that keeps the script alive
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        # Graceful shutdown triggered by Ctrl+C
        print("\nTurning off consumer...")
    finally:
        # Clean up subscriptions and network connections
        await observer.unsubscribe_subject("assets.camera")
        await manager.disconnect()

# Python entry point that starts the asyncio event loop
if __name__ == '__main__':
    asyncio.run(main())