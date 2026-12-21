
#!/usr/bin/env bash
set -euo pipefail

# Create and push an annotated Git release tag.

BRANCH="main"
REMOTE="origin"

# Validate arguments
if [[ $# -ne 1 ]]; then
    echo "Usage: $0 vMAJOR.MINOR.PATCH"
    echo "Example: $0 v1.0.0"
    exit 1
fi

VERSION="$1"

# Validate semantic version
if [[ ! "$VERSION" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]; then
    echo "ERROR: Invalid version: $VERSION"
    echo "Expected format: vMAJOR.MINOR.PATCH"
    exit 1
fi

# Verify Git repository
if ! git rev-parse --is-inside-work-tree &>/dev/null; then
    echo "ERROR: Not inside a Git repository."
    exit 1
fi

# Verify branch
CURRENT_BRANCH="$(git branch --show-current)"

if [[ "$CURRENT_BRANCH" != "$BRANCH" ]]; then
    echo "ERROR: Releases must be created from $BRANCH."
    echo "Current branch: $CURRENT_BRANCH"
    exit 1
fi

# Verify clean working tree
if [[ -n "$(git status --porcelain)" ]]; then
    echo "ERROR: Working tree is not clean."
    echo "Commit or stash your changes before releasing."
    exit 1
fi

# Verify remote
if ! git remote get-url "$REMOTE" &>/dev/null; then
    echo "ERROR: Git remote '$REMOTE' does not exist."
    exit 1
fi

# Verify local tag does not exist
if git rev-parse -q --verify "refs/tags/$VERSION" &>/dev/null; then
    echo "ERROR: Tag $VERSION already exists locally."
    exit 1
fi

# Verify remote tag does not exist
echo "Checking remote tags..."

if ! git ls-remote --exit-code --tags "$REMOTE" \
    "refs/tags/$VERSION" \
    "refs/tags/$VERSION^{}" >/dev/null 2>&1; then
    :
else
    echo "ERROR: Tag $VERSION already exists on $REMOTE."
    exit 1
fi

# Confirm release
echo
echo "Release information"
echo "-------------------"
echo "Version: $VERSION"
echo "Branch:  $BRANCH"
echo "Remote:  $REMOTE"
echo "Commit:  $(git rev-parse --short HEAD)"
echo

read -rp "Create and push release $VERSION? [y/N] " CONFIRM

if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "Release cancelled."
    exit 0
fi

# Create annotated tag
git tag -a "$VERSION" -m "Release $VERSION"

# Push tag
git push "$REMOTE" "$VERSION"

echo
echo "Release $VERSION created successfully."
