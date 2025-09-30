"""Unit tests for the CLI module."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from yang_kg.cli import cli


class TestCLI:
    """Test cases for CLI commands."""

    @pytest.fixture
    def runner(self):
        """Create a CLI test runner."""
        return CliRunner()

    @pytest.fixture
    def test_fixtures_dir(self):
        """Return path to test fixtures directory."""
        return Path(__file__).parent / "fixtures" / "sample_yang"

    @pytest.fixture
    def ietf_models_dir(self):
        """Return path to IETF models directory."""
        return Path("/root/nmop/models/ietf")

    def test_cli_help(self, runner):
        """Test CLI help command."""
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'YANG Knowledge Graph Tool' in result.output
        assert 'scan' in result.output
        assert 'validate' in result.output
        assert 'info' in result.output

    def test_cli_version(self, runner):
        """Test CLI version option."""
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert '0.1.0' in result.output

    def test_scan_help(self, runner):
        """Test scan command help."""
        result = runner.invoke(cli, ['scan', '--help'])
        assert result.exit_code == 0
        assert 'Scan directory for YANG files' in result.output
        assert '--recursive' in result.output
        assert '--output' in result.output

    def test_scan_fixture_directory(self, runner, test_fixtures_dir):
        """Test scanning fixture directory."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        result = runner.invoke(cli, ['scan', str(test_fixtures_dir)])
        assert result.exit_code == 0
        assert 'Scanning directory' in result.output
        assert 'Found 3 YANG file(s)' in result.output
        assert 'Successfully parsed' in result.output

    def test_scan_with_stats(self, runner, test_fixtures_dir):
        """Test scan with statistics option."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        result = runner.invoke(cli, ['scan', str(test_fixtures_dir), '--stats'])
        assert result.exit_code == 0
        assert 'STATISTICS' in result.output
        assert 'Total files:' in result.output
        assert 'Total size:' in result.output
        assert 'Average size:' in result.output

    def test_scan_non_recursive(self, runner, test_fixtures_dir):
        """Test non-recursive scan."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        result = runner.invoke(cli, ['scan', str(test_fixtures_dir), '--no-recursive'])
        assert result.exit_code == 0
        assert 'Found 1 YANG file(s)' in result.output

    def test_scan_nonexistent_directory(self, runner):
        """Test scanning a nonexistent directory."""
        result = runner.invoke(cli, ['scan', '/nonexistent/directory'])
        assert result.exit_code == 2  # Click exits with 2 for bad arguments
        assert 'does not exist' in result.output.lower()

    def test_scan_empty_directory(self, runner, tmp_path):
        """Test scanning an empty directory."""
        result = runner.invoke(cli, ['scan', str(tmp_path)])
        assert result.exit_code == 0
        assert 'No YANG files found' in result.output

    def test_scan_with_verbose(self, runner, test_fixtures_dir):
        """Test scan with verbose flag."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        result = runner.invoke(cli, ['--verbose', 'scan', str(test_fixtures_dir)])
        assert result.exit_code == 0

    def test_validate_help(self, runner):
        """Test validate command help."""
        result = runner.invoke(cli, ['validate', '--help'])
        assert result.exit_code == 0
        assert 'Validate YANG models' in result.output

    def test_validate_fixture_directory(self, runner, test_fixtures_dir):
        """Test validating fixture directory."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        result = runner.invoke(cli, ['validate', str(test_fixtures_dir)])
        assert result.exit_code == 0
        assert 'Validating' in result.output
        assert 'Valid:' in result.output

    def test_validate_single_file(self, runner, test_fixtures_dir):
        """Test validating a single file."""
        yang_file = test_fixtures_dir / "test-module.yang"
        
        if not yang_file.exists():
            pytest.skip("Test fixture not found")
        
        result = runner.invoke(cli, ['validate', str(yang_file)])
        assert result.exit_code == 0
        assert 'Validating' in result.output
        assert 'Valid:' in result.output

    def test_validate_nonexistent_path(self, runner):
        """Test validating a nonexistent path."""
        result = runner.invoke(cli, ['validate', '/nonexistent/path'])
        assert result.exit_code == 2

    def test_info_help(self, runner):
        """Test info command help."""
        result = runner.invoke(cli, ['info', '--help'])
        assert result.exit_code == 0
        assert 'Display detailed information' in result.output

    def test_info_fixture_file(self, runner, test_fixtures_dir):
        """Test info command on fixture file."""
        yang_file = test_fixtures_dir / "test-module.yang"
        
        if not yang_file.exists():
            pytest.skip("Test fixture not found")
        
        result = runner.invoke(cli, ['info', str(yang_file)])
        assert result.exit_code == 0
        assert 'MODULE INFORMATION' in result.output
        assert 'test-module' in result.output
        assert 'Namespace:' in result.output
        assert 'STRUCTURE' in result.output

    def test_info_ietf_interfaces(self, runner, ietf_models_dir):
        """Test info command on ietf-interfaces."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        result = runner.invoke(cli, ['info', str(yang_file)])
        assert result.exit_code == 0
        assert 'ietf-interfaces' in result.output
        assert 'IDENTITIES' in result.output
        assert 'IMPORTS' in result.output
        assert 'STRUCTURE' in result.output

    def test_info_directory_error(self, runner, test_fixtures_dir):
        """Test info command on directory (should fail)."""
        result = runner.invoke(cli, ['info', str(test_fixtures_dir)])
        assert result.exit_code == 1
        assert 'must be a file' in result.output

    def test_info_non_yang_file(self, runner, test_fixtures_dir):
        """Test info command on non-YANG file."""
        txt_file = test_fixtures_dir / "not-a-yang-file.txt"
        
        if not txt_file.exists():
            pytest.skip("Test fixture not found")
        
        result = runner.invoke(cli, ['info', str(txt_file)])
        assert result.exit_code == 1
        assert '.yang extension' in result.output

    def test_scan_real_models(self, runner, ietf_models_dir):
        """Test scanning real IETF models."""
        if not ietf_models_dir.exists():
            pytest.skip("IETF models directory not found")
        
        result = runner.invoke(cli, ['scan', str(ietf_models_dir)])
        assert result.exit_code == 0
        assert 'Found' in result.output
        assert 'Successfully parsed' in result.output
        assert 'SUMMARY' in result.output

    def test_validate_real_models(self, runner, ietf_models_dir):
        """Test validating real IETF models."""
        if not ietf_models_dir.exists():
            pytest.skip("IETF models directory not found")
        
        result = runner.invoke(cli, ['validate', str(ietf_models_dir)])
        assert result.exit_code == 0
        assert 'Valid:' in result.output

    def test_scan_with_output_option(self, runner, test_fixtures_dir, tmp_path):
        """Test scan with output file specified."""
        if not test_fixtures_dir.exists():
            pytest.skip("Test fixtures not found")
        
        output_file = tmp_path / "output.ttl"
        result = runner.invoke(cli, ['scan', str(test_fixtures_dir), '--output', str(output_file)])
        assert result.exit_code == 0
        # Note: Full output generation not yet implemented
        assert 'Phase 2' in result.output


class TestCLIEdgeCases:
    """Test edge cases and error handling."""

    @pytest.fixture
    def runner(self):
        """Create a CLI test runner."""
        return CliRunner()

    def test_cli_no_command(self, runner):
        """Test CLI with no command."""
        result = runner.invoke(cli, [])
        # Click returns exit code 2 when no command is given
        assert result.exit_code in (0, 2)
        assert 'Usage:' in result.output or 'Commands:' in result.output

    def test_cli_invalid_command(self, runner):
        """Test CLI with invalid command."""
        result = runner.invoke(cli, ['invalid-command'])
        assert result.exit_code == 2
        assert 'No such command' in result.output

    def test_scan_invalid_format(self, runner, tmp_path):
        """Test scan with invalid format option."""
        result = runner.invoke(cli, ['scan', str(tmp_path), '--format', 'invalid'])
        assert result.exit_code == 2
        assert 'Invalid value' in result.output

    def test_info_nonexistent_file(self, runner):
        """Test info command on nonexistent file."""
        result = runner.invoke(cli, ['info', '/nonexistent/file.yang'])
        assert result.exit_code == 2
