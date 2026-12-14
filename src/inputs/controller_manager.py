# from inputs.controller_exceptions import ControllerDisconnected
# from inputs.controllers.dualsense_controller import DualSenseController
# from inputs.controllers.dualshock_controller import DualShockController
# from inputs.controllers.xbox_controller import XboxController
# from inputs.controllers.websocket_controller import WebSocketController
# import threading
# import logging

# logger = logging.getLogger("controller_manager")

# class ControllerManager:
#     def __init__(self, state, lock, stop_event):
#         self._state = state
#         self._lock = lock
#         self._stop_event = stop_event
#         self._controllers = []
#         self.condition = threading.Condition()
#         self.connected = False

#         self._available_controllers = [
#             #XboxController,
#             DualShockController,
#             DualSenseController,
#             #lambda: WebSocketController(state, lock, stop_event)
#         ]

#         self.discovery_thread = threading.Thread(
#             target=self.discovery_loop,
#             name="controller-discovery"
#         )

#         self.input_thread = threading.Thread(
#             target=self.input_loop,
#             name="controller-input"
#         )

#     def run(self):
#         self.discovery_thread.start()
#         self.input_thread.start()

#         self.discovery_thread.join()
#         self.input_thread.join()

#         try:
#             self.discovery_thread.join()
#             self.input_thread.join()
#         except KeyboardInterrupt:
#             raise

#     # def discovery_loop(self):
#     #     while not self._stop_event.is_set():
#     #         with self.condition:
#     #             while self.connected and not self._stop_event.is_set():
#     #                 self.condition.wait()

#     #         if self._stop_event.is_set():
#     #             break

#     #         self.scan()

#     #         with self.condition:
#     #             self.condition.wait(timeout=3)

#     def discovery_loop(self):
#         while not self._stop_event.is_set():

#             with self.condition:
#                 self.condition.wait_for(
#                     lambda: not self.connected or self._stop_event.is_set()
#                 )

#             if self._stop_event.is_set():
#                 break

#             try:
#                 self.scan()
#             except Exception:
#                 logger.exception("Controller discovery failed")

#             with self.condition:
#                 self.condition.wait_for(
#                     lambda: self.connected or self._stop_event.is_set(),
#                     timeout=3
#                 )

#     def input_loop(self):
#         while not self._stop_event.is_set():

#             # Wait until controller connects
#             with self.condition:
#                 self.condition.wait_for(
#                     lambda: self.connected or self._stop_event.is_set()
#                 )

#             if self._stop_event.is_set():
#                 break
                
#     def handle_disconnect(self):
#         with self.condition:
#             self.connected = False
#             self.condition.notify_all()
#             self._controllers = []

#         print("Controller disconnected")
    
#     def has_controller(self):
#         return len(self._controllers) > 0

#     def scan(self):
#         for controller_type in self._available_controllers:
#             controllers = controller_type.scan()
#             logger.info(f"Scanned {controller_type.__name__}")

#             for controller in controllers:
#                 if controller.connect():
#                     logger.info(f"Connected {controller_type.__name__}")
#                     self.register(controller)
#                     logger.info(f"Registered {controller.__class__.__name__}")

#                     with self.condition:
#                         self.connected = True
#                         self.condition.notify_all()
#                     return True

#         return False

#     def register(self, controller):
#         self._controllers.append(controller)

#     def read_controller_input(self):
#         for controller in self._controllers:
#             if not controller.is_connected():
#                 controller.connect()
#             else:
#                 controller.update()

#     def get_states(self):
#         return [
#             controller.get_state()
#             for controller in self._controllers
#         ]  



import threading
import logging

from inputs.controller_exceptions import ControllerDisconnected
from inputs.controllers.dualsense_controller import DualSenseController
from inputs.controllers.dualshock_controller import DualShockController
from inputs.controllers.xbox_controller import XboxController

logger = logging.getLogger("controller_manager")


class ControllerManager:
    def __init__(self, state, lock, stop_event):
        self._state = state
        self._lock = lock
        self._stop_event = stop_event

        self._controllers = []
        self.condition = threading.Condition()
        self.connected = False

        self._available_controllers = [
            XboxController,
            DualShockController,
            DualSenseController,
        ]

        self.discovery_thread = threading.Thread(
            target=self.discovery_loop,
            name="controller-discovery",
        )

        self.input_thread = threading.Thread(
            target=self.input_loop,
            name="controller-input",
        )

    def run(self):
        self.discovery_thread.start()
        self.input_thread.start()

        try:
            self.discovery_thread.join()
            self.input_thread.join()
        except KeyboardInterrupt:
            raise

    def stop(self):
        logger.info("Stopping controller manager")

        # Wake threads waiting on the condition
        with self.condition:
            self.condition.notify_all()

        # Wait for discovery and input threads
        for thread in (self.discovery_thread, self.input_thread):
            if thread.is_alive():
                thread.join(timeout=5)

                if thread.is_alive():
                    logger.error(
                        "%s did not stop",
                        thread.name,
                    )

        # Only release devices after their threads stop
        if not any(
            thread.is_alive()
            for thread in (self.discovery_thread, self.input_thread)
        ):
            self.disconnect_controllers()

        logger.info("Controller manager stopped")

    def discovery_loop(self):
        while not self._stop_event.is_set():

            with self.condition:
                self.condition.wait_for(
                    lambda: not self.connected
                    or self._stop_event.is_set()
                )

            if self._stop_event.is_set():
                break

            try:
                self.scan()
            except Exception:
                logger.exception("Controller discovery failed")

            with self.condition:
                self.condition.wait_for(
                    lambda: self.connected
                    or self._stop_event.is_set(),
                    timeout=3,
                )

    def input_loop(self):
        while not self._stop_event.is_set():

            with self.condition:
                self.condition.wait_for(
                    lambda: self.connected
                    or self._stop_event.is_set()
                )

            if self._stop_event.is_set():
                break

            try:
                self.read_controller_input()

                inputs = self.get_states()

                with self._lock:
                    self._state.inputs = inputs

            except ControllerDisconnected:
                logger.info("Controller disconnected")
                self.handle_disconnect()

            except Exception:
                logger.exception("Controller input failed")
                self.handle_disconnect()

    def scan(self):
        for controller_type in self._available_controllers:
            if self._stop_event.is_set():
                return False

            controllers = controller_type.scan()

            logger.debug("Scanned %s", controller_type.__name__)

            for controller in controllers:
                if self._stop_event.is_set():
                    return False

                if controller.connect():
                    logger.info(
                        "Connected %s",
                        controller_type.__name__,
                    )

                    self.register(controller)

                    with self.condition:
                        self.connected = True
                        self.condition.notify_all()

                    return True

        return False

    def register(self, controller):
        self._controllers.append(controller)

    def read_controller_input(self):
        for controller in self._controllers:
            if not controller.is_connected():
                controller.connect()
            else:
                controller.update()

    def get_states(self):
        return [
            controller.get_state()
            for controller in self._controllers
        ]

    def handle_disconnect(self):
        self.disconnect_controllers()

        with self.condition:
            self.connected = False
            self.condition.notify_all()

    def disconnect_controllers(self):
        controllers = self._controllers
        self._controllers = []

        for controller in controllers:
            try:
                controller.disconnect()
            except Exception:
                logger.exception("Failed to disconnect controller")
