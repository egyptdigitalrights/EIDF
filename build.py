import sys

from eidf.indexnow import ping
from eidf.render import build


if __name__ == "__main__":
    ping() if len(sys.argv) > 1 and sys.argv[1] == "ping" else build()
