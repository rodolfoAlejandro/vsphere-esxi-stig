try:
    import tkinter as tk
except ImportError:
    raise SystemExit("tkinter is not available on this Python installation")

from gui import launch


def main():
    launch()


if __name__ == "__main__":
    main()