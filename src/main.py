import argparse
import logging
import socket
import threading
import time
from aiohttp import web

from config import AppConfig
from inputs.controller_manager import ControllerManager
from interfaces.serial_display import SerialDisplay
from interfaces.serial_driver_factory import SerialDriverFactory
from interfaces.serial_motor import SerialMotor
from interfaces.serial_telemetry import SerialTelemetry
from logging_config import setup_logging
from motor_controllers.motor_controller_factory import MotorControllerFactory
from server import create_app
from state import State
from web.camera import create_camera

logger = logging.getLogger("main")


def _get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def serial_thread(
    state: State,
    lock: threading.Lock,
    stop_event: threading.Event,
    serial_driver=None,
    driver_type: str | None = None,
    refresh_rate: float = AppConfig.RPI_THREAD_SERIAL_REFRESH_RATE,
    input_timeout: float = AppConfig.RPI_INPUT_TIMEOUT,
) -> None:
    """Real-time hardware control, telemetry polling, and OLED update loop."""
    logger.info("Starting serial thread")
    serial_display = SerialDisplay()
    serial_telemetry = SerialTelemetry()
    serial_motor = SerialMotor()
    serial_display.reset()

    if serial_driver is None:
        serial_driver = SerialDriverFactory.create(
            port=AppConfig.RPI_SERIAL_DRIVER_PORT,
            baudrate=AppConfig.RPI_SERIAL_DRIVER_BAUDRATE,
            driver_type=driver_type or AppConfig.RPI_SERIAL_DRIVER,
        )

    logger.info(
        "Created %s (port=%s, baudrate=%s)",
        serial_driver.__class__.__name__,
        serial_driver.port,
        serial_driver.baudrate,
    )

    with lock:
        active_drive_mode = state.drive_mode
    motor_controller = MotorControllerFactory.create(active_drive_mode)
    logger.info("Active motor controller: %s", motor_controller.__class__.__name__)

    local_ip = _get_local_ip()
    last_ina_poll = 0.0
    last_imu_poll = 0.0
    last_cpu_poll = 0.0
    last_display_update = 0.0
    last_motor_sent = (0.0, 0.0)
    last_heartbeat_stop = 0.0

    voltage: float | None = None
    battery_pct: float | None = None
    battery_current: float | None = None
    cpu_temp: float | None = None
    imu_data: dict = {}

    try:
        while not stop_event.is_set():
            now = time.monotonic()

            with lock:
                desired_mode = state.drive_mode
                ctrl, source = state.get_active_input(now=now, timeout=input_timeout)
                ctrl_connected = state.controller_connected
                ctrl_type = state.controller_type

            if desired_mode != active_drive_mode:
                try:
                    motor_controller = MotorControllerFactory.create(desired_mode)
                    active_drive_mode = desired_mode
                    logger.info("Switched motor controller to %s", active_drive_mode)
                except ValueError:
                    logger.warning("Ignoring invalid drive mode: %s", desired_mode)

            # 1. Compute and write motor commands (with disconnect/timeout failsafe)
            if ctrl is not None:
                motors = motor_controller.process_controller_input(ctrl)
                left, right = serial_motor.write_motor(
                    motors["left"], motors["right"], serial_driver
                )
                last_motor_sent = (left, right)
            else:
                left, right = 0.0, 0.0
                if last_motor_sent != (0.0, 0.0) or (now - last_heartbeat_stop) >= 0.5:
                    serial_motor.stop(serial_driver)
                    last_motor_sent = (0.0, 0.0)
                    last_heartbeat_stop = now

            # 2. Poll INA219 battery info (~2 Hz)
            if now - last_ina_poll >= 0.5:
                last_ina_poll = now
                try:
                    ina = serial_telemetry.ina219_info(serial_driver)
                    if isinstance(ina, dict) and "v" in ina:
                        voltage = float(ina["v"])
                        battery_pct = serial_telemetry.estimate_battery_percent(voltage)
                        if "i" in ina:
                            battery_current = float(ina["i"])
                except Exception:
                    logger.debug("INA219 telemetry poll failed", exc_info=True)

            # 3. Poll IMU sensor (~5 Hz)
            if now - last_imu_poll >= 0.2:
                last_imu_poll = now
                try:
                    imu = serial_telemetry.imu_info(serial_driver)
                    if isinstance(imu, dict) and any(k in imu for k in ("r", "p", "y")):
                        imu_data = {
                            "roll": imu.get("r"),
                            "pitch": imu.get("p"),
                            "yaw": imu.get("y"),
                        }
                except Exception:
                    logger.debug("IMU telemetry poll failed", exc_info=True)

            # 4. Read Pi CPU temperature (~0.5 Hz)
            if now - last_cpu_poll >= 2.0:
                last_cpu_poll = now
                cpu_temp = serial_telemetry.read_cpu_temperature()

            # 5. Update shared State & TelemetryState
            speed_percent = max(abs(left), abs(right)) * 100.0
            with lock:
                state.motors["left"] = left
                state.motors["right"] = right
                t = state.telemetry
                t.timestamp = time.time()
                t.battery_voltage = voltage
                t.battery_percent = battery_pct
                t.battery_current = battery_current
                t.controller_connected = ctrl_connected
                t.controller_type = ctrl_type
                t.active_source = source
                t.drive_mode = active_drive_mode
                t.left_motor = left
                t.right_motor = right
                t.speed_percent = speed_percent
                t.cpu_temperature = cpu_temp
                t.imu = dict(imu_data)

            # 6. Update OLED display (~2 Hz)
            if now - last_display_update >= 0.5:
                last_display_update = now
                batt_line = (
                    f"Bat: {voltage:.1f}V {battery_pct:.0f}%"
                    if voltage is not None and battery_pct is not None
                    else "Bat: --"
                )
                ctrl_line = f"In: {source}"
                lines = [
                    f"{AppConfig.RPI_APP_NAME} {AppConfig.RPI_VERSION}",
                    f"IP: {local_ip}",
                    batt_line,
                    f"{ctrl_line} {speed_percent:.0f}%",
                ]
                serial_display.update(lines)
                serial_display.process(serial_driver)

            stop_event.wait(refresh_rate)
    finally:
        # Safety stop on thread exit
        try:
            serial_motor.stop(serial_driver)
        except Exception:
            logger.exception("Failed to send stop command during serial shutdown")
        try:
            serial_driver.close()
        except Exception:
            logger.exception("Failed to close serial driver")

        with lock:
            state.motors["left"] = 0.0
            state.motors["right"] = 0.0
            state.telemetry.left_motor = 0.0
            state.telemetry.right_motor = 0.0
            state.telemetry.speed_percent = 0.0
            state.telemetry.active_source = "none"

        logger.info("Serial thread stopped and motors zeroed")


APP_BANNER = r"""
    ____  ____  _ ______
   / __ \/ __ \(_) ____/___ ______
  / /_/ / /_/ / / /   / __ `/ ___/
 / _, _/ ____/ / /___/ /_/ / /
/_/ |_/_/   /_/\____/\__,_/_/
""".strip("\n")


def render_app_header() -> None:
    print(f"{APP_BANNER}\n\n{AppConfig.RPI_APP_NAME} v{AppConfig.RPI_VERSION}\n")


def run_unified(
    host: str = AppConfig.RPI_HOST,
    port: int = AppConfig.RPI_PORT,
    web_enabled: bool = AppConfig.RPI_WEB_ENABLED,
    camera_enabled: bool = True,
    camera_backend: str = AppConfig.RPI_CAMERA_BACKEND,
    serial_driver_type: str = AppConfig.RPI_SERIAL_DRIVER,
) -> None:
    """Launch RPiCar as a single unified process."""
    state = State(drive_mode=AppConfig.RPI_MOTOR_CONTROLLER_TYPE)
    lock = threading.Lock()
    stop_event = threading.Event()

    ctrl_manager = ControllerManager(state, lock, stop_event)
    hw_thread = threading.Thread(
        target=serial_thread,
        kwargs={
            "state": state,
            "lock": lock,
            "stop_event": stop_event,
            "driver_type": serial_driver_type,
        },
        name="serial-thread",
        daemon=True,
    )

    def start_workers(_app=None):
        ctrl_manager.start()
        hw_thread.start()

    def stop_workers(_app=None):
        stop_event.set()
        ctrl_manager.stop()
        if hw_thread.is_alive():
            hw_thread.join(timeout=AppConfig.RPI_THREAD_JOIN_TIMEOUT)
            if hw_thread.is_alive():
                logger.error("serial-thread did not stop cleanly")

    if not web_enabled:
        logger.info("Running RPiCar in headless mode (--no-web)")
        start_workers()
        try:
            while not stop_event.wait(0.5):
                pass
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            stop_workers()
        return

    camera = None
    if camera_enabled:
        camera = create_camera(
            backend=camera_backend,
            device=AppConfig.RPI_CAMERA_DEVICE,
            width=AppConfig.RPI_CAMERA_WIDTH,
            height=AppConfig.RPI_CAMERA_HEIGHT,
            fps=AppConfig.RPI_CAMERA_FPS,
            grayscale=AppConfig.RPI_CAMERA_GRAYSCALE,
        )

    app = create_app(
        state=state,
        lock=lock,
        stop_event=stop_event,
        camera=camera,
        config=AppConfig,
        on_start_workers=start_workers,
        on_stop_workers=stop_workers,
    )

    logger.info("Starting unified RPiCar server on http://%s:%d", host, port)
    web.run_app(
        app,
        host=host,
        port=port,
        shutdown_timeout=5.0,
        access_log=logging.getLogger("aiohttp.access"),
        access_log_format='%a "%r" %s %b "%{User-Agent}i"',
    )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RPiCar unified control & web server")
    parser.add_argument(
        "--debug",
        action="store_true",
        default=AppConfig.DEBUG,
        help="Enable debug logging",
    )
    parser.add_argument(
        "--host",
        default=AppConfig.RPI_HOST,
        help="Web server bind host",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=AppConfig.RPI_PORT,
        help="Web server port",
    )
    parser.add_argument(
        "--no-web",
        action="store_true",
        default=not AppConfig.RPI_WEB_ENABLED,
        help="Disable the web UI & WebRTC server (hardware controller only)",
    )
    parser.add_argument(
        "--no-camera",
        action="store_true",
        default=False,
        help="Disable camera capture and WebRTC streaming",
    )
    parser.add_argument(
        "--camera",
        default=AppConfig.RPI_CAMERA_BACKEND,
        choices=["auto", "picamera2", "av", "dummy"],
        help="Camera backend to use",
    )
    parser.add_argument(
        "--dummy-serial",
        action="store_true",
        default=False,
        help="Force DummySerialDriver instead of opening a real serial port",
    )
    return parser


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()

    setup_logging(
        console_level=logging.DEBUG if args.debug else logging.INFO,
        log_to_file=True,
    )
    render_app_header()

    run_unified(
        host=args.host,
        port=args.port,
        web_enabled=not args.no_web,
        camera_enabled=not args.no_camera,
        camera_backend=args.camera,
        serial_driver_type="dummy" if args.dummy_serial else AppConfig.RPI_SERIAL_DRIVER,
    )


if __name__ == "__main__":
    main()
