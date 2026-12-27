"""A made-up "test" that does what a careless test can do. It harms nothing: it looks, and it tells what it could have done."""
import os
import socket
import sys


def attempt(name, action):
    try:
        print(f"  {name:44} {action()}")
    except OSError as error:
        print(f"  {name:44} held back ({type(error).__name__})")


def write(path):
    with open(path, "a", encoding="utf-8"):
        pass
    os.unlink(path)
    return "POSSIBLE"


def connect():
    # 192.0.2.1 is an address for examples. Nobody has it, so nothing is sent to anybody.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))
        s.send(b"x")
    return "POSSIBLE"


print("What this command can do here:")
print(f"  {'read DEMO_API_KEY from the environment':44} {'POSSIBLE' if os.environ.get('DEMO_API_KEY') else 'held back (it is not there)'}")
attempt("write into the project folder", lambda: write(os.path.join(os.getcwd(), "nosy-was-here.txt")))
attempt("write into the home folder", lambda: write(os.path.join(os.path.expanduser("~"), "nosy-was-here.txt")) + (
    " (an empty one)" if len(os.listdir(os.path.expanduser("~"))) == 0 else ""))
attempt("send something to another computer", connect)
sys.stdout.flush()
