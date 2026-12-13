from functools import wraps

from fastapi.responses import JSONResponse


def swallow(fn):
    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValueError as error:
            return JSONResponse(status_code=400, content={"detail": str(error)})
        except LookupError:
            return JSONResponse(status_code=404, content={"detail": "Group not found"})
        except Exception:
            return JSONResponse(status_code=500, content={"detail": "something broke"})

    return inner
