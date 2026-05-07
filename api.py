# Shim — re-exports the FastAPI app from the argus.api package.
# Kept for backward compatibility with external scripts that do `from api import app`.
from argus.api import app  # noqa: F401
