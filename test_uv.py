from pyinfra import host
from pyinfra.operations import uv, files, server
from pyinfra.facts.uv import UvVersion, UvTools, UvInstalledPythonsByVersion
from pyinfra.facts.files import File

# Display initial state
print(f"--- UV Facts Check ---")
print(f"UV Version: {host.get_fact(UvVersion)}")
tools = host.get_fact(UvTools)
print(f"Installed Tools: {list(tools.keys())}")
pythons = host.get_fact(UvInstalledPythonsByVersion)
print(f"Managed Pythons: {pythons}")
print(f"----------------------")

# 1. Tool Management
uv.tools(
    name="Ensure cowsay tool is installed",
    tools=["cowsay"],
    latest=True,  # Test upgrade_command path
)

# 2. Python Version Management
# Install a specific python version if not present
target_python = "3.12.0"
uv.pythons(
    name=f"Ensure Python {target_python} is installed",
    versions=[target_python],
    present=True,
)

# 3. Venv Management
venv_path = "/tmp/test_uv_venv"
uv.venv(
    name="Create a test venv",
    path=venv_path,
    python=target_python,
    seed=True, # Install pip/setuptools
)

# 4. Verification Logic
# Since facts are gathered before operations, we can't see the result of THIS run in the facts immediately.
# But we can verify if the previous run worked.

if "cowsay" in tools:
    print("SUCCESS: cowsay is detected in facts!")
else:
    print("INFO: cowsay not yet detected (expected on first run).")

if host.get_fact(File, path=f"{venv_path}/bin/activate"):
    print(f"SUCCESS: venv at {venv_path} exists!")
else:
    print(f"INFO: venv at {venv_path} not yet created (expected on first run).")
