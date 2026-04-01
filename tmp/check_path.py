
import os
import platform

ext = ".exe" if platform.system() == "Windows" else ""
bin_path = os.path.abspath(
    os.path.join("fast_service", f"fast_svc{ext}")
)
print(f"Checking path: {bin_path}")
print(f"Exists: {os.path.exists(bin_path)}")
