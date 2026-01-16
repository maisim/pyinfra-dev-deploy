# pyinfra Dev Environment Deploy

This project automatically sets up a development environment for GitHub repositories (primarily [pyinfra](https://github.com/pyinfra-dev/pyinfra)) with one or more Pull Requests merged for testing and contribution.

> [!WARNING]
> This is a work-in-progress script and may change in future. Use at your own risk.
> **Intended Use:** This deployment script is designed to be used on a **disposable virtual machine or container** dedicated to development. It performs system-level changes (installing packages, modifying configs) that might conflict with other uses of your machine.

## Features

- **Auto-detection**: Fetches PR information from GitHub API to detect repository, base branch, and fork URLs
- **Smart remotes**: Automatically configures git remotes for the upstream repo, your personal fork, and PR contributor forks
- **Flexible naming**: Generates descriptive directory names based on project and PR numbers (e.g., `pyinfra-pr1500-pr1501`)
- **Complete setup**: Installs system packages, `uv`, `git-aggregator`, and all development dependencies

## Installation

This project uses `uv` to manage its own dependencies, including `pyinfra` itself. You don't need a global `pyinfra` installation; the project will use its own version to perform the deployment.

Ensure you have `uv` installed on your system.

```bash
git clone <this-repo>
cd pyinfra-dev-deploy
uv sync
```

## Usage

To run the deployment, use the inventory with `uv run`:

```bash
uv run pyinfra -y inventory.py deploy.py
```

This will:
1. Fetch PR information from GitHub API
2. Auto-detect the base branch and repository URLs
3. Create a workspace directory (default: `~/workspace/{project}-pr{numbers}`)
4. Configure git remotes for easy collaboration
5. Run `git-aggregator` to merge the base branch + PRs
6. Install all development dependencies with `uv sync --group dev`
7. Run the test suite to verify the setup

## Configuration

Edit `inventory.py` to configure your environment:

```python
pyinfra_dev = [
    ("@local", {
        # GitHub repository (format: owner/repo)
        "repo": "pyinfra-dev/pyinfra",
        
        # List of PR numbers to aggregate (base branch auto-detected from GitHub)
        "prs": [1500, 1501],
        
        # Optional: Your personal fork for pushing changes (format: owner/repo)
        "my_fork": "maisim/pyinfra",
        
        # Optional: Destination directory for the git repository
        # Defaults to ~/workspace/{repo_name}-pr{pr1}-pr{pr2}
        "dest_dir": "~/workspace/pyinfra-custom",
        
        # Optional: GitHub personal access token to avoid API rate limits
        # Without a token, you're limited to 60 requests/hour
        "github_token": "ghp_xxxxxxxxxxxx",
        
        # Optional: Override auto-detected base branch
        "base_branch": "main",
    })
]
```

### Required Variables

- **`repo`**: GitHub repository in `owner/repo` format

### Optional Variables

- **`prs`**: List of PR numbers to merge (default: `[]`)
- **`my_fork`**: Your personal fork for pushing changes (format: `owner/repo`)
- **`dest_dir`**: Destination directory (default: `~/workspace/{repo_name}-pr{numbers}`)
- **`github_token`**: GitHub token for higher API rate limits
- **`base_branch`**: Override the auto-detected base branch

## Git Workflow

After deployment, your repository will have the following remotes configured:

```bash
cd ~/workspace/pyinfra-pr1500
git remote -v
# origin              https://github.com/pyinfra-dev/pyinfra.git
# maisim              https://github.com/maisim/pyinfra.git  (if my_fork specified)
# morrison12-pr1500   https://github.com/morrison12/pyinfra.git
```

### Contributing to a PR

To test and contribute to a PR:

```bash
# 1. The merged code is already on dev-custom branch
cd ~/workspace/pyinfra-pr1500

# Write code, run tests, etc.

# 2. To make changes to a PR, fetch and checkout the contributor's branch
git fetch morrison12-pr1500 feature-uv
git checkout -b my-improvements morrison12-pr1500/feature-uv

# 3. Make your changes and commit
git commit -m "fix: improve feature"

# 4. Push to your fork
git push maisim my-improvements

# 5. Create a PR from maisim/my-improvements → morrison12/feature-uv on GitHub
```

## Structure

- **`deploy.py`**: Main pyinfra deployment script with all operations
- **`inventory.py`**: Configuration for hosts and PR numbers
- **`pyproject.toml`**: Dependency management (pyinfra, httpx, git-aggregator)

## Integration with Existing Inventories

You can integrate this deployment into your own pyinfra inventory:

1. Copy the `pyinfra_dev` group definition from `inventory.py`
2. Add your hosts to the group with the required `repo` variable
3. Import and use `deploy.py` or extract relevant operations

```python
# In your inventory.py
from pyinfra_dev_deploy.inventory import pyinfra_dev

# Or define your own
my_dev_servers = [
    ("dev-server.example.com", {
        "repo": "myorg/myproject",
        "prs": [123, 456],
        "my_fork": "myusername/myproject",
    })
]
```
