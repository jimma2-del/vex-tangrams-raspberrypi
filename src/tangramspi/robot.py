import asyncio
import time

from gpiozero import Motor

class Robot:
    FAILSAFE_NS = 0.2e9 # time (ns) after which we will automatically stop the robot, 
        # in case of a bug with the server/connection

    def __init__(self, id):
        self.id = id

        self._server_clock_offset = None # minimum observed difference between 
            # time.monotonic_ns() on robot at receive time vs.
            # time.monotonic_ns() on server at send time (includes network latency)

        self._failsafe_call_later = None # asyncio loop.call_later on self.failsafe after action expires

        self._wheels = (
            Motor(forward=5, backward=6),
            Motor(forward=7, backward=8),
            Motor(forward=9, backward=10)
        )

    def reset_clock_offset(self):
        self._server_clock_offset = None

    def set_action(self, action):
        ## Ignore invalid actions

        if not isinstance(action, dict) or type(action.get('timestamp_ns')) is not int:
            return print("Invalid action: expected an integer timestamp")

        speeds = action.get('wheel_powers')

        if not isinstance(speeds, list) or len(speeds) != len(self._wheels):
            return print(f"Invalid action: expected {len(self._wheels)} wheel speeds")
            
        if not all(type(speed) in (int, float) and -1 <= speed <= 1 for speed in speeds):
            return print("Invalid action: wheel speeds must be numbers between -1 and 1")


        ## Update failsafe

        cur_cycle = time.monotonic_ns() 

        cur_clock_offset = cur_cycle - action['timestamp_ns']

        if self._server_clock_offset is None:
            self._server_clock_offset = cur_clock_offset
            return # ignore first command when server_clock_offset is unknown since its age is unknown

        if cur_clock_offset < self._server_clock_offset:
            self._server_clock_offset = cur_clock_offset

        sent_cycle = action["timestamp_ns"] + self._server_clock_offset
        remaining_valid_time = self.FAILSAFE_NS - (cur_cycle - sent_cycle)

        if remaining_valid_time <= 0:
            return  # discard stale command (keep in mind ws events always arive in order)

        self._cancel_failsafe()

        loop = asyncio.get_running_loop()
        self._failsafe_call_later = loop.call_later(remaining_valid_time / 1e9, self.failsafe)

        ## Set the actual action
        self._set_action(action)  

    def _set_action(self, action):
        print("Action:", action['wheel_powers'])

        # set wheel powers
        for wheel, speed in zip(self._wheels, action['wheel_powers']):
            wheel.value = speed

    def _cancel_failsafe(self):
        if self._failsafe_call_later is None: return

        self._failsafe_call_later.cancel()
        self._failsafe_call_later = None

    def stop(self):
        self._cancel_failsafe()

        print("Robot Stopped")

        for wheel in self._wheels:
            wheel.stop()

    def failsafe(self):
        print("Failsafe Triggered")
        self._failsafe_call_later = None
        self.stop()
