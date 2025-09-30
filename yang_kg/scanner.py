"""Scanner module for discovering YANG files in directories."""

import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class YANGFile:
    """Metadata for a discovered YANG file."""
    
    path: Path
    size: int
    modified_date: datetime
    
    def __str__(self) -> str:
        return f"{self.path} ({self.size} bytes, modified: {self.modified_date})"


class YANGScanner:
    """Scanner for discovering YANG files in directory structures."""
    
    def __init__(self, extensions: Optional[List[str]] = None) -> None:
        """Initialize the YANG scanner.
        
        Args:
            extensions: List of file extensions to scan for (default: ['.yang'])
        """
        self.extensions = extensions or ['.yang']
        logger.info(f"Initialized YANGScanner with extensions: {self.extensions}")
    
    def scan_directory(
        self, 
        path: str, 
        recursive: bool = True,
        follow_symlinks: bool = False
    ) -> List[Path]:
        """Scan a directory for YANG files.
        
        Args:
            path: Directory path to scan
            recursive: If True, scan subdirectories recursively
            follow_symlinks: If True, follow symbolic links
            
        Returns:
            List of Path objects for discovered YANG files
            
        Raises:
            FileNotFoundError: If the specified path does not exist
            NotADirectoryError: If the specified path is not a directory
        """
        scan_path = Path(path)
        
        if not scan_path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")
        
        if not scan_path.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {path}")
        
        logger.info(f"Scanning directory: {scan_path} (recursive={recursive})")
        
        yang_files: List[Path] = []
        
        if recursive:
            for ext in self.extensions:
                # Use rglob for recursive search
                pattern = f"**/*{ext}"
                for file_path in scan_path.rglob(f"*{ext}"):
                    if file_path.is_file():
                        # Handle symlinks based on follow_symlinks parameter
                        if file_path.is_symlink() and not follow_symlinks:
                            logger.debug(f"Skipping symlink: {file_path}")
                            continue
                        yang_files.append(file_path)
                        logger.debug(f"Found YANG file: {file_path}")
        else:
            for ext in self.extensions:
                for file_path in scan_path.glob(f"*{ext}"):
                    if file_path.is_file():
                        if file_path.is_symlink() and not follow_symlinks:
                            logger.debug(f"Skipping symlink: {file_path}")
                            continue
                        yang_files.append(file_path)
                        logger.debug(f"Found YANG file: {file_path}")
        
        # Sort files by path for consistent ordering
        yang_files.sort()
        
        logger.info(f"Scan complete. Found {len(yang_files)} YANG file(s)")
        
        return yang_files
    
    def scan_directory_with_metadata(
        self,
        path: str,
        recursive: bool = True,
        follow_symlinks: bool = False
    ) -> List[YANGFile]:
        """Scan directory and return files with metadata.
        
        Args:
            path: Directory path to scan
            recursive: If True, scan subdirectories recursively
            follow_symlinks: If True, follow symbolic links
            
        Returns:
            List of YANGFile objects with metadata
        """
        yang_paths = self.scan_directory(path, recursive, follow_symlinks)
        
        yang_files_with_metadata: List[YANGFile] = []
        
        for file_path in yang_paths:
            try:
                stat_info = file_path.stat()
                yang_file = YANGFile(
                    path=file_path,
                    size=stat_info.st_size,
                    modified_date=datetime.fromtimestamp(stat_info.st_mtime)
                )
                yang_files_with_metadata.append(yang_file)
                logger.debug(f"File metadata: {yang_file}")
            except OSError as e:
                logger.warning(f"Could not get metadata for {file_path}: {e}")
                continue
        
        return yang_files_with_metadata
    
    def get_statistics(self, path: str, recursive: bool = True) -> dict:
        """Get statistics about YANG files in a directory.
        
        Args:
            path: Directory path to scan
            recursive: If True, scan subdirectories recursively
            
        Returns:
            Dictionary with statistics (count, total_size, etc.)
        """
        yang_files = self.scan_directory_with_metadata(path, recursive)
        
        if not yang_files:
            return {
                'count': 0,
                'total_size': 0,
                'average_size': 0,
                'oldest_file': None,
                'newest_file': None
            }
        
        total_size = sum(f.size for f in yang_files)
        oldest_file = min(yang_files, key=lambda f: f.modified_date)
        newest_file = max(yang_files, key=lambda f: f.modified_date)
        
        return {
            'count': len(yang_files),
            'total_size': total_size,
            'average_size': total_size // len(yang_files) if yang_files else 0,
            'oldest_file': str(oldest_file.path),
            'newest_file': str(newest_file.path)
        }
