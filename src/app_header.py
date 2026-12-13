from pyfiglet import Figlet
from importlib.metadata import version, PackageNotFoundError

def DisplayAppHeader(appName = None):
    if appName is not None: 
        __version__ = version(appName) or "unknown"
        f = Figlet(font='slant')
        t = f"{f.renderText('RPiCar')}\nversion: {__version__}\n\n"
        print(t)