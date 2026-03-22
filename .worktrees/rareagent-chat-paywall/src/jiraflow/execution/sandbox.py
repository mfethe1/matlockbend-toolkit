"""
Secure sandbox execution for untrusted code.

Provides isolated execution environment using:
- gVisor (runsc) for container isolation
- Resource limits (CPU, memory, disk, network)
- Timeout enforcement
- Output capture and sanitization
"""

import asyncio
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

import structlog

logger = structlog.get_logger()


class SandboxRuntime(str, Enum):
    """Available sandbox runtimes."""

    DOCKER = "docker"  # Standard Docker (less secure)
    GVISOR = "gvisor"  # gVisor runsc (recommended)
    FIRECRACKER = "firecracker"  # Firecracker microVM (most secure)
    NSJAIL = "nsjail"  # nsjail (lightweight)


class ExecutionStatus(str, Enum):
    """Execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    KILLED = "killed"


@dataclass
class SandboxConfig:
    """Configuration for sandbox execution."""

    # Runtime
    runtime: SandboxRuntime = SandboxRuntime.GVISOR
    image: str = "python:3.11-slim"

    # Resource limits
    memory_mb: int = 512
    cpu_cores: float = 1.0
    disk_mb: int = 1024
    timeout_seconds: int = 300

    # Network
    network_enabled: bool = False
    allowed_hosts: list[str] = field(default_factory=list)

    # Security
    read_only_root: bool = True
    no_new_privileges: bool = True
    drop_capabilities: bool = True

    # I/O
    max_output_bytes: int = 1_000_000  # 1MB
    capture_stderr: bool = True


@dataclass
class SandboxResult:
    """Result of sandbox execution."""

    status: ExecutionStatus
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    memory_peak_mb: float = 0
    cpu_time_ms: float = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    finished_at: datetime | None = None
    error: str | None = None

    @property
    def success(self) -> bool:
        """Check if execution was successful."""
        return self.status == ExecutionStatus.COMPLETED and self.exit_code == 0


class SecureSandbox:
    """
    Secure sandbox for executing untrusted code.

    Uses gVisor by default for strong isolation without
    the overhead of full VMs.

    Usage:
        sandbox = SecureSandbox()

        result = await sandbox.execute(
            command=["python", "script.py"],
            working_dir="/workspace",
            env={"API_KEY": "***"},
            files={"/workspace/script.py": "print('hello')"},
        )

        if result.success:
            print(result.stdout)
    """

    def __init__(self, config: SandboxConfig | None = None):
        self.config = config or SandboxConfig()
        self._check_runtime()

    def _check_runtime(self) -> None:
        """Check if required runtime is available."""
        if self.config.runtime == SandboxRuntime.GVISOR:
            # Check for runsc
            if not shutil.which("runsc"):
                logger.warning(
                    "gvisor_not_found",
                    fallback="docker",
                    message="gVisor (runsc) not found, falling back to Docker",
                )
                self.config.runtime = SandboxRuntime.DOCKER

    async def execute(
        self,
        command: list[str],
        working_dir: str = "/workspace",
        env: dict[str, str] | None = None,
        files: dict[str, str] | None = None,
        stdin: str | None = None,
    ) -> SandboxResult:
        """
        Execute command in sandbox.

        Args:
            command: Command and arguments to execute
            working_dir: Working directory inside container
            env: Environment variables
            files: Files to create in container {path: content}
            stdin: Input to pass to process

        Returns:
            SandboxResult with output and status
        """
        started_at = datetime.now(UTC)

        # Create temporary directory for files
        with tempfile.TemporaryDirectory() as tmpdir:
            # Write files to temp dir
            if files:
                for path, content in files.items():
                    # Ensure path is relative
                    rel_path = path.lstrip("/")
                    full_path = Path(tmpdir) / rel_path
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                    full_path.write_text(content)

            # Build Docker command
            docker_args = self._build_docker_command(
                command=command,
                working_dir=working_dir,
                env=env or {},
                mount_dir=tmpdir,
            )

            try:
                # Execute with timeout
                process = await asyncio.create_subprocess_exec(
                    *docker_args,
                    stdin=asyncio.subprocess.PIPE if stdin else None,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )

                try:
                    stdout, stderr = await asyncio.wait_for(
                        process.communicate(input=stdin.encode() if stdin else None),
                        timeout=self.config.timeout_seconds,
                    )

                    finished_at = datetime.now(UTC)
                    duration_ms = (finished_at - started_at).total_seconds() * 1000

                    # Truncate output if too large
                    stdout_str = self._truncate_output(stdout.decode("utf-8", errors="replace"))
                    stderr_str = self._truncate_output(stderr.decode("utf-8", errors="replace"))

                    return SandboxResult(
                        status=ExecutionStatus.COMPLETED,
                        exit_code=process.returncode or 0,
                        stdout=stdout_str,
                        stderr=stderr_str,
                        duration_ms=duration_ms,
                        started_at=started_at,
                        finished_at=finished_at,
                    )

                except TimeoutError:
                    # Kill the process
                    process.kill()
                    await process.wait()

                    return SandboxResult(
                        status=ExecutionStatus.TIMEOUT,
                        exit_code=-1,
                        stdout="",
                        stderr="",
                        duration_ms=self.config.timeout_seconds * 1000,
                        started_at=started_at,
                        error=f"Execution timed out after {self.config.timeout_seconds}s",
                    )

            except Exception as e:
                logger.error("sandbox_execution_failed", error=str(e))
                return SandboxResult(
                    status=ExecutionStatus.FAILED,
                    exit_code=-1,
                    stdout="",
                    stderr="",
                    duration_ms=0,
                    started_at=started_at,
                    error=str(e),
                )

    def _build_docker_command(
        self,
        command: list[str],
        working_dir: str,
        env: dict[str, str],
        mount_dir: str,
    ) -> list[str]:
        """Build the Docker run command with security options."""
        args = ["docker", "run", "--rm"]

        # Runtime selection
        if self.config.runtime == SandboxRuntime.GVISOR:
            args.extend(["--runtime=runsc"])

        # Resource limits
        args.extend(
            [
                f"--memory={self.config.memory_mb}m",
                f"--cpus={self.config.cpu_cores}",
                f"--storage-opt=size={self.config.disk_mb}m",
            ]
        )

        # Security options
        if self.config.no_new_privileges:
            args.append("--security-opt=no-new-privileges")

        if self.config.drop_capabilities:
            args.append("--cap-drop=ALL")

        if self.config.read_only_root:
            args.append("--read-only")
            # Need tmpfs for /tmp
            args.extend(["--tmpfs", "/tmp:rw,noexec,nosuid,size=64m"])

        # Network
        if not self.config.network_enabled:
            args.append("--network=none")

        # PID limit to prevent fork bombs
        args.extend(["--pids-limit", "100"])

        # User (run as non-root)
        args.extend(["--user", "1000:1000"])

        # Mount working directory
        args.extend(["-v", f"{mount_dir}:{working_dir}:rw"])
        args.extend(["-w", working_dir])

        # Environment variables (sanitized)
        for key, value in env.items():
            # Don't pass sensitive-looking values through
            if any(s in key.upper() for s in ["SECRET", "PASSWORD", "TOKEN", "KEY"]):
                args.extend(["-e", f"{key}=***REDACTED***"])
            else:
                args.extend(["-e", f"{key}={value}"])

        # Image
        args.append(self.config.image)

        # Command
        args.extend(command)

        return args

    def _truncate_output(self, output: str) -> str:
        """Truncate output to max size."""
        max_chars = self.config.max_output_bytes
        if len(output) > max_chars:
            return (
                output[:max_chars] + f"\n... [truncated, {len(output) - max_chars} bytes omitted]"
            )
        return output

    async def execute_python(
        self,
        code: str,
        env: dict[str, str] | None = None,
    ) -> SandboxResult:
        """
        Execute Python code in sandbox.

        Convenience method for running Python scripts.
        """
        return await self.execute(
            command=["python", "-c", code],
            env=env,
        )

    async def execute_script(
        self,
        script_content: str,
        script_name: str = "script.py",
        env: dict[str, str] | None = None,
    ) -> SandboxResult:
        """
        Execute a script file in sandbox.

        Creates the script file and runs it.
        """
        return await self.execute(
            command=["python", f"/workspace/{script_name}"],
            files={f"/workspace/{script_name}": script_content},
            env=env,
        )


class SandboxPool:
    """
    Pool of pre-warmed sandboxes for faster execution.

    Maintains warm containers ready to execute code.
    """

    def __init__(
        self,
        config: SandboxConfig | None = None,
        pool_size: int = 3,
    ):
        self.config = config or SandboxConfig()
        self.pool_size = pool_size
        self._available: list[str] = []  # Container IDs
        self._in_use: set[str] = set()

    async def warm_up(self) -> None:
        """Pre-create containers for the pool."""
        for _ in range(self.pool_size):
            container_id = await self._create_container()
            self._available.append(container_id)

        logger.info("sandbox_pool_warmed", pool_size=self.pool_size)

    async def _create_container(self) -> str:
        """Create a new container."""
        # Create container without starting
        process = await asyncio.create_subprocess_exec(
            "docker",
            "create",
            "--runtime=runsc" if self.config.runtime == SandboxRuntime.GVISOR else "",
            f"--memory={self.config.memory_mb}m",
            "--network=none",
            "--cap-drop=ALL",
            self.config.image,
            "sleep",
            "infinity",
            stdout=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        return stdout.decode().strip()

    async def acquire(self) -> str:
        """Acquire a container from the pool."""
        if not self._available:
            # Create on demand if pool exhausted
            container_id = await self._create_container()
        else:
            container_id = self._available.pop()

        self._in_use.add(container_id)
        return container_id

    async def release(self, container_id: str) -> None:
        """Release a container back to the pool."""
        self._in_use.discard(container_id)

        # Reset container state
        await asyncio.create_subprocess_exec(
            "docker",
            "exec",
            container_id,
            "rm",
            "-rf",
            "/workspace/*",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )

        self._available.append(container_id)

    async def shutdown(self) -> None:
        """Shutdown all containers in pool."""
        all_containers = self._available + list(self._in_use)

        for container_id in all_containers:
            await asyncio.create_subprocess_exec(
                "docker",
                "rm",
                "-f",
                container_id,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )

        self._available.clear()
        self._in_use.clear()

        logger.info("sandbox_pool_shutdown")


def create_sandbox(
    runtime: str = "auto",
    memory_mb: int = 512,
    timeout_seconds: int = 300,
    network_enabled: bool = False,
) -> SecureSandbox:
    """
    Create a sandbox with common defaults.

    Args:
        runtime: "gvisor", "docker", or "auto" (detect best available)
        memory_mb: Memory limit
        timeout_seconds: Execution timeout
        network_enabled: Allow network access

    Returns:
        Configured SecureSandbox
    """
    if runtime == "auto":
        if shutil.which("runsc"):
            selected_runtime = SandboxRuntime.GVISOR
        else:
            selected_runtime = SandboxRuntime.DOCKER
    else:
        selected_runtime = SandboxRuntime(runtime)

    config = SandboxConfig(
        runtime=selected_runtime,
        memory_mb=memory_mb,
        timeout_seconds=timeout_seconds,
        network_enabled=network_enabled,
    )

    return SecureSandbox(config)
