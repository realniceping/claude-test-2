#!/usr/bin/env python3
"""
File Manager Pro - Main Entry Point
A flexible file manager with AI-powered document analysis
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui_main import main

if __name__ == "__main__":
    main()
