# Define the 'pyinfra_dev' group. 
# Hosts in this list will be part of the pyinfra_dev group.
pyinfra_dev = [
    ("@local", {
        # The pyinfra repository to clone/aggregate
        "pyinfra_repo_url": "https://github.com/pyinfra-dev/pyinfra.git",
        
        # Parent directory for the development workspace (relative to home)
        "workspace_dir_name": "workspace",
        
        # Name of the folder for the pyinfra project itself
        "project_dir_name": "pyinfra",
        
        # List of PR numbers or branch names to aggregate into 'dev-custom'
        "pyinfra_prs": [
            "pr1-add-gpg-operations",
            "pr2-add-deb822-support",
            "pr3-manage-apt-key-removal",
        ],
    })
]

