"""Optional stdio MCP interface. No cloud dispatch, setup or credentials."""
import json
import subprocess
import sys
from pathlib import Path

from ios_archive import inspect, package, require


def server(root, allow_build):
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ValueError("Install the optional MCP dependency with python3 -m pip install mcp==1.30.0") from exc
    root = root.resolve(strict=True)
    require(root.is_dir() and root != Path(root.anchor), "Choose a dedicated project directory")
    app = FastMCP("IPA Builder", instructions="Use paths relative to the configured project root.")

    def inside(value):
        require(not Path(value).is_absolute(), "Expected a relative path")
        path = (root / value).resolve(strict=True)
        require(path == root or root in path.parents, "Path outside project root")
        return path

    def execute(*args):
        # Isolated Python import path even if the user's project contains Python files.
        result = subprocess.run([sys.executable, "-E", str(Path(__file__).with_name("ipa.py")), *args],
                                cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, timeout=1800)
        if result.returncode:
            raise ValueError(result.stderr[-2000:] or "Command failed")
        return json.loads(result.stdout)

    @app.tool()
    def ipa_doctor() -> dict:
        """Check toolchain and SDK availability on this machine."""
        return execute("doctor")

    @app.tool()
    def ipa_inspect(path: str) -> dict:
        """Inspect a project-relative IPA without extracting it."""
        target = inside(path)
        require(target.is_file() and target.suffix == ".ipa", "Expected an .ipa file")
        return inspect(target)

    if allow_build:
        def destination(filename):
            require(Path(filename).name == filename and filename.endswith(".ipa"),
                    "Supply a filename ending in .ipa")
            folder = root / "dist"
            require(not folder.is_symlink(), "Refusing a linked output directory")
            return folder / filename

        @app.tool()
        def ipa_pack(path: str, filename: str = "App.ipa") -> dict:
            """Package a device .app in dist without replacing existing files."""
            return package(inside(path), destination(filename))

        @app.tool()
        def ipa_build(project: str = ".", scheme: str = "", filename: str = "App.ipa") -> dict:
            """Execute a trusted project build. SwiftPM or Xcode with a shared scheme."""
            path = inside(project)
            require(path.is_dir(), "Expected a project directory")
            args = ["build", str(path), "-o", str(destination(filename))]
            if scheme:
                args.append("--scheme=" + scheme)
            return execute(*args)

    return app


def config(client, root, allow_build):
    """Emit a client snippet without modifying settings or granting permissions."""
    import json
    root = root.resolve(strict=True)
    require(root.is_dir() and root != Path(root.anchor), "Choose a dedicated project directory")
    args = [str(Path(__file__).with_name("ipa.py").resolve()), "mcp", "--root", str(root)]
    if allow_build:
        args.append("--allow-build")
    if client == "codex":
        return ("[mcp_servers.ipa-builder]\ncommand = " + json.dumps(sys.executable)
                + "\nargs = " + json.dumps(args, ensure_ascii=False))
    if client == "opencode":
        return {"mcp": {"ipa-builder": {"type": "local", "command": [sys.executable, *args]}}}
    return {"mcpServers": {"ipa-builder": {"command": sys.executable, "args": args}}}
