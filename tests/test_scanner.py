"""Unit tests for the YANG scanner module."""

import os
import tempfile
from pathlib import Path

import pytest

from yang_kg.scanner import YANGFile, YANGScanner


class TestYANGScanner:
    """Test cases for YANGScanner class."""

    @pytest.fixture
    def scanner(self):
        """Create a YANGScanner instance for testing."""
        return YANGScanner()

    @pytest.fixture
    def fixture_dir(self):
        """Return path to test fixtures directory."""
        return Path(__file__).parent / "fixtures" / "sample_yang"

    def test_scanner_initialization_default(self):
        """Test scanner initialization with default extensions."""
        scanner = YANGScanner()
        assert scanner.extensions == ['.yang']

    def test_scanner_initialization_custom_extensions(self):
        """Test scanner initialization with custom extensions."""
        scanner = YANGScanner(extensions=['.yang', '.yin'])
        assert scanner.extensions == ['.yang', '.yin']

    def test_scan_directory_recursive(self, scanner, fixture_dir):
        """Test recursive scanning of directories."""
        yang_files = scanner.scan_directory(str(fixture_dir), recursive=True)
        
        # Should find 3 YANG files in total
        assert len(yang_files) == 3
        
        # Verify all files are Path objects
        assert all(isinstance(f, Path) for f in yang_files)
        
        # Verify all files have .yang extension
        assert all(f.suffix == '.yang' for f in yang_files)
        
        # Check that specific files are found
        file_names = [f.name for f in yang_files]
        assert 'test-module.yang' in file_names
        assert 'nested-module.yang' in file_names
        assert 'deep-module.yang' in file_names

    def test_scan_directory_non_recursive(self, scanner, fixture_dir):
        """Test non-recursive scanning (only top-level directory)."""
        yang_files = scanner.scan_directory(str(fixture_dir), recursive=False)
        
        # Should only find 1 YANG file at the top level
        assert len(yang_files) == 1
        assert yang_files[0].name == 'test-module.yang'

    def test_scan_directory_nonexistent_path(self, scanner):
        """Test scanning a nonexistent directory."""
        with pytest.raises(FileNotFoundError):
            scanner.scan_directory("/nonexistent/path")

    def test_scan_directory_file_path(self, scanner, fixture_dir):
        """Test scanning with a file path instead of directory."""
        file_path = fixture_dir / "test-module.yang"
        with pytest.raises(NotADirectoryError):
            scanner.scan_directory(str(file_path))

    def test_scan_directory_excludes_non_yang_files(self, scanner, fixture_dir):
        """Test that non-YANG files are excluded from results."""
        yang_files = scanner.scan_directory(str(fixture_dir), recursive=True)
        
        # Verify .txt file is not included
        file_names = [f.name for f in yang_files]
        assert 'not-a-yang-file.txt' not in file_names

    def test_scan_directory_with_metadata(self, scanner, fixture_dir):
        """Test scanning with file metadata."""
        yang_files = scanner.scan_directory_with_metadata(str(fixture_dir))
        
        assert len(yang_files) == 3
        
        for yang_file in yang_files:
            assert isinstance(yang_file, YANGFile)
            assert isinstance(yang_file.path, Path)
            assert yang_file.size > 0
            assert yang_file.modified_date is not None
            
    def test_yang_file_str_representation(self, scanner, fixture_dir):
        """Test YANGFile string representation."""
        yang_files = scanner.scan_directory_with_metadata(str(fixture_dir))
        
        if yang_files:
            yang_file = yang_files[0]
            str_repr = str(yang_file)
            assert str(yang_file.path) in str_repr
            assert str(yang_file.size) in str_repr

    def test_get_statistics(self, scanner, fixture_dir):
        """Test statistics generation."""
        stats = scanner.get_statistics(str(fixture_dir))
        
        assert stats['count'] == 3
        assert stats['total_size'] > 0
        assert stats['average_size'] > 0
        assert stats['oldest_file'] is not None
        assert stats['newest_file'] is not None

    def test_get_statistics_empty_directory(self, scanner):
        """Test statistics for directory with no YANG files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            stats = scanner.get_statistics(tmpdir)
            
            assert stats['count'] == 0
            assert stats['total_size'] == 0
            assert stats['average_size'] == 0
            assert stats['oldest_file'] is None
            assert stats['newest_file'] is None

    def test_scan_with_symlinks_not_followed(self, scanner, fixture_dir):
        """Test that symlinks are not followed by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            # Create a symlink to a YANG file
            target = fixture_dir / "test-module.yang"
            symlink = tmpdir_path / "symlink.yang"
            
            if os.name != 'nt':  # Skip on Windows
                symlink.symlink_to(target)
                
                # Scan without following symlinks
                yang_files = scanner.scan_directory(str(tmpdir), follow_symlinks=False)
                assert len(yang_files) == 0
                
                # Scan with following symlinks
                yang_files = scanner.scan_directory(str(tmpdir), follow_symlinks=True)
                assert len(yang_files) == 1

    def test_files_sorted_by_path(self, scanner, fixture_dir):
        """Test that returned files are sorted by path."""
        yang_files = scanner.scan_directory(str(fixture_dir))
        
        # Verify files are sorted
        sorted_files = sorted(yang_files)
        assert yang_files == sorted_files

    def test_scan_models_directory_structure(self):
        """Test scanning actual models/ directory structure if it exists."""
        scanner = YANGScanner()
        models_dir = Path("/root/nmop/models")
        
        if models_dir.exists():
            # Test that scanner can handle the actual directory structure
            yang_files = scanner.scan_directory(str(models_dir), recursive=True)
            
            # Just verify it doesn't crash and returns a list
            assert isinstance(yang_files, list)
            assert all(isinstance(f, Path) for f in yang_files)
            
            # Get statistics
            stats = scanner.get_statistics(str(models_dir))
            assert stats['count'] >= 0


class TestYANGFile:
    """Test cases for YANGFile dataclass."""

    def test_yang_file_creation(self):
        """Test creating a YANGFile object."""
        from datetime import datetime
        
        path = Path("/test/file.yang")
        size = 1024
        modified = datetime.now()
        
        yang_file = YANGFile(path=path, size=size, modified_date=modified)
        
        assert yang_file.path == path
        assert yang_file.size == size
        assert yang_file.modified_date == modified
