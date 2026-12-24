import asyncio

import websockets
import json

from .robot import Robot

import os
from dotenv import load_dotenv

async def main():
    load_dotenv()
    robot_id = os.environ["ID"]
    hostname = os.environ["HOSTNAME"]
    port = os.getenv("PORT", default=8000)

    uri = f"ws://{hostname}:{port}/robots/ws/{robot_id}"

    robot = Robot(robot_id)

    await handle_websocket(uri, robot)

async def handle_websocket(uri, robot):
    while True:
        try:
            print("Connecting to server...")

            async with websockets.connect(uri) as ws:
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