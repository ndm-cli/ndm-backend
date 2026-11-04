from gunicorn.glogging import Logger


class ColoredLogger(Logger):
    def atoms(self, resp, req, environ, request_time):
        atoms = super().atoms(resp, req, environ, request_time)

        status = int(atoms["s"])
        if status < 300:
            color = "\033[32m"  # grün: 2xx
        elif status < 400:
            color = "\033[36m"  # cyan: 3xx
        elif status < 500:
            color = "\033[33m"  # gelb: 4xx
        else:
            color = "\033[31m"  # rot: 5xx

        atoms["s"] = f"{color}{status}\033[0m"
        return atoms
