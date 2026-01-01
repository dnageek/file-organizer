"""
Path utilities for handling Windows and WSL path conversions.
"""
import os
import re
import platform
from pathlib import Path


def is_wsl():
    """Check if running in WSL."""
    try:
        with open('/proc/version', 'r') as f:
            return 'microsoft' in f.read().lower() or 'wsl' in f.read().lower()
    except:
        return False


def convert_windows_path_to_wsl(path):
    """
    Convert Windows path to WSL path.

    Examples:
        C:\\Users\\name\\file.pdf -> /mnt/c/Users/name/file.pdf
        C:/Users/name/file.pdf -> /mnt/c/Users/name/file.pdf
    """
    if not path:
        return path

    # Check if it's a Windows path (starts with drive letter)
    windows_path_pattern = r'^([A-Za-z]):[/\\](.*)$'
    match = re.match(windows_path_pattern, path)

    if match:
        drive = match.group(1).lower()
        rest = match.group(2)
        # Replace backslashes with forward slashes
        rest = rest.replace('\\', '/')
        wsl_path = f'/mnt/{drive}/{rest}'
        return wsl_path

    return path


def normalize_path(path):
    """
    Normalize path for the current environment.

    If running in WSL and given a Windows path, convert it.
    Otherwise, just resolve the path normally.
    """
    if not path:
        return path

    # Convert Windows path to WSL if needed
    if is_wsl():
        path = convert_windows_path_to_wsl(path)

    # Expand user home directory and resolve path
    path = os.path.expanduser(path)
    path = os.path.abspath(path)

    return path


def path_exists(path):
    """Check if a path exists, handling Windows/WSL conversion."""
    normalized = normalize_path(path)
    return os.path.exists(normalized)


def format_path_for_display(path):
    """Format path nicely for display in logs/UI."""
    if is_wsl():
        # Show both Windows and WSL paths in WSL environment
        windows_pattern = r'^([A-Za-z]):[/\\]'
        if re.match(windows_pattern, path):
            wsl_path = convert_windows_path_to_wsl(path)
            return f"{path} (converted to: {wsl_path})"
    return path
