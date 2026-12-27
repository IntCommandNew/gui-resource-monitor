"""Desktop app that monitors CPU, memory, disk, and network usage."""

import os

# NumPy's library for matrices, which the app does not need, starts a
# thread for each core and reserves about 30 MB of memory for each. This
# must be set before NumPy is imported for the first time.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
