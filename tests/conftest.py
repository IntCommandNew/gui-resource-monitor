"""Settings for all tests."""

import os

# Tests draw into memory, so no windows appear on the screen. This must
# be set before Qt starts.
os.environ["QT_QPA_PLATFORM"] = "offscreen"
