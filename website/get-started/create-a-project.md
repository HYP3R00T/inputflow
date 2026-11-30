# Create a repository

Start by creating a GitHub repository under your own account or organization. You'll need Git and permission to create a repository for the owner you choose.

[Use this template on GitHub](https://github.com/HYP3R00T/python-project-template/generate){ .md-button .md-button--primary }

## Create and clone your repository

1. Sign in to GitHub, open the form above, and choose an owner, repository name, and visibility. The default branch contains everything you need to get started.

2. Select **Create repository**. GitHub copies the template files into your new repository. Future changes to the template are managed separately from your copy.

3. In **your new repository**, open **Code** and copy its HTTPS or SSH URL. For HTTPS, replace the placeholders below with your owner and repository name.

   ```bash
   git clone https://github.com/YOUR_OWNER/YOUR_REPOSITORY.git
   cd YOUR_REPOSITORY
   git remote -v
   ```

   Check that `origin` points to your new repository. That's where your commits will be pushed.

Next, [set up your development environment](development-environment.md). For more on this GitHub feature, see [Creating a repository from a template](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template).
