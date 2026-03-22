"""JiraFlow Python SDK setup."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="jiraflow-sdk",
    version="1.0.0",
    author="JiraFlow Team",
    author_email="support@jiraflow.dev",
    description="Official Python SDK for the JiraFlow API",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/jiraflow/jiraflow-python",
    project_urls={
        "Documentation": "https://docs.jiraflow.dev/sdk/python",
        "Bug Tracker": "https://github.com/jiraflow/jiraflow-python/issues",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.10",
    install_requires=[
        "httpx>=0.25.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "respx>=0.20.0",
        ],
    },
)
