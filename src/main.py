from state import State
from config import AppConfig
from inputs.controller_manager import ControllerManager
from motor_controllers.motor_controller_factory import MotorControllerFactory
from interfaces.serial_driver_factory import SerialDriverFactory
from interfaces.serial_display import SerialDisplay
from interfaces.serial_telemetry import SerialTelemetry
from interfaces.serial_motor import SerialMotor
from telemetry.publisher import TelemetryPublisher
from pyfiglet import Figlet
import time
import threading
import argparse
import queue
import logging
from logging_config import setup_logging

logger = logging.getLogger("main")
import os

# def imu_thread(state, lock, stop_event, config, refresh_rate = 0.1):
#     last_imu = 0
#     imu = None
#     # IMU: ~10 Hz
#     while not stop_event.is_set():
#         now = time.monotonic()
#         if now - last_imu >= 0.1:
#             imu = serial_telemetry.imu_info(serial_driver)
#             last_imu = now

#         time.sleep(refresh_rate)

# def ina219_thread(state, lock, stop_event, config, refresh_rate = 0.1):
#     last_ina = 0
#     ina = None
#     # INA: ~10 Hz
#     while not stop_event.is_set():
#         now = time.monotonic()
#         if now - last_ina >= 0.1:
#             ina = serial_telemetry.ina219_info(serial_driver)
#             last_ina = now
#         time.sleep(refresh_rate)

def process_display_updates(now):
    pass

def serial_thread(state, lock, stop_event, refresh_rate = AppConfig.RPI_THREAD_SERIAL_REFRESH_RATE):
    logger.info("Starting serial thread")
    serial_display = SerialDisplay()
    serial_telemetry = SerialTelemetry()
    serial_motor = SerialMotor()
    serial_display.reset()

    serial_driver = SerialDriverFactory.create(AppConfig.RPI_SERIAL_DRIVER_PORT, AppConfig.RPI_SERIAL_DRIVER_BAUDRATE)
    logger.info(f"Created {serial_driver.__class__.__name__} Port: {serial_driver.port} Baudrate: {serial_driver.baudrate}")

    motor_controller = MotorControllerFactory.create(AppConfig.RPI_MOTOR_CONTROLLER_TYPE)
    logger.info(f"Created MotorControllerType: {motor_controller.__class__.__name__}")

    #last_display = time.monotonic()

    while not stop_event.is_set():
        ctrl = None
        now = time.monotonic()

        # 1. Receive available serial messages

        # 2. Send motor commands at 50 Hz
        with lock:
            if state.inputs and state.inputs[0] is not None:
                ctrl = state.inputs[0]     

        if ctrl:
            motors = motor_controller.process_controller_input(ctrl)  
            serial_motor.write_motor(motors["left"], motors["right"], serial_driver)

        # 3. Process display updates
        #process_display_updates(now)

        # 4. Schedule INA requests if needed



        # Display: ~2 Hz
        # if now - last_display >= 0.5:
        #     serial_display.process(serial_driver)
        #     last_display = now
#########
        # logger.debug(f"imu: {json.dumps(imu)}")
        # lines = [
        #     "RPiCar",
        #     "Waiting for ctrl",
        #     "Battery: 85%",
        #     "Speed: 0",
        # ]

        time.sleep(refresh_rate)
    serial_driver.close()
    logger.debug("Serial closed")

def telemetry_thread(state, lock, stop_event, refresh_rate = AppConfig.RPI_THREAD_TELEMETRY_REFRESH_RATE):
    logger.info("Starting telemetry thread")
    telemetryPublisher = TelemetryPublisher()
    while not stop_event.is_set():
        time.sleep(refresh_rate)

def initialize(debug=False):
    #serial_rx_queue = queue.Queue(maxsize=100)
    state = State()
    lock = threading.Lock()
    stop_event = threading.Event()

    # Initialize controller manager
    ctrlManager = ControllerManager(state, lock, stop_event)

    # Initialize and start threads for controller, serial, and telemetry management
    threads = [
        threading.Thread(
            target=ctrlManager.run,
            name="controller-manager-thread"
        ),
        threading.Thread(
            target=serial_thread, 
            args=(state, lock, stop_event),
            name="serial-thread"
        ),
        threading.Thread(
            target=telemetry_thread, 
            args=(state, lock, stop_event),
            name="telemetry-thread"
        )
    ]

    for thread in threads:
        thread.start()

    try:
        while not stop_event.wait(1):
            pass
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        stop_event.set()
        with ctrlManager.condition:
            ctrlManager.condition.notify_all()
        logger.info("Waiting for threads to stop...")
        for thread in threads:
            thread.join(timeout=AppConfig.RPI_THREAD_JOIN_TIMEOUT)
        logger.info("All threads stopped")
        logger.info("Process PID: %s", os.getpid())
        logger.info("Active threads: %s", threading.enumerate())

def render_app_header():
    figlet = Figlet(font='slant')
    print(f"{figlet.renderText(AppConfig.RPI_APP_NAME)}\nversion: {AppConfig.RPI_VERSION}\n")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--debug", 
        action="store_true", 
        default=AppConfig.DEBUG,
        help="Enable debug logging",
    )
    args = parser.parse_args()
    setup_logging(
        console_level=logging.DEBUG if args.debug else logging.INFO,
        log_to_file=True
    )
    render_app_header()
    initialize(args.debug)   

if __name__ == "__main__":
    main()