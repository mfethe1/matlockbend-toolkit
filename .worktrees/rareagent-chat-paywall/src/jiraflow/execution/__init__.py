"""
Secure code execution with sandboxing and resource management.
"""

from jiraflow.execution.git_sparse import (
    GitSparseManager,
    SparseCheckoutConfig,
    WorkspaceInfo,
    create_sparse_workspace,
)
from jiraflow.execution.sandbox import (
    ExecutionStatus,
    SandboxConfig,
    SandboxPool,
    SandboxResult,
    SandboxRuntime,
    SecureSandbox,
    create_sandbox,
)

__all__ = [
    # Sandbox
    "ExecutionStatus",
    "SandboxConfig",
    "SandboxPool",
    "SandboxResult",
    "SandboxRuntime",
    "SecureSandbox",
    "create_sandbox",
    # Git
    "GitSparseManager",
    "SparseCheckoutConfig",
    "WorkspaceInfo",
    "create_sparse_workspace",
]
