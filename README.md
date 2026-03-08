# NATS IoT Architecture

A robust, object-oriented middleware built in Python to bridge IoT assets and consumers using **NATS** and **MQTT**. This library intercepts incoming telemetry data, validates it dynamically against strict JSON schemas, and ensures that only clean, verified data reaches your application's callbacks.

## Installation & Dependencies

To run this architecture, you need to install the following Python packages. We recommend using a virtual environment (`.venv`).

```bash
pip install nats-py paho-mqtt pandera pandas numpy
```

#### Why these dependencies?

- `nats-py`: The official asynchronous Python client for NATS. Used by our `Observer` to subscribe and listen to subjects in real-time.

- `paho-mqtt`: The MQTT client. Used by our simulated `Asset` to publish data, taking advantage of the NATS server's capability to natively bridge MQTT and NATS protocols.

- `pandera`, `pandas`, & `numpy`: The core engines of our `Validator`. They allow us to apply strict, complex business rules (like boundary checks and data coercion) dynamically from a JSON file.

---

## Architecture & Class Diagram

The core library is built with strict separation of concerns. The networking layer does not know about data validation, and the validation layer does not know about the network.

#### Class Diagram

```mermaid
classDiagram
    Observer *-- Validator
    Observer *-- ConnectionManager
    
    class ConnectionManager{
        +url : str
        +connection : nats.aio.client.Client
        +connect()
        +disconnect()
        +subscribe(subject, callback) : Subscription
        +unsubscribe(sub)
    }
    
    class Validator{
        +schema : DataFrameSchema
        +build_schema(schema_json: dict)
        +validate(payload: dict) : tuple
    }
    
    class Observer{
        +connection_manager : ConnectionManager
        +subject_subscriptions : dict
        +subject_validators : dict
        +subject_callbacks : dict
        +internal_handler(msg)
        +subscribe_subject(subject, schema, callback)
        +unsubscribe_subject(subject)
    }
```

#### Class Responsibilities:

1. `ConnectionManager`: Handles purely the infrastructure layer. Connects to the NATS server, registers subscriptions, and gracefully handles disconnections.
2. `Validator`: The rule engine. It takes a JSON dictionary, parses it into a Pandera `DataFrameSchema`, and validates incoming payloads. It handles missing keys, type mismatches, and specific constraints (e.g., `confidence > 0.0`).
3. `Observer`: The orchestrator. It manages the lifecycle of subjects. When a message arrives, the `internal_handler` decodes it, passes it to the `Validator`, and if (and only if) the data is valid, it triggers the user-defined `callback`.

---

## Examples & Message Flow

To demonstrate the resilience of this architecture, the examples employ **Chaos Engineering**.

We have a simulated Camera Asset that publishes data every 2 seconds. However, there is a **20% chance** that it will intentionally publish corrupted data (wrong types, impossible values, etc.). The Observer must block these bad payloads and only process the valid ones.

#### Sequence Diagram

```mermaid
sequenceDiagram
    participant Asset as Camera Asset (MQTT)
    participant NATS as NATS Broker
    participant Observer as Observer (NATS)

    Observer->>NATS: Connect & Subscribe to "assets.camera"
    loop Every 2 seconds
        Asset->>Asset: Generate Data (80% Valid, 20% Corrupted)
        Asset->>NATS: Publish to "assets/camera"
        NATS->>Observer: Route message transparently
        Observer->>Observer: validator.validate(payload)
        alt is_valid == True
            Observer->>Observer: Trigger message_handler(valid_data)
        else is_valid == False
            Observer->>Observer: Block data & Log "Faulty data"
        end
    end
```

#### 1. The Chaos Publisher (`asset_example.py`)

This script simulates a physical IoT camera. It connects to the NATS server using the MQTT protocol (demonstrating polyglot networking). It generates objects, confidence levels, and timestamps. When the 20% random chance hits, it corrupts a field (e.g., setting confidence to `-0.7` or object to `1`).

#### 2. The Smart Consumer (`use_example.py`)

This script is the application endpoint. It uses our custom library to listen to the network natively via NATS.
It loads the strict rules from `schema_example.json` and registers an asynchronous callback. If the `Asset` sends valid data, it prints it. If the `Asset` sends the corrupted data, the `Observer` silently catches the error and protects the callback from crashing.

#### How to Run the Demo:

1. Ensure your NATS server is running (or use `demo.nats.io` as configured).
2. Open a terminal and start the consumer:
```bash
python use_example.py
```
3. Open a second terminal and start the asset simulation:
```bash
python asset_example.py
```
4. Watch the consumer console block the faulty payloads while processing the valid ones.
