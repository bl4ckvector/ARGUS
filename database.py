# Shim — re-exports everything from the argus.db package.
# Kept for backward compatibility with external scripts that do `import database`.
from argus.db import *  # noqa: F401, F403
