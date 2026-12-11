import json

class SerialTelemetry:
    def __init__(self):
        pass

    def ina219_info(self, serial_driver):
        """
        Gets information about the INA219, including the voltage and current power of the power supply.
        """
        command = {"T": 130}
        serial_driver.write(
            (json.dumps(command) + "\n").encode()
        )
        # roll = imu["r"]
        # pitch = imu["p"]
        # yaw = imu["y"]
        # temp = imu["temp"]
        # voltage = imu["v"]
        # left = imu["L"]
        # right = imu["R"]
        return serial_driver.read_json()

    
    def imu_info(self, serial_driver):
        """
        Obtains IMU information, including heading angle, geomagnetic field, acceleration, attitude, temperature, etc.
        """
        command = {"T": 126}
        serial_driver.write(
            (json.dumps(command) + "\n").encode()
        )
        # roll = imu["r"]
        # pitch = imu["p"]
        # yaw = imu["y"]

        # accel_x = imu["ax"]
        # accel_y = imu["ay"]
        # accel_z = imu["az"]

        # gyro_x = imu["gx"]
        # gyro_y = imu["gy"]
        # gyro_z = imu["gz"]

        # mag_x = imu["mx"]
        # mag_y = imu["my"]
        # mag_z = imu["mz"]

        # temperature = imu["temp"]
        return serial_driver.read_json()