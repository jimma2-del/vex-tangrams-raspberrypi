import asyncio

import websockets
import json

from .robot import Robot

import os
from dotenv import load_dotenv

load_dotenv()
ID = os.getenv("ID")
HOSTNAME = os.getenv("HOSTNAME")
PORT = os.getenv("PORT", default=8000)

URI = f"ws://{HOSTNAME}:{PORT}/robots/ws/{ID}"

robot = Robot(ID)

async def handle_websocket():
    while True:
        try:
            print("Connecting to server...")

            async with websockets.connect(URI) as ws:
                robot.reset_clock_offset() # server may have rebooted since the last connection
                print("Connected!")
        
                async for msg in ws:
                    try:
                        event = json.loads(msg)
                    except ValueError:
                        print("Invalid action: malformed JSON")
                        continue
                    robot.set_action(event)
                    
        except (websockets.exceptions.ConnectionClosed, OSError) as e:
            print(f"Disconnected from server: {e}. Retrying in 3 seconds...")

        finally:
            robot.stop()
            
        await asyncio.sleep(3)

asyncio.run(handle_websocket())