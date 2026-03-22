"""
Dependency management and update checking.
"""

import re
import subprocess
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class DependencyStatus(str, Enum):
    """Status of a dependency."""

    UP_TO_DATE = "up_to_date"
    OUTDATED = "outdated"
    MAJOR_UPDATE = "major_update"
    SECURITY_ISSUE = "security_issue"
    DEPRECATED = "deprecated"
    UNKNOWN = "unknown"


class SecurityAdvisory(BaseModel):
    """Security advisory for a dependency."""

    id: str
    severity: str  # low, moderate, high, critical
    title: str
    description: str = ""
    url: str | None = None
    vulnerable_versions: str = ""
    patched_versions: str | None = None
    published_at: datetime | None = None


class DependencyInfo(BaseModel):
    """Information about a dependency."""

    name: str
    current_version: str
    latest_version: str | None = None
    status: DependencyStatus = DependencyStatus.UNKNOWN
    description: str = ""
    homepage: str | None = None
    license: str | None = None
    python_requires: str | None = None
    advisories: list[SecurityAdvisory] = Field(default_factory=list)
    last_checked: datetime | None = None
    is_dev_dependency: bool = False
    is_direct: bool = True


class DependencyUpdate(BaseModel):
    """A pending dependency update."""

    name: str
    current_version: str
    new_version: str
    update_type: str  # major, minor, patch
    breaking_changes: list[str] = Field(default_factory=list)
    changelog_url: str | None = None


class DependencyChecker:
    """
    Dependency management and update checking system.

    Features:
    - Parse requirements files and pyproject.toml
    - Check for updates via PyPI
    - Security vulnerability scanning
    - License compliance checking
    - Automated update suggestions
    """

    PYPI_API = "https://pypi.org/pypi/{package}/json"

    def __init__(self, project_root: Path | None = None):
        self.project_root = project_root or Path.cwd()
        self._dependencies: dict[str, DependencyInfo] = {}
        self._cache_ttl = timedelta(hours=1)

    def _parse_version_spec(self, spec: str) -> tuple[str, str]:
        """Parse a version specification like 'package>=1.0.0'."""
        # Match patterns like: package, package==1.0, package>=1.0,<2.0
        match = re.match(r"([a-zA-Z0-9_-]+)\s*([<>=!~].*)?", spec.strip())
        if match:
            name = match.group(1)
            version_spec = match.group(2) or ""

            # Extract the actual version number
            version_match = re.search(r"(\d+\.\d+(?:\.\d+)?)", version_spec)
            version = version_match.group(1) if version_match else ""

            return name.lower(), version

        return spec.strip().lower(), ""

    def parse_requirements_txt(self, filepath: Path | None = None) -> list[DependencyInfo]:
        """Parse requirements.txt file."""
        if filepath is None:
            filepath = self.project_root / "requirements.txt"

        if not filepath.exists():
            return []

        dependencies = []

        with open(filepath) as f:
            for line in f:
                line = line.strip()

                # Skip comments and empty lines
                if not line or line.startswith("#"):
                    continue

                # Skip -r references
                if line.startswith("-r") or line.startswith("--"):
                    continue

                name, version = self._parse_version_spec(line)

                dep = DependencyInfo(
                    name=name,
                    current_version=version,
                )
                dependencies.append(dep)
                self._dependencies[name] = dep

        return dependencies

    def parse_pyproject_toml(self, filepath: Path | None = None) -> list[DependencyInfo]:
        """Parse pyproject.toml for dependencies."""
        if filepath is None:
            filepath = self.project_root / "pyproject.toml"

        if not filepath.exists():
            return []

        dependencies = []

        try:
            import tomllib

            with open(filepath, "rb") as f:
                data = tomllib.load(f)

            # Parse [project.dependencies]
            project_deps = data.get("project", {}).get("dependencies", [])
            for spec in project_deps:
                name, version = self._parse_version_spec(spec)
                dep = DependencyInfo(
                    name=name,
                    current_version=version,
                    is_direct=True,
                )
                dependencies.append(dep)
                self._dependencies[name] = dep

            # Parse [project.optional-dependencies]
            optional = data.get("project", {}).get("optional-dependencies", {})
            for group, specs in optional.items():
                for spec in specs:
                    name, version = self._parse_version_spec(spec)
                    dep = DependencyInfo(
                        name=name,
                        current_version=version,
                        is_direct=True,
                        is_dev_dependency=group in ("dev", "test", "docs"),
                    )
                    if name not in self._dependencies:
                        dependencies.append(dep)
                        self._dependencies[name] = dep

        except Exception as e:
            logger.error("pyproject_parse_failed", error=str(e))

        return dependencies

    def get_installed_packages(self) -> dict[str, str]:
        """Get currently installed packages and versions."""
        try:
            result = subprocess.run(
                ["pip", "list", "--format=json"],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                import json

                packages = json.loads(result.stdout)
                return {pkg["name"].lower(): pkg["version"] for pkg in packages}
        except Exception as e:
            logger.error("pip_list_failed", error=str(e))

        return {}

    async def check_pypi(self, package_name: str) -> dict[str, Any] | None:
        """Check PyPI for package information."""
        import aiohttp

        url = self.PYPI_API.format(package=package_name)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            logger.warning(
                "pypi_check_failed",
                package=package_name,
                error=str(e),
            )

        return None

    def _compare_versions(self, current: str, latest: str) -> str:
        """Compare versions and return update type."""
        if not current or not latest:
            return "unknown"

        current_parts = [int(x) for x in current.split(".")[:3]]
        latest_parts = [int(x) for x in latest.split(".")[:3]]

        # Pad to 3 parts
        while len(current_parts) < 3:
            current_parts.append(0)
        while len(latest_parts) < 3:
            latest_parts.append(0)

        if latest_parts[0] > current_parts[0]:
            return "major"
        elif latest_parts[1] > current_parts[1]:
            return "minor"
        elif latest_parts[2] > current_parts[2]:
            return "patch"

        return "none"

    async def check_updates(self) -> list[DependencyUpdate]:
        """Check all dependencies for updates."""
        updates = []
        installed = self.get_installed_packages()

        for name, dep in self._dependencies.items():
            # Use installed version if available
            if name in installed:
                dep.current_version = installed[name]

            # Check PyPI
            pypi_info = await self.check_pypi(name)
            if not pypi_info:
                continue

            latest = pypi_info.get("info", {}).get("version", "")
            dep.latest_version = latest
            dep.description = pypi_info.get("info", {}).get("summary", "")
            dep.homepage = pypi_info.get("info", {}).get("home_page", "")
            dep.license = pypi_info.get("info", {}).get("license", "")
            dep.python_requires = pypi_info.get("info", {}).get("requires_python", "")
            dep.last_checked = datetime.now(UTC)

            # Determine status
            update_type = self._compare_versions(dep.current_version, latest)

            if update_type == "none":
                dep.status = DependencyStatus.UP_TO_DATE
            elif update_type == "major":
                dep.status = DependencyStatus.MAJOR_UPDATE
            else:
                dep.status = DependencyStatus.OUTDATED

            # Create update record if needed
            if update_type != "none":
                updates.append(
                    DependencyUpdate(
                        name=name,
                        current_version=dep.current_version,
                        new_version=latest,
                        update_type=update_type,
                        changelog_url=pypi_info.get("info", {})
                        .get("project_urls", {})
                        .get("Changelog"),
                    )
                )

        return updates

    async def check_security(self) -> list[tuple[str, SecurityAdvisory]]:
        """Check for security vulnerabilities using safety/pip-audit."""
        vulnerabilities = []

        try:
            # Try pip-audit first
            result = subprocess.run(
                ["pip-audit", "--format=json"],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0 or result.stdout:
                import json

                try:
                    data = json.loads(result.stdout)

                    for vuln in data.get("vulnerabilities", []):
                        advisory = SecurityAdvisory(
                            id=vuln.get("id", ""),
                            severity=vuln.get("severity", "unknown"),
                            title=vuln.get("description", ""),
                            vulnerable_versions=vuln.get("affected_versions", ""),
                            patched_versions=vuln.get("fixed_versions"),
                        )

                        package_name = vuln.get("name", "").lower()
                        if package_name in self._dependencies:
                            self._dependencies[package_name].advisories.append(advisory)
                            self._dependencies[
                                package_name
                            ].status = DependencyStatus.SECURITY_ISSUE

                        vulnerabilities.append((package_name, advisory))

                except json.JSONDecodeError:
                    pass

        except FileNotFoundError:
            logger.warning("pip_audit_not_installed")
        except Exception as e:
            logger.error("security_check_failed", error=str(e))

        return vulnerabilities

    def check_licenses(
        self,
        allowed: list[str] | None = None,
        forbidden: list[str] | None = None,
    ) -> list[tuple[str, str, bool]]:
        """
        Check dependency licenses for compliance.

        Returns list of (package_name, license, is_allowed).
        """
        allowed = allowed or [
            "MIT",
            "MIT License",
            "Apache",
            "Apache 2.0",
            "Apache-2.0",
            "Apache Software License",
            "BSD",
            "BSD-2-Clause",
            "BSD-3-Clause",
            "ISC",
            "MPL",
            "MPL-2.0",
            "LGPL",
            "Python Software Foundation License",
            "PSF",
        ]

        forbidden = forbidden or [
            "GPL",
            "GPLv2",
            "GPLv3",
            "GNU General Public License",
            "AGPL",
        ]

        results = []

        for name, dep in self._dependencies.items():
            if not dep.license:
                results.append((name, "UNKNOWN", True))
                continue

            license_str = dep.license.upper()

            # Check forbidden first
            is_forbidden = any(f.upper() in license_str for f in forbidden)
            if is_forbidden:
                results.append((name, dep.license, False))
                continue

            # Check allowed
            is_allowed = any(a.upper() in license_str for a in allowed)
            results.append((name, dep.license, is_allowed))

        return results

    def generate_requirements_txt(
        self,
        include_dev: bool = False,
        pinned: bool = True,
    ) -> str:
        """Generate requirements.txt content."""
        lines = [
            "# Generated by JiraFlow dependency checker",
            f"# Generated at: {datetime.now(UTC).isoformat()}",
            "",
        ]

        for name, dep in sorted(self._dependencies.items()):
            if dep.is_dev_dependency and not include_dev:
                continue

            version = dep.latest_version or dep.current_version
            if pinned and version:
                lines.append(f"{name}=={version}")
            elif version:
                lines.append(f"{name}>={version}")
            else:
                lines.append(name)

        return "\n".join(lines)

    def get_summary(self) -> dict[str, Any]:
        """Get dependency summary."""
        total = len(self._dependencies)

        by_status = {}
        for dep in self._dependencies.values():
            by_status[dep.status.value] = by_status.get(dep.status.value, 0) + 1

        security_issues = sum(1 for dep in self._dependencies.values() if dep.advisories)

        return {
            "total_dependencies": total,
            "direct_dependencies": sum(1 for d in self._dependencies.values() if d.is_direct),
            "dev_dependencies": sum(1 for d in self._dependencies.values() if d.is_dev_dependency),
            "by_status": by_status,
            "security_issues": security_issues,
        }


async def check_all_dependencies(project_root: Path | None = None) -> dict[str, Any]:
    """
    Comprehensive dependency check.

    Returns summary with updates and security issues.
    """
    checker = DependencyChecker(project_root)

    # Parse dependencies
    checker.parse_requirements_txt()
    checker.parse_pyproject_toml()

    # Check for updates
    updates = await checker.check_updates()

    # Check security
    vulnerabilities = await checker.check_security()

    # Check licenses
    license_issues = [
        (name, lic, allowed) for name, lic, allowed in checker.check_licenses() if not allowed
    ]

    return {
        "summary": checker.get_summary(),
        "updates": [u.model_dump() for u in updates],
        "vulnerabilities": [
            {"package": pkg, "advisory": adv.model_dump()} for pkg, adv in vulnerabilities
        ],
        "license_issues": license_issues,
    }


# Global dependency checker
dependency_checker = DependencyChecker()
