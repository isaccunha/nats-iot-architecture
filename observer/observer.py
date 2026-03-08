import json
from observer.validator import Validator

class Observer:
    """
    Orchestrates the subscription, validation, and routing of IoT messages.
    Acts as a middleware between the raw network connection and the application logic.
    """

    def __init__(self, connection_manager):
        """
        Initializes the Observer with a connection manager and state dictionaries.
        
        Args:
            connection_manager: The instance managing the NATS network connection.
        """
        self.connection_manager = connection_manager
        
        # State dictionaries to manage the lifecycle of each subject
        self.subject_subscriptions = {}
        self.subject_validators = {}
        self.subject_callbacks = {}

    async def internal_handler(self, msg):
        """
        Internal callback triggered by the network layer when a message arrives.
        It decodes the payload, validates it against the strict schema, and 
        routes it to the user's callback if valid.
        
        Args:
            msg: The raw message object received from the NATS server.
        """
        subject = msg.subject
        data = msg.data.decode()
        
        # Retrieve the specific validator and callback for this subject
        validator = self.subject_validators.get(subject)
        callback = self.subject_callbacks.get(subject)
        
        # Failsafe: if the network delivered a message for an unmapped subject
        if not validator or not callback:
            print(f"Warning: Received message on unmapped subject '{subject}'.")
            return

        # Attempt to parse the raw string into a JSON dictionary
        try:
            payload = json.loads(data)
            is_valid, result = validator.validate(payload)
        except json.JSONDecodeError:
            print(f"Error: Failed to decode JSON payload on subject '{subject}'.")
            return
            
        # Route the data based on the validation result
        if is_valid:
            await callback(result)
        else:
            print(f"Validation Failed on subject '{subject}': {result}")
            print("-" * 30)
            
        return
    
    async def subscribe_subject(self, subject, schema, callback):
        """
        Registers a subject, builds its schema validator, and sets up the network subscription.
        
        Args:
            subject (str): The NATS subject to listen to (e.g., 'assets.camera').
            schema (dict): The JSON schema defining the strict rules for the payload.
            callback (coroutine): The async function to execute when valid data arrives.
        """
        # Instantiate and configure the validator for this specific subject
        validator = Validator()
        validator.build_schema(schema)
        
        # Store the validator and callback in memory
        self.subject_validators[subject] = validator
        self.subject_callbacks[subject] = callback
        
        # Ask the connection manager to subscribe to the network and route to our handler
        sub = await self.connection_manager.subscribe(subject, callback=self.internal_handler)
        self.subject_subscriptions[subject] = sub

    async def unsubscribe_subject(self, subject):
        """
        Gracefully removes a subscription and cleans up associated objects 
        to prevent memory leaks.
        
        Args:
            subject (str): The NATS subject to unsubscribe from.
        """
        sub = self.subject_subscriptions.get(subject)
        
        if sub:
            # Tell the network manager to drop the subscription
            await self.connection_manager.unsubscribe(sub)
            
            # Clear the memory from our state dictionaries
            self.subject_subscriptions.pop(subject, None)
            self.subject_validators.pop(subject, None)
            self.subject_callbacks.pop(subject, None)
            
            print(f"Successfully unsubscribed from subject '{subject}'.")
        else:
            print(f"Warning: Subject '{subject}' was not found in active subscriptions.")