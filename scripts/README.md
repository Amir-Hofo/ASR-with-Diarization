# Deployment Script

## Overview

The `scripts/deploy.sh` script automates the deployment of the ASR service to a remote server using Docker.

It handles dependency preparation, Docker image building, image transfer, remote deployment, smoke testing, and temporary file cleanup.

### Execution

```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

## Deployment Workflow

The deployment process consists of eight stages:

### 1. Preparing Python Dependencies

- Reads Python package requirements from `requirements.txt`.
- Checks whether the main required packages are already available in the local `wheelhouse/`.
- Skips downloading if all main packages are present.
- If any main package is missing, downloads the requirements and their dependencies.
- Adds only new packages to the existing Wheelhouse without overwriting existing files.

### 2. Preparing Debian Dependencies

- Checks the availability of the required Debian packages in `debian_packages/`.
- Skips downloading if all main packages are available.
- If any package is missing, downloads the missing packages and their dependencies.
- Adds only new packages to the existing directory.

### 3. Building Docker Image

- Reads the image name and version from `.env`.
- Builds the Docker image using the project's Dockerfile.
- Uses the local dependency directories during the build.

### 4. Exporting Docker Image

- Exports the successfully built Docker image using `docker save`.
- Creates a TAR archive for transferring the image to the remote server.

### 5. Transferring Files to Remote Server

Transfers the following files using SCP:

- Docker image archive
- `.env`
- `docker-compose.yml`

### 6. Deploying on Remote Server

- Connects to the remote server through SSH.
- Loads the transferred Docker image.
- Recreates only the API and Worker containers using Docker Compose.
- Uses `--no-deps` to avoid recreating their dependencies, including RabbitMQ and Redis.
- Waits for the updated containers to become ready.

### 7. Running Smoke Tests

- Executes the smoke test suite inside the remote Worker container.
- Verifies API endpoints, ASR model loading, audio transcription, RabbitMQ and Redis connectivity, Celery connectivity, and task execution.
- Stops the deployment process if any test fails.

### 8. Cleaning Up

- Removes the local and remote Docker image archives.
- Removes temporary Python and Debian package download directories.
- Reports successful deployment.

## Error Handling

The script uses strict Bash execution settings and an error handler to detect failures.

If an error occurs, it reports:

- The deployment stage where the failure happened.
- The exit code.
- The script line number.

Temporary files and archives are also handled through the cleanup mechanism to avoid unnecessary leftover files.

## Configuration

The script reads the following deployment settings:

| Configuration | Source |
|---|---|
| Docker image name | `.env` |
| Docker image version | `.env` |
| Python base image | `Dockerfile` |
| Python dependencies | `requirements.txt` |
| Debian dependencies | `debian_packages/` |
| Python packages | `wheelhouse/` |
| Remote host | `deploy.sh` |
| Remote deployment path | `deploy.sh` |

## Important Notes

- Existing Wheelhouse and Debian package files are preserved.
- Python and Debian dependency downloads are skipped when all required main packages are available.
- RabbitMQ and Redis containers are not recreated during deployment.
- API and Worker containers are recreated using the newly transferred image.
- Smoke tests must pass for the deployment to be considered successful.