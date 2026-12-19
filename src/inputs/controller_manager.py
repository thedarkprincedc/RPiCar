import logging
import threading

from config import AppConfig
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
            DualSenseController,
            DualShockController,
            XboxController,
        ]

        self.discovery_thread = threading.Thread(
            target=self.discovery_loop,
            name="controller-discovery",
            daemon=True,
        )

        self.input_thread = threading.Thread(
            target=self.input_loop,
            name="controller-input",
            daemon=True,
        )

    def start(self):
        self.discovery_thread.start()
        self.input_thread.start()

    def run(self):
        self.start()
        try:
            self.discovery_thread.join()
            self.input_thread.join()
        except KeyboardInterrupt:
            raise

    def stop(self):
        logger.info("Stopping controller manager")

        with self.condition:
            self.condition.notify_all()

        for thread in (self.discovery_thread, self.input_thread):
            if thread.is_alive():
                thread.join(timeout=AppConfig.RPI_THREAD_JOIN_TIMEOUT)
                if thread.is_alive():
                    logger.error("%s did not stop cleanly", thread.name)

        self.handle_disconnect()
        logger.info("Controller manager stopped")

    def discovery_loop(self):
        while not self._stop_event.is_set():
            with self.condition:
                self.condition.wait_for(
                    lambda: not self.connected or self._stop_event.is_set()
                )

            if self._stop_event.is_set():
                break

            try:
                self.scan()
            except Exception:
                logger.exception("Controller discovery failed")

            with self.condition:
                self.condition.wait_for(
                    lambda: self.connected or self._stop_event.is_set(),
                    timeout=AppConfig.RPI_THREAD_CONTROLLER_DISCOVERY_RATE,
                )

    def input_loop(self):
        while not self._stop_event.is_set():
            with self.condition:
                self.condition.wait_for(
                    lambda: self.connected or self._stop_event.is_set()
                )

            if self._stop_event.is_set():
                break

            try:
                self.read_controller_input()
                inputs = self.get_states()
                primary = inputs[0] if inputs else None
                ctrl_type = (
                    self._controllers[0].__class__.__name__
                    if self._controllers
                    else None
                )

                with self._lock:
                    self._state.set_gamepad_input(primary, controller_type=ctrl_type)

            except ControllerDisconnected:
                logger.info("Controller disconnected")
                self.handle_disconnect()

            except Exception:
                logger.exception("Controller input failed")
                self.handle_disconnect()

    def scan(self):
        logger.debug("Scanning for controllers...")
        for controller_type in self._available_controllers:
            if self._stop_event.is_set():
                return False

            controllers = controller_type.scan()
            logger.debug("Scanned %s (%d found)", controller_type.__name__, len(controllers))

            for controller in controllers:
                if self._stop_event.is_set():
                    return False

                if controller.connect():
                    logger.info("Connected %s", controller_type.__name__)
                    self.register(controller)

                    with self._lock:
                        self._state.set_gamepad_input(
                            controller.get_state(),
                            controller_type=controller_type.__name__,
                        )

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
                if not controller.connect():
                    raise ControllerDisconnected("Controller failed to reconnect")
            else:
                controller.update()

    def get_states(self):
        return [controller.get_state() for controller in self._controllers]

    def handle_disconnect(self):
        self.disconnect_controllers()

        with self._lock:
            self._state.set_gamepad_input(None)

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
