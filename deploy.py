from pyinfra import host
from pyinfra.operations import apt, server, git, files, uv
from pyinfra.facts import server as server_facts, files as files_facts
import os
import io
import httpx
import sys

if "pyinfra_dev" in host.groups:
    # Get current user and home directory
    username = host.get_fact(server_facts.User)
    users = host.get_fact(server_facts.Users)
    user_home = users[username]["home"]

    # 1. Install system dependencies (assuming Debian/Ubuntu based on context)
    os_name = host.get_fact(server_facts.Os)
    linux_dist = host.get_fact(server_facts.LinuxDistribution)
    
    if os_name == "Linux" and linux_dist.get("name") in ["Debian", "Ubuntu"]:
        apt.update(
            name="Update apt cache",
            _sudo=True,
            _ignore_errors=True,
        )
        apt.packages(
            name="Install system dependencies",
            packages=["git", "curl", "man-db", "less", "build-essential"],
            update=False,
            _sudo=True,
        )

    # 2. Install uv
    # https://docs.astral.sh/uv/getting-started/installation/
    # We install it to the user's local bin.
    uv_bin = f"{user_home}/.local/bin/uv"

    if not host.get_fact(files_facts.File, path=uv_bin) and not host.get_fact(server_facts.Which, "uv"):
        server.shell(
            name="Install uv",
            commands=["curl -LsSf https://astral.sh/uv/install.sh | sh"],
        )

    # 3. Setup Workspace
    # Get configuration from inventory data
    repo = host.data.get("repo")
    prs = host.data.get("prs", [])
    github_token = host.data.get("github_token")
    
    if not repo:
        print("Error: 'repo' must be specified in inventory (format: owner/repo)")
        sys.exit(1)
    
    if not prs:
        print("Warning: No PRs specified in inventory, skipping setup")
        sys.exit(0)
    
    # Fetch PR information from GitHub API to auto-detect base branch
    print(f"Fetching PR information from GitHub API for {repo}, PRs: {prs}")
    headers = {"Accept": "application/vnd.github.v3+json"}
    if github_token:
        headers["Authorization"] = f"token {github_token}"
    
    pr_infos = []
    for pr_num in prs:
        api_url = f"https://api.github.com/repos/{repo}/pulls/{pr_num}"
        response = httpx.get(api_url, headers=headers)
        
        if response.status_code != 200:
            print(f"Error fetching PR #{pr_num}: {response.status_code}")
            print(f"Response: {response.text}")
            sys.exit(1)
        
        pr_infos.append(response.json())
    
    # Extract repo info from first PR
    first_pr = pr_infos[0]
    repo_url = first_pr['base']['repo']['clone_url']
    base_branch = host.data.get("base_branch", first_pr['base']['ref'])
    project_name = first_pr['base']['repo']['name']
    
    # Verify all PRs target the same base branch
    for pr_info in pr_infos:
        if pr_info['base']['ref'] != base_branch:
            print(f"Error: PR #{pr_info['number']} targets '{pr_info['base']['ref']}', "
                  f"but PR #{first_pr['number']} targets '{base_branch}'")
            print("All PRs must target the same base branch.")
            sys.exit(1)
        if pr_info['base']['repo']['clone_url'] != repo_url:
            print(f"Error: PR #{pr_info['number']} is from a different repository")
            sys.exit(1)
    
    # Generate destination directory (with ~ expansion)
    pr_suffix = "-".join([f"pr{pr}" for pr in prs])
    default_dest_dir = f"~/workspace/{project_name}-{pr_suffix}"
    dest_dir = host.data.get("dest_dir", default_dest_dir)
    
    # Expand ~ to user home
    dest_dir = os.path.expanduser(dest_dir)
    PYINFRA_DIR = dest_dir
    WORKSPACE_DIR = os.path.dirname(dest_dir)
    
    print(f"Auto-detected: repo={repo_url}, base_branch={base_branch}, dest_dir={dest_dir}")

    files.directory(
        name="Ensure workspace directory exists",
        path=WORKSPACE_DIR,
    )

    # Use git-aggregator to manage the repository and Apply PRs
    # Install git-aggregator using the new uv operation (from PR 1500)
    uv.tools(
        name="Install git-aggregator via uv tool",
        tools=["git-aggregator>=4.1"],
    )

    # Generate aggregate.yaml content
    # We construct a configuration that merges base branch with any specified PRs
    project_dir_name = os.path.basename(dest_dir)
    
    # Build remotes section: origin + optional my_fork + PR remotes (if from forks)
    remotes_lines = [f"    origin: {repo_url}"]
    
    # Add personal fork if specified (for pushing changes)
    my_fork = host.data.get("my_fork")
    if my_fork:
        fork_owner = my_fork.split('/')[0]
        fork_url = f"https://github.com/{my_fork}.git"
        remotes_lines.append(f"    {fork_owner}: {fork_url}  # my fork")
    
    for pr_info in pr_infos:
        pr_num = pr_info['number']
        pr_repo_url = pr_info['head']['repo']['clone_url'] if pr_info['head']['repo'] else None
        pr_branch = pr_info['head']['ref']
        pr_owner = pr_info['head']['repo']['owner']['login'] if pr_info['head']['repo'] else None
        
        # Only add remote if PR comes from a fork (different repo)
        if pr_repo_url and pr_repo_url != repo_url and pr_owner:
            remote_name = f"{pr_owner}-pr{pr_num}"
            remotes_lines.append(f"    {remote_name}: {pr_repo_url}  # branch: {pr_branch}")
    
    # Build merges section: base branch + all PRs
    merges = [f"origin {base_branch}"]
    for pr in prs:
        merges.append(f"origin refs/pull/{pr}/head")

    aggregate_config = f"""
./{project_dir_name}:
  remotes:
{chr(10).join(remotes_lines)}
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
        commands=[f"{user_home}/.local/bin/gitaggregate -c {AGGREGATE_FILE}"],
        _chdir=WORKSPACE_DIR,
    )

    # 4. Setup Development Environment with uv
    # We install the 'dev' group which includes test and docs dependencies
    server.shell(
        name="Install dependencies with uv sync (including dev group)",
        commands=[f"{uv_bin} sync --group dev"] if host.get_fact(files_facts.File, path=uv_bin) else ["uv sync --group dev"],
        _chdir=PYINFRA_DIR,
    )

    # 5. Optional: Run tests to verify setup
    # We use the dev-test.sh script provided in the repo
    server.shell(
        name="Run dev tests (verifying setup)",
        commands=["./scripts/dev-test.sh"],
        _chdir=PYINFRA_DIR,
        _ignore_errors=True, # Don't fail the deploy if tests fail, just warn
    )

    print(f"\nSetup complete! You can now work on pyinfra in: {PYINFRA_DIR}")
    print(f"Activate the environment with: source {PYINFRA_DIR}/.venv/bin/activate")
