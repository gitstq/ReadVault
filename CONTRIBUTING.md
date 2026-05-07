# Contributing to ReadVault

Thank you for your interest in contributing to ReadVault! This document provides guidelines for contributing to the project.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Environment Setup](#development-environment-setup)
- [Development Workflow](#development-workflow)
- [Commit Message Convention](#commit-message-convention)
- [Pull Request Guidelines](#pull-request-guidelines)
- [Issue Reporting Guidelines](#issue-reporting-guidelines)
- [Code Style](#code-style)
- [Testing](#testing)

---

## Code of Conduct

- Be respectful and constructive in all interactions
- Focus on what is best for the community and the project
- Welcome newcomers and help them get started
- Accept constructive criticism gracefully

---

## Getting Started

1. **Fork** the repository on GitHub
2. **Clone** your fork locally
3. Create a **branch** for your changes
4. Make your changes and **commit** them
5. **Push** to your fork
6. Submit a **Pull Request** (PR)

---

## Development Environment Setup

### Prerequisites

- Python 3.8 or higher
- pip
- Git

### Steps

```bash
# 1. Fork and clone the repository
git clone https://github.com/<your-username>/ReadVault.git
cd ReadVault

# 2. Create a virtual environment
python -m venv venv

# 3. Activate the virtual environment
# On Linux/macOS:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Copy environment variables
cp .env.example .env

# 6. Run the development server
python run.py
```

The application will be available at `http://localhost:5000`.

---

## Development Workflow

1. **Create a branch** from `main`:

```bash
git checkout main
git pull origin main
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

2. **Make your changes** following the code style guidelines below.

3. **Test your changes** to ensure nothing is broken.

4. **Commit** your changes following the [Commit Message Convention](#commit-message-convention).

5. **Push** your branch:

```bash
git push origin feature/your-feature-name
```

6. **Open a Pull Request** against the `main` branch.

---

## Commit Message Convention

ReadVault follows the **Angular Commit Convention**. All commit messages must follow this format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type

| Type | Description |
|------|-------------|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation changes only |
| `style` | Code style changes (formatting, semicolons, etc.) — no logic changes |
| `refactor` | Code refactoring — neither fixes a bug nor adds a feature |
| `perf` | Performance improvement |
| `test` | Adding or updating tests |
| `build` | Changes to build system or dependencies |
| `ci` | Changes to CI/CD configuration |
| `chore` | Other changes that don't modify source or test files |
| `revert` | Revert a previous commit |

### Scope

The scope indicates the area of the codebase affected by the change. Common scopes include:

| Scope | Description |
|-------|-------------|
| `bookmark` | Bookmark-related changes |
| `tag` | Tag-related changes |
| `highlight` | Highlight/annotation changes |
| `search` | Search functionality changes |
| `api` | API endpoint changes |
| `extractor` | Web content extractor changes |
| `extension` | Browser extension changes |
| `ui` | Frontend/UI changes |
| `pwa` | PWA/Service Worker changes |
| `rss` | RSS feed changes |
| `db` | Database/schema changes |
| `auth` | Authentication changes |

### Subject

- Use the imperative mood: "add feature" not "added feature" or "adds feature"
- Do not capitalize the first letter
- No period at the end
- Keep it under 72 characters

### Examples

```
feat(bookmark): add folder support for bookmark organization

Implement folder-based bookmark organization to allow users
to group related bookmarks together.

Closes #42
```

```
fix(search): resolve FTS5 query parsing error with special characters

Escape special characters in search queries to prevent
SQLite FTS5 syntax errors.
```

```
docs(readme): add trilingual language switching navigation

Add language switcher with anchor-based navigation for
Simplified Chinese, Traditional Chinese, and English.
```

```
refactor(extractor): improve HTML content extraction accuracy

Rewrite the content extraction algorithm to better handle
nested div structures and remove boilerplate content.
```

```
feat(extension): add Firefox support for browser extension

Extend the browser extension to support Firefox alongside Chrome
using Manifest V3 compatibility.
```

---

## Pull Request Guidelines

### PR Title

Follow the same commit message convention for PR titles:

```
<type>(<scope>): <short description>
```

### PR Description

A good PR description should include:

1. **What** — What changes were made
2. **Why** — Why these changes are needed
3. **How** — How the changes were implemented
4. **Testing** — How the changes were tested
5. **Screenshots** — If applicable, include screenshots for UI changes

### PR Checklist

Before submitting a PR, make sure:

- [ ] Your code follows the project's code style
- [ ] You have added tests for new features or bug fixes
- [ ] All existing tests pass
- [ ] Documentation has been updated (if applicable)
- [ ] Commit messages follow the Angular convention
- [ ] No unnecessary files are included in the commit

### Review Process

1. A maintainer will review your PR
2. They may request changes or ask questions
3. Address the feedback and push updates to your branch
4. Once approved, a maintainer will merge your PR

---

## Issue Reporting Guidelines

### Bug Reports

When reporting a bug, please include:

1. **Title**: A clear, concise description of the bug
2. **Environment**: OS, Python version, browser (if applicable)
3. **Steps to reproduce**: Detailed steps to reproduce the issue
4. **Expected behavior**: What you expected to happen
5. **Actual behavior**: What actually happened
6. **Screenshots**: If applicable, include screenshots
7. **Additional context**: Any other relevant information

**Bug Report Template:**

```markdown
**Bug Description**
A clear description of the bug.

**Environment**
- OS: [e.g., Ubuntu 22.04]
- Python: [e.g., 3.11]
- Browser: [e.g., Chrome 120]
- ReadVault version: [e.g., main @ abc1234]

**Steps to Reproduce**
1. Go to '...'
2. Click on '...'
3. Scroll down to '...'
4. See error

**Expected Behavior**
A description of what you expected to happen.

**Actual Behavior**
A description of what actually happened.

**Screenshots**
If applicable, add screenshots.

**Additional Context**
Any other context about the problem.
```

### Feature Requests

When requesting a feature, please include:

1. **Title**: A clear, concise description of the feature
2. **Problem**: What problem does this feature solve?
3. **Proposed Solution**: How should this feature work?
4. **Alternatives**: Any alternative solutions you've considered
5. **Additional Context**: Any other relevant information

**Feature Request Template:**

```markdown
**Feature Description**
A clear description of the feature you'd like.

**Problem**
What problem does this feature solve? Is it related to a problem
you're experiencing, or is it an idea you've had?

**Proposed Solution**
Describe the solution you'd like.

**Alternatives**
Any alternative solutions or features you've considered.

**Additional Context**
Any other context about the feature request.
```

### Issue Labels

Issues will be labeled by maintainers:

| Label | Meaning |
|-------|---------|
| `bug` | Confirmed bug |
| `feature` | Feature request |
| `enhancement` | Improvement to existing feature |
| `documentation` | Documentation issue |
| `good first issue` | Good for newcomers |
| `help wanted` | Extra attention is needed |
| `wontfix` | Will not be implemented |
| `duplicate` | Duplicate of another issue |

---

## Code Style

### Python

- Follow [PEP 8](https://peps.python.org/pep-0008/) style guide
- Use 4 spaces for indentation (no tabs)
- Maximum line length: 88 characters
- Use meaningful variable and function names
- Add docstrings to all public functions and classes

```python
# Good
def extract_content(url: str) -> dict:
    """Extract main content from a web page.

    Args:
        url: The URL of the web page to extract.

    Returns:
        A dictionary containing title, content, and metadata.
    """
    ...

# Bad
def ec(u):
    ...
```

### JavaScript

- Use 2 spaces for indentation
- Use single quotes for strings
- Use `const` and `let` (never `var`)
- Use arrow functions where appropriate
- Add JSDoc comments for public functions

```javascript
// Good
const extractSelection = () => {
  const selection = window.getSelection();
  return selection ? selection.toString() : '';
};

// Bad
function extractSelection() {
  var selection = window.getSelection();
  return selection ? selection.toString() : '';
}
```

### HTML

- Use 2 spaces for indentation
- Use semantic HTML elements
- Include proper `alt` attributes for images
- Ensure accessibility (ARIA attributes where needed)

### CSS

- Use 2 spaces for indentation
- Use meaningful class names (BEM methodology preferred)
- Avoid inline styles
- Ensure responsive design with media queries

---

## Testing

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run a specific test file
python -m pytest tests/test_app.py

# Run with verbose output
python -m pytest tests/ -v

# Run with coverage report
python -m pytest tests/ --cov=readvault
```

### Writing Tests

- Write tests for all new features and bug fixes
- Use descriptive test names
- Follow the Arrange-Act-Assert pattern
- Mock external dependencies (HTTP requests, etc.)

```python
def test_bookmark_creation(client):
    """Test that a bookmark can be created via API."""
    response = client.post('/api/bookmarks', json={
        'url': 'https://example.com',
        'title': 'Example Page'
    })
    assert response.status_code == 201
    assert response.json['title'] == 'Example Page'
```

---

## Additional Notes

- Keep dependencies minimal — ReadVault values a lightweight approach
- Prefer the Python standard library over third-party packages when possible
- All UI text should support multiple languages (i18n)
- Ensure all API endpoints return consistent JSON error responses

---

Thank you for contributing to ReadVault! Your efforts help make this project better for everyone.
