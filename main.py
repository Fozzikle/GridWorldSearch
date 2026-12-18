"""Entry point for the GridWorldSearch tkinter app.

All application logic lives in ui/app.py; this module just constructs the
App and starts the tkinter mainloop.
"""

from ui.app import App


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()