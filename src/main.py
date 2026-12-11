
from state import State
from config import AppConfig
from inputs.controller_manager import ControllerManager
from motor_controllers.motor_controller_factory import MotorControllerFactory
from interfaces.serial_driver_factory import SerialDriverFactory
from interfaces.serial_display import SerialDisplay
from interfaces.serial_telemetry import SerialTelemetry
from interfaces.serial_motor import SerialMotor
from telemetry.publisher import TelemetryPublisher
from app_header import DisplayAppHeader
import time
import threading
import argparse

import logging
from logging_config import setup_logging


logger = logging.getLogger("main")

def serial_thread(state, lock, stop_event, config, refresh_rate = 0.02):
    serial_display = SerialDisplay()
    serial_telemetry = SerialTelemetry()
    serial_motor = SerialMotor()
    serial_display.reset()

    serial_driver = SerialDriverFactory.create(config.RPI_SERIAL_DRIVER)
    logger.info(f"Created {serial_driver.__class__.__name__} Port: {serial_driver.port} Baudrate: {serial_driver.baudrate}")

    motor_controller = MotorControllerFactory.create(config.RPI_MOTOR_CONTROLLER_TYPE)
    logger.info(f"Created MotorControllerType: {motor_controller.__class__.__name__}")

    last_display = time.monotonic()
    last_imu = 0
    last_ina = 0
    imu = None
    ina = None

    while not stop_event.is_set():
        ctrl = None
        with lock:
            if state.inputs and state.inputs[0] is not None:
                ctrl = state.inputs[0]     

        if ctrl:
            motors = motor_controller.process_controller_input(ctrl)  
            serial_motor.write_motor(motors["left"], motors["right"], serial_driver)
            
        now = time.monotonic()

        # IMU: ~10 Hz
        # if now - last_imu >= 0.1:
        #     imu = serial_telemetry.imu_info(serial_driver)
        
        #     last_imu = now

        # INA: ~10 Hz
        # if now - last_ina >= 0.1:
        #     ina = serial_telemetry.ina219_info(serial_driver)

        #     last_ina = now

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

def telemetry_thread(state, lock, stop_event, config, refresh_rate = 0.04):
    telemetryPublisher = TelemetryPublisher()
    while not stop_event.is_set():
        time.sleep(refresh_rate)

def initialize(debug=None):
    if debug is None:
        debug = AppConfig.DEBUG

    setup_logging(
        log_file="logs/main.log", 
        console_level=logging.DEBUG if debug else logging.INFO,
        log_to_file=True
    )
    
    state = State()
    lock = threading.Lock()
    stop_event = threading.Event()
    ctrlManager = ControllerManager(state, lock, stop_event)
    
    threads = [
        threading.Thread(target=ctrlManager.run),
        threading.Thread(
            target=serial_thread, 
            args=(state, lock, stop_event, AppConfig)
        ),
        threading.Thread(
            target=telemetry_thread, 
            args=(state, lock, stop_event, AppConfig)
        )
    ]

    for thread in threads:
        thread.start()

    try:
        while not stop_event.wait(1):
            pass
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    finally:
        stop_event.set()
        with ctrlManager.condition:
            ctrlManager.condition.notify_all()
        logger.info("Waiting for threads to stop...")
        for thread in threads:
            thread.join(timeout=5)

        logger.info("Car stopped")

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    DisplayAppHeader("rpicar")
    initialize(args.debug)   

if __name__ == "__main__":
    main()