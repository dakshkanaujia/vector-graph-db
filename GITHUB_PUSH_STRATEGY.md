# 📦 GitHub Push Strategy

This document outlines the Git workflow, branching strategy, and best practices for managing this repository.

## 🎯 Repository Setup

### Initial Setup

1. **Initialize Git repository** (if not already done):
   ```bash
   cd /home/daksh/Desktop/SST-ALL/Hackathon
   git init
   ```

2. **Create GitHub repository**:
   - Go to [github.com/new](https://github.com/new)
   - Create a new repository (e.g., `hybrid-retrieval-system`)
   - Choose visibility (Public/Private)
   - **Do NOT** initialize with README (we already have one)

3. **Link local repository to GitHub**:
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/hybrid-retrieval-system.git
   ```

4. **Verify remote**:
   ```bash
   git remote -v
   ```

## 🌳 Branching Strategy

We recommend the **Git Flow** workflow with simplified branches:

### Branch Types

```
main (production-ready code)
  │
  ├── develop (integration branch)
  │     │
  │     ├── feature/vector-search-improvements
  │     ├── feature/new-visualization
  │     └── feature/api-enhancements
  │
  └── hotfix/critical-bug-fix
```

### Branch Naming Conventions

- **`main`**: Production-ready, stable code
- **`develop`**: Integration branch for features
- **`feature/<description>`**: New features or enhancements
  - Examples: `feature/add-filters`, `feature/performance-optimization`
- **`bugfix/<description>`**: Non-critical bug fixes
  - Examples: `bugfix/search-timeout`, `bugfix/ui-layout`
- **`hotfix/<description>`**: Critical production bugs
  - Examples: `hotfix/data-corruption`, `hotfix/security-patch`
- **`docs/<description>`**: Documentation updates
  - Examples: `docs/api-guide`, `docs/setup-instructions`

## 📝 Commit Message Conventions

Follow the **Conventional Commits** specification:

### Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Code style changes (formatting, no logic change)
- **refactor**: Code refactoring
- **perf**: Performance improvements
- **test**: Adding or updating tests
- **chore**: Maintenance tasks, dependency updates
- **build**: Build system or dependency changes
- **ci**: CI/CD configuration changes

### Examples

```bash
# Feature
git commit -m "feat(search): add metadata filtering to vector search"

# Bug fix
git commit -m "fix(api): handle edge case in graph traversal"

# Documentation
git commit -m "docs(readme): add Neo4j setup instructions"

# Refactor
git commit -m "refactor(ingestion): extract entity linking to separate function"

# Performance
git commit -m "perf(faiss): optimize batch embedding generation"
```

### Detailed Commit Example

```bash
git commit -m "feat(hybrid-search): add configurable depth for graph expansion

- Add depth parameter to hybrid search endpoint
- Update frontend to allow users to control depth
- Improve performance by limiting default depth to 2

Closes #15"
```

## ✅ Pre-Push Checklist

Before pushing code, ensure:

### Code Quality
- [ ] Code follows project style and conventions
- [ ] No commented-out code or debug statements
- [ ] Linting passes (backend: flake8/black, frontend: eslint)
- [ ] No syntax or import errors

### Functionality
- [ ] Code runs without errors
- [ ] New features tested manually
- [ ] Existing features still work (no regressions)
- [ ] API endpoints tested with sample requests
- [ ] Frontend UI tested in browser

### Documentation
- [ ] README updated if setup changed
- [ ] API documentation updated if endpoints changed
- [ ] Code comments added for complex logic
- [ ] Docstrings updated for modified functions

### Security & Privacy
- [ ] No credentials or API keys in code
- [ ] No sensitive data in commits
- [ ] `.env` file excluded from repository
- [ ] `.gitignore` properly configured

### Dependencies
- [ ] `requirements.txt` updated (if Python packages added)
- [ ] `package.json` updated (if npm packages added)
- [ ] Lock files committed (`package-lock.json`)

## 🔄 Git Workflow

### Starting New Work

1. **Update your local repository**:
   ```bash
   git checkout develop
   git pull origin develop
   ```

2. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make changes and commit regularly**:
   ```bash
   git add .
   git commit -m "feat(scope): descriptive message"
   ```

### Pushing Changes

1. **Stage your changes**:
   ```bash
   # Stage specific files
   git add backend/app/services/search.py
   
   # Or stage all changes
   git add .
   ```

2. **Commit with descriptive message**:
   ```bash
   git commit -m "feat(search): add graph depth filtering"
   ```

3. **Pull latest changes** (avoid conflicts):
   ```bash
   git pull origin develop --rebase
   ```

4. **Push to GitHub**:
   ```bash
   git push origin feature/your-feature-name
   ```

### Creating Pull Requests

1. Go to your GitHub repository
2. Click "Compare & pull request"
3. Set base branch to `develop`
4. Write descriptive PR title and description:
   ```
   Title: Add graph depth filtering to search

   Description:
   - Implements configurable depth parameter
   - Updates API endpoint documentation
   - Adds frontend controls for depth adjustment
   
   Closes #15
   ```
5. Request reviews (if collaborating)
6. Address review comments
7. Merge when approved

### Merging to Main

1. **Merge develop to main** (when ready for release):
   ```bash
   git checkout main
   git merge develop --no-ff
   git tag -a v1.0.0 -m "Release version 1.0.0"
   git push origin main --tags
   ```

## 📋 .gitignore Recommendations

Ensure your `.gitignore` includes:

```gitignore
# Python
venv/
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.so
*.egg
*.egg-info/
dist/
build/

# Environment variables
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Node.js
node_modules/
npm-debug.log
yarn-error.log

# Build outputs
frontend/dist/
frontend/build/

# Database files
*.db
*.sqlite
*.sqlite3

# FAISS indices
faiss_index.bin
faiss_metadata.pkl
bm25_index.pkl

# Logs
*.log
backend/backend.log

# OS files
.DS_Store
Thumbs.db

# Testing
.pytest_cache/
.coverage
htmlcov/

# Neo4j data (if running locally)
neo4j/data/
```

## 🚀 Initial Push to GitHub

For the **first time** pushing this repository:

```bash
# Ensure you're on main branch
git checkout -b main

# Stage all files
git add .

# Initial commit
git commit -m "chore: initial project setup

- Add FastAPI backend with hybrid search
- Add React frontend with graph visualization
- Add comprehensive documentation
- Configure Neo4j, FAISS, and BM25 integration"

# Push to GitHub
git push -u origin main

# Create and push develop branch
git checkout -b develop
git push -u origin develop
```

## 🔒 Best Practices

### Do's ✅

- **Commit often**: Small, logical commits are easier to review and revert
- **Write clear messages**: Follow conventional commit format
- **Pull before push**: Always sync with remote before pushing
- **Use branches**: Never commit directly to `main`
- **Review your changes**: Use `git diff` before committing
- **Test before pushing**: Ensure code runs without errors
- **Keep commits atomic**: One logical change per commit

### Don'ts ❌

- **Don't commit secrets**: Never push API keys, passwords, or tokens
- **Don't commit generated files**: Exclude build artifacts, logs, caches
- **Don't force push**: Avoid `git push --force` unless absolutely necessary
- **Don't commit large files**: Use Git LFS for large binary files
- **Don't mix concerns**: Keep features/fixes in separate commits
- **Don't commit broken code**: Always test before committing

## 🔄 CI/CD Considerations

For future automation, consider implementing:

### GitHub Actions Workflows

**`.github/workflows/backend-tests.yml`**:
```yaml
name: Backend Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install -r backend/requirements.txt
      - run: pytest backend/tests/
```

**`.github/workflows/frontend-tests.yml`**:
```yaml
name: Frontend Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: cd frontend && npm ci
      - run: cd frontend && npm run lint
      - run: cd frontend && npm run build
```

### Pre-commit Hooks

Install `pre-commit` for automatic checks:

```bash
pip install pre-commit
```

Create `.pre-commit-config.yaml`:
```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
```

## 👥 Collaboration Guidelines

### Code Review Process

1. **Pull Request Requirements**:
   - Descriptive title and description
   - Link related issues
   - No merge conflicts
   - Passes CI/CD checks (if configured)

2. **Review Checklist**:
   - Code quality and style
   - Functionality and correctness
   - Test coverage
   - Documentation updates
   - Security considerations

3. **Approval Process**:
   - At least 1 approval for `develop` merges
   - At least 2 approvals for `main` merges
   - Address all review comments

### Issue Tracking

Use GitHub Issues for:
- **Bugs**: Report issues with steps to reproduce
- **Features**: Propose new functionality
- **Enhancements**: Suggest improvements
- **Questions**: Ask for help or clarification

Label issues appropriately:
- `bug`, `feature`, `enhancement`, `documentation`
- `priority: high/medium/low`
- `good first issue` (for newcomers)

## 📊 Branch Protection Rules

Configure on GitHub for `main` and `develop` branches:

- ✅ Require pull request reviews before merging
- ✅ Require status checks to pass (if CI/CD configured)
- ✅ Require branches to be up to date
- ✅ Include administrators
- ✅ Restrict force pushes
- ✅ Restrict deletions

## 📈 Version Tagging

Use **Semantic Versioning** (SemVer):

Format: `vMAJOR.MINOR.PATCH`

- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes

Examples:
```bash
git tag -a v1.0.0 -m "Initial release"
git tag -a v1.1.0 -m "Add hybrid search"
git tag -a v1.1.1 -m "Fix search timeout bug"
git push origin --tags
```

---

**Happy coding! 🚀** For questions or improvements to this workflow, open an issue or pull request.
