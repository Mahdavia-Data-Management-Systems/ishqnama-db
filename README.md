# ishqnama-db

Database Docker image for the Mahdavia Data Management System.

## Docker Image

Published to Docker Hub: [`noormahdi/ishqnama-db`](https://hub.docker.com/r/noormahdi/ishqnama-db)

### Pulling the image

```bash
# Dev build (latest from main)
docker pull noormahdi/ishqnama-db:dev

# Latest stable release
docker pull noormahdi/ishqnama-db:latest

# Specific version
docker pull noormahdi/ishqnama-db:0.1.0
```

## CI Pipelines

### Dev Build (`dev.yml`)

Runs automatically on every push to `main`. Builds and pushes the Docker image tagged as `dev`. No git tags are created.

### Prod Release (`main.yml`)

Triggered manually (`workflow_dispatch`) on the `main` branch. Uses **automatic semantic versioning** and:

1. Checks if HEAD is already tagged — if so, the workflow **fails early** to prevent duplicate releases
2. Finds the latest `v*.*.*` git tag
3. Increments the **patch** number by 1
4. Builds the Docker image from `database/`
5. Pushes to Docker Hub with two tags: the version number and `latest`
6. Creates a git tag (`v<version>`) and pushes it back to the repository

If no tags exist yet, versioning starts at `0.1.0`.

### Version progression

| Push # | Latest git tag | New version | Docker tags         |
|--------|----------------|-------------|---------------------|
| 1st    | (none)         | 0.1.0       | `0.1.0`, `latest`   |
| 2nd    | v0.1.0         | 0.1.1       | `0.1.1`, `latest`   |
| 3rd    | v0.1.1         | 0.1.2       | `0.1.2`, `latest`   |

### Releasing a patch version

Trigger the **Prod Release** workflow manually from the Actions tab on the `main` branch. The patch number increments automatically.

### Bumping the major or minor version

Manually create and push a git tag with the desired version. The next workflow run will increment the patch from that tag.

```bash
# Bump minor version (next push will produce 0.2.1)
git tag v0.2.0
git push origin v0.2.0

# Bump major version (next push will produce 1.0.1)
git tag v1.0.0
git push origin v1.0.0
```

### Duplicate release protection

If the workflow is triggered on a commit that already has a `v*.*.*` tag, it will fail immediately without building or pushing anything. This prevents accidental duplicate releases.

## CI Prerequisites

The following must be configured in GitHub repo Settings > Secrets and variables > Actions:

| Type     | Name                | Description              |
|----------|---------------------|--------------------------|
| Variable | `DOCKERHUB_USERNAME`| Docker Hub username       |
| Secret   | `DOCKERHUB_TOKEN`   | Docker Hub access token   |
