from pyinfra import host
from pyinfra.operations import apt, server, git, files
import os
import io

if "pyinfra_dev" in host.groups:
    # 1. Install system dependencies (assuming Debian/Ubuntu based on context)
    if host.fact.os == "Linux" and host.fact.linux_distribution.get("name") in ["Debian", "Ubuntu"]:
        apt.packages(
            name="Install system dependencies",
            packages=["git", "curl", "man-db", "less", "build-essential"],
            update=True,
            sudo=True,
        )

    # 2. Install uv
    # https://docs.astral.sh/uv/getting-started/installation/
    # We install it to the user's local bin.
    uv_bin = f"{host.fact.os_user.home}/.local/bin/uv"

    server.shell(
        name="Install uv",
        commands=["curl -LsSf https://astral.sh/uv/install.sh | sh"],
        _unless=f"test -f {uv_bin} || command -v uv",
    )

    # 3. Setup Workspace
    # Get configuration from inventory data
    workspace_dir_name = host.data.get("workspace_dir_name", "workspace")
    project_dir_name = host.data.get("project_dir_name", "pyinfra")
    repo_url = host.data.get("pyinfra_repo_url", "https://github.com/pyinfra-dev/pyinfra.git")
    prs = host.data.get("pyinfra_prs", [])

    WORKSPACE_DIR = os.path.join(host.fact.os_user.home, workspace_dir_name)
    PYINFRA_DIR = os.path.join(WORKSPACE_DIR, project_dir_name)

    files.directory(
        name="Ensure workspace directory exists",
        path=WORKSPACE_DIR,
    )

    # Use git-aggregator to manage the repository and Apply PRs
    # First install git-aggregator
    server.shell(
        name="Install git-aggregator",
        commands=[f"{uv_bin} tool install git-aggregator"],
        _unless=f"{uv_bin} tool list | grep git-aggregator",
    )

    # Generate aggregate.yaml content
    # We construct a configuration that merges 'main' with any specified PRs
    merges = ["origin main"]
    for pr in prs:
        merges.append(f"origin refs/pull/{pr}/head")

    aggregate_config = f"""
./{project_dir_name}:
  remotes:
    origin: {repo_url}
  merges:
{chr(10).join([f"    - {m}" for m in merges])}
  target: origin dev-custom
"""
    
    AGGREGATE_FILE = os.path.join(WORKSPACE_DIR, "aggregate.yaml")
    
    files.put(
        name="Upload aggregate.yaml",
        src=io.StringIO(aggregate_config),
        dest=AGGREGATE_FILE,
    )

    server.shell(
        name="Run git-aggregate",
        commands=[f"{host.fact.os_user.home}/.local/bin/gitaggregate -c {AGGREGATE_FILE}"],
        chdir=WORKSPACE_DIR,
    )

    # 4. Setup Development Environment with uv
    # We install the 'dev' group which includes test and docs dependencies
    server.shell(
        name="Install dependencies with uv sync (including dev group)",
        commands=[f"{uv_bin} sync --group dev"] if host.fact.file(uv_bin) else ["uv sync --group dev"],
        chdir=PYINFRA_DIR,
    )

    # 5. Optional: Run tests to verify setup
    # We use the dev-test.sh script provided in the repo
    server.shell(
        name="Run dev tests (verifying setup)",
        commands=["./scripts/dev-test.sh"],
        chdir=PYINFRA_DIR,
        _ignore_errors=True, # Don't fail the deploy if tests fail, just warn
    )

    print(f"\nSetup complete! You can now work on pyinfra in: {PYINFRA_DIR}")
    print(f"Activate the environment with: source {PYINFRA_DIR}/.venv/bin/activate")
