from abc import ABC, abstractmethod


class BaseSerialDriver(ABC):
    @abstractmethod
    def write(self, data: bytes) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def read_json(self, timeout: float = 0.2) -> dict | None:
        pass
