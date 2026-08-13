# ishqnama-db

Database Docker image for the Mahdavia Data Management System.

## Docker Image

Published to Docker Hub: [`noormahdi/ishqnama-db`](https://hub.docker.com/r/noormahdi/ishqnama-db)

### Pulling the image

```bash
# Latest version
docker pull noormahdi/ishqnama-db:latest

# Specific version
docker pull noormahdi/ishqnama-db:0.1.0
```

## Release and Versioning

### How it works

This project uses **automatic semantic versioning** via the CI workflow. Every push to the `main` branch triggers a build that:

1. Finds the latest `v*.*.*` git tag
2. Increments the **patch** number by 1
3. Builds the Docker image from `database/`
4. Pushes to Docker Hub with two tags: the version number and `latest`
5. Creates a git tag (`v<version>`) and pushes it back to the repository

If no tags exist yet, versioning starts at `0.1.0`.

### Version progression

| Push # | Latest git tag | New version | Docker tags         |
|--------|----------------|-------------|---------------------|
| 1st    | (none)         | 0.1.0       | `0.1.0`, `latest`   |
| 2nd    | v0.1.0         | 0.1.1       | `0.1.1`, `latest`   |
| 3rd    | v0.1.1         | 0.1.2       | `0.1.2`, `latest`   |

### Releasing a patch version

Push a commit to `main`. The patch number increments automatically.

```bash
git push origin main
```

### Bumping the major or minor version

Manually create and push a git tag with the desired version. The next push to `main` will increment the patch from that tag.

```bash
# Bump minor version (next push will produce 0.2.1)
git tag v0.2.0
git push origin v0.2.0

# Bump major version (next push will produce 1.0.1)
git tag v1.0.0
git push origin v1.0.0
```

### Paths ignored

Pushes that only modify files under `.claude/` do not trigger a build or version bump.

## CI Prerequisites

The following must be configured in GitHub repo Settings > Secrets and variables > Actions:

| Type     | Name                | Description              |
|----------|---------------------|--------------------------|
| Variable | `DOCKERHUB_USERNAME`| Docker Hub username       |
| Secret   | `DOCKERHUB_TOKEN`   | Docker Hub access token   |
