# pyinfra 3 Dev Environment Deploy

This project automatically sets up a development environment for [pyinfra](https://github.com/pyinfra-dev/pyinfra).

> [!WARNING]
> **Intended Use:** This deployment script is designed to be used on a **disposable virtual machine or container** dedicated to pyinfra development. It performs system-level changes (installing packages, modifying configs) that might conflict with other uses of your machine.

It automates:
- Installation of essential system packages (`build-essential`, `git`, `uv`, etc.).
- Cloning or updating the local `pyinfra` repository.
- Aggregating multiple Pull Requests or working branches into a single `dev-custom` branch using `git-aggregator`.
- Synchronizing `pyinfra` development dependencies via `uv`.

## Installation

This project uses `uv` to manage its own dependencies, including `pyinfra` itself. You don't need a global `pyinfra` installation; the project will use its own version to perform the deployment.

Ensure you have `uv` installed on your system.

```bash
git clone <this-repo>
cd pyinfra-dev-deploy
uv sync
```

## Usage

To run the deployment on your local machine, use `uv run` which ensures `pyinfra` is executed within the project's virtual environment:

```bash
uv run pyinfra -y @local deploy.py
```

### Targeting different hosts

While designed for `@local` (your current machine), you can target any host defined in your inventory:

```bash
uv run pyinfra -y inventory.py deploy.py
```

## Configuration

The environment is configured via `inventory.py`. Each host in the `pyinfra_dev` group can have its own settings:

- `pyinfra_repo_url`: The repository to clone (defaults to the official repo).
- `workspace_dir_name`: Folder where the project will be set up (relative to home).
- `project_dir_name`: The name of the inner directory for the `pyinfra` source code.
- `pyinfra_prs`: A list of Pull Request IDs (numeric) or local branch names to aggregate. `git-aggregator` will combine them into a branch named `dev-custom`.

## Integration with an existing inventory

If you want to use this deployment within your existing `pyinfra` setup:

1. Copy the entries from `inventory.py` into your own inventory.
2. Ensure your target hosts are in a group named `pyinfra_dev` (or update `deploy.py` to match your group name).
3. The following data variables are required for each host:
   - `pyinfra_repo_url`
   - `workspace_dir_name`
   - `project_dir_name`
   - `pyinfra_prs`

## Structure

- `deploy.py`: The main pyinfra deployment script.
- `inventory.py`: Definition of the `@local` host and configuration (repo URL, branches/PRs to aggregate).
- `pyproject.toml`: Dependency management for this deployment script.
