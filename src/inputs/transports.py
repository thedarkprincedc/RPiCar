BUS_TYPES = {
    0: "Unknown",
    1: "USB",
    2: "Bluetooth",
    3: "I2C",
    4: "SPI",
}


def get_bus_type_name(bus_type: int) -> str:
    return BUS_TYPES.get(bus_type, "Unknown")
