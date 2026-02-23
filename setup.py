"""
Setup script for File Manager Pro
"""
import os
import sys
import subprocess
from pathlib import Path


def install_dependencies():
    """Install Python dependencies"""
    print("Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        return True
    except subprocess.CalledProcessError:
        print("Error: Failed to install dependencies")
        return False


def setup_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(".env")
    example_file = Path(".env.example")

    if not env_file.exists() and example_file.exists():
        print("Creating .env file from template...")
        env_file.write_text(example_file.read_text())
        print(f"Created {env_file}")
        print("Please edit .env and add your ANTHROPIC_API_KEY")
        return True
    elif not env_file.exists():
        print("Error: .env.example not found")
        return False
    else:
        print(f"{env_file} already exists")
        return True


def create_shortcuts():
    """Create shortcuts for easy launching"""
    print("Creating launcher scripts...")

    # Create Python launcher
    launcher_content = """#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gui_main import main
if __name__ == "__main__":
    main()
"""

    launcher_file = Path("launcher.py")
    launcher_file.write_text(launcher_content)
    print(f"Created {launcher_file}")

    return True


def main():
    """Main setup function"""
    print("=" * 50)
    print("File Manager Pro - Setup")
    print("=" * 50)
    print()

    # Install dependencies
    if not install_dependencies():
        sys.exit(1)

    print()

    # Setup environment
    if not setup_env_file():
        sys.exit(1)

    print()

    # Create shortcuts
    if not create_shortcuts():
        sys.exit(1)

    print()
    print("=" * 50)
    print("Setup Complete!")
    print("=" * 50)
    print()
    print("To run the application:")
    print("  python main.py")
    print()
    print("Don't forget to configure your API key in .env!")
    print()


if __name__ == "__main__":
    main()
