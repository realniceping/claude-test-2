"""
File Manager module for scanning, sorting, and managing files
"""
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Callable
import mimetypes


class FileItem:
    """Represents a single file or directory"""

    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.is_dir = path.is_dir()

    @property
    def extension(self) -> str:
        """Get file extension"""
        return self.path.suffix.lower() if not self.is_dir else "Папка"

    @property
    def file_type(self) -> str:
        """Get human-readable file type"""
        if self.is_dir:
            return "Папка"

        mime_type = mimetypes.guess_type(self.path)[0]
        if mime_type:
            return mime_type.split("/")[0].title()
        return "Неизвестный"

    @property
    def size(self) -> int:
        """Get file size in bytes"""
        try:
            return self.path.stat().st_size if not self.is_dir else 0
        except:
            return 0

    @property
    def size_str(self) -> str:
        """Get human-readable file size"""
        size = self.size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

    @property
    def modified_date(self) -> datetime:
        """Get file modification date"""
        try:
            return datetime.fromtimestamp(self.path.stat().st_mtime)
        except:
            return datetime.now()

    @property
    def modified_date_str(self) -> str:
        """Get formatted modification date"""
        return self.modified_date.strftime("%d.%m.%Y %H:%M")

    @property
    def version(self) -> str:
        """Extract version from filename (e.g., v1.0, rev2)"""
        name = self.path.stem.lower()

        # Look for version patterns
        import re
        patterns = [
            r'v\d+\.?\d*\.?\d*',  # v1, v1.0, v1.0.0
            r'rev\d+',             # rev1, rev2
            r'version\d+',         # version1
            r'_\d+\.?\d*',        # _1, _1.0
        ]

        for pattern in patterns:
            match = re.search(pattern, name)
            if match:
                return match.group(0)
        return "-"


class FileManager:
    """Main file manager class"""

    def __init__(self):
        self.current_path: Path = Path.home()
        self.files: List[FileItem] = []
        self.sort_by = "Название"
        self.sort_reverse = False
        self.filter_type: Optional[str] = None

    def set_path(self, path: str | Path) -> bool:
        """Set the current directory path"""
        try:
            p = Path(path)
            if p.is_dir():
                self.current_path = p
                return True
        except:
            pass
        return False

    def scan_directory(self, progress_callback: Optional[Callable] = None) -> bool:
        """Scan the current directory and load files"""
        try:
            items = []

            # Add parent directory option if not at root
            if self.current_path.parent != self.current_path:
                items.append(FileItem(self.current_path.parent))

            # List all items in directory
            try:
                all_items = list(self.current_path.iterdir())
            except PermissionError:
                return False

            # Sort items: directories first, then files
            dirs = [i for i in all_items if i.is_dir()]
            files = [i for i in all_items if i.is_file()]

            for item in dirs + files:
                try:
                    items.append(FileItem(item))
                    if progress_callback:
                        progress_callback(len(items))
                except:
                    continue

            self.files = items
            self.apply_sorting()
            return True
        except Exception as e:
            print(f"Error scanning directory: {e}")
            return False

    def apply_sorting(self):
        """Apply current sorting settings to files"""
        sort_key_map = {
            "Название": lambda x: x.name.lower(),
            "Тип файла": lambda x: (x.file_type, x.name.lower()),
            "Дата изменения": lambda x: x.modified_date,
            "Размер": lambda x: x.size,
            "Версия": lambda x: (x.version, x.name.lower()),
        }

        key_func = sort_key_map.get(self.sort_by, lambda x: x.name.lower())
        self.files.sort(key=key_func, reverse=self.sort_reverse)

    def set_sort(self, sort_by: str, reverse: bool = False):
        """Set sorting method"""
        self.sort_by = sort_by
        self.sort_reverse = reverse
        self.apply_sorting()

    def set_filter(self, file_type: Optional[str] = None):
        """Set file type filter"""
        self.filter_type = file_type

    def get_filtered_files(self) -> List[FileItem]:
        """Get files with current filter applied"""
        if not self.filter_type:
            return self.files

        return [f for f in self.files if f.file_type.lower() == self.filter_type.lower()]

    def get_file_info(self, file_item: FileItem) -> Dict:
        """Get detailed information about a file"""
        return {
            "name": file_item.name,
            "path": str(file_item.path),
            "type": file_item.file_type,
            "size": file_item.size_str,
            "modified": file_item.modified_date_str,
            "version": file_item.version,
            "is_dir": file_item.is_dir,
            "extension": file_item.extension,
        }
