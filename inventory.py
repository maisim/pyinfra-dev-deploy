# Define the 'pyinfra_dev' group. 
# Hosts in this list will be part of the pyinfra_dev group.
pyinfra_dev = [
    ("@local", {
        # GitHub repository (format: owner/repo)
        "repo": "pyinfra-dev/pyinfra",
        
        # List of PR numbers to aggregate (base branch auto-detected from GitHub)
        "prs": [1500],
        
        # Optional: Your personal fork for pushing changes (format: owner/repo)
        # "my_fork": "maisim/pyinfra",
        
        # Optional: Destination directory for the git repository
        # Defaults to ~/workspace/{repo_name}-pr{pr1}-pr{pr2}
        # "dest_dir": "~/workspace/pyinfra-custom",
        
        # Optional: GitHub personal access token to avoid API rate limits
        # "github_token": "ghp_xxxxxxxxxxxx",
        
        # Optional: Override auto-detected base branch
        # "base_branch": "3.x",
    })
]

