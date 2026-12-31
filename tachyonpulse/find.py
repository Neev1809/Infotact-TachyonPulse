"""Map a local listener to its process tree without exposing arguments."""
import psutil


def listeners(port):
    if not 1 <= port <= 65535:
        raise ValueError("Use a port from 1 to 65535.")
    try:
        connections = psutil.net_connections("tcp")
    except (psutil.Error, OSError, RuntimeError) as exc:
        raise ValueError("Cannot read the local TCP listener table. Check process permissions.") from exc
    owners = {c.pid for c in connections
              if c.pid and c.status == psutil.CONN_LISTEN and c.laddr.port == port}
    for pid in sorted(owners):
        yield f"Listener PID {pid}"
        try:
            children = psutil.Process(pid).children(recursive=True)
        except psutil.Error:
            yield "  Children unavailable"
            continue
        for child in children:
            yield f"  Child PID {child.pid}"
