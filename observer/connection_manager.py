import asyncio
import nats

class ConnectionManager:
    """
    Manages the asynchronous network connection to the NATS server.
    Abstracts the underlying protocol details away from the Observer and Validator.
    """

    def __init__(self, url):
        """
        Initializes the connection manager with the target server URL.
        
        Args:
            url (str): The NATS server address (e.g., 'demo.nats.io').
        """
        # Placeholder for the active connection object
        self.connection = None
        self.url = url

    async def connect(self):
        """
        Establishes the asynchronous connection to the NATS broker.
        """
        # Connect to the specified NATS server URL
        self.connection = await nats.connect(self.url)

    async def disconnect(self):
        """
        Gracefully closes the connection to the NATS broker to prevent memory leaks
        and lingering sockets.
        """
        await self.connection.close()

    async def subscribe(self, subject, callback):
        """
        Subscribes to a specific NATS subject and attaches a callback.
        
        Args:
            subject (str): The NATS subject to listen to (e.g., 'assets.camera').
            callback (coroutine): The async callback function to trigger on message arrival.
            
        Returns:
            Subscription: The NATS subscription object, used for unsubscribing later.
        """
        # Register the subject and the internal handler with the NATS client
        sub = await self.connection.subscribe(subject, cb=callback)
        return sub
    
    async def unsubscribe(self, sub):
        """
        Cancels an active subscription to stop receiving messages from a subject.
        
        Args:
            sub (Subscription): The NATS subscription object returned by the subscribe method.
        """
        # Tell the NATS server we no longer want messages for this specific subscription
        if sub:
            await sub.unsubscribe()