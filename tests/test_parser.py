"""Unit tests for the YANG parser module."""

from pathlib import Path

import pytest

from yang_kg.parser import (
    Augmentation,
    Identity,
    Import,
    YANGModel,
    YANGParser,
)


class TestYANGParser:
    """Test cases for YANGParser class."""

    @pytest.fixture
    def parser(self):
        """Create a YANGParser instance for testing."""
        return YANGParser()

    @pytest.fixture
    def ietf_models_dir(self):
        """Return path to IETF models directory."""
        return Path("/root/nmop/models/ietf")

    @pytest.fixture
    def openconfig_models_dir(self):
        """Return path to OpenConfig models directory."""
        return Path("/root/nmop/models/openconfig")

    @pytest.fixture
    def test_fixtures_dir(self):
        """Return path to test fixtures directory."""
        return Path(__file__).parent / "fixtures" / "sample_yang"

    def test_parser_initialization_default(self):
        """Test parser initialization with default settings."""
        parser = YANGParser()
        assert parser.yang_path == []
        assert parser.repos is not None

    def test_parser_initialization_custom_path(self):
        """Test parser initialization with custom search path."""
        search_paths = ["/path/to/yang/models", "/another/path"]
        parser = YANGParser(yang_path=search_paths)
        assert parser.yang_path == search_paths

    def test_parse_nonexistent_file(self, parser):
        """Test parsing a file that doesn't exist."""
        result = parser.parse_file(Path("/nonexistent/file.yang"))
        assert result is None

    def test_parse_fixture_file(self, parser, test_fixtures_dir):
        """Test parsing a simple fixture YANG file."""
        yang_file = test_fixtures_dir / "test-module.yang"
        
        if not yang_file.exists():
            pytest.skip("Test fixture not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        assert isinstance(model, YANGModel)
        assert model.name == "test-module"
        assert model.namespace == "urn:test:module"
        assert model.prefix == "test"
        assert model.revision == "2024-01-01"

    def test_parse_ietf_interfaces(self, parser, ietf_models_dir):
        """Test parsing ietf-interfaces.yang."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        assert model.name == "ietf-interfaces"
        assert model.namespace == "urn:ietf:params:xml:ns:yang:ietf-interfaces"
        assert model.prefix == "if"
        assert model.revision is not None
        assert model.organization is not None
        assert "IETF" in model.organization

    def test_extract_identities_ietf_interfaces(self, parser, ietf_models_dir):
        """Test extracting identities from ietf-interfaces."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        identities = model.identities
        
        # ietf-interfaces defines interface-type identity
        assert len(identities) >= 1
        
        # Find the interface-type identity
        interface_type = next((i for i in identities if i.name == "interface-type"), None)
        assert interface_type is not None
        assert interface_type.base is None  # It's a base identity
        assert interface_type.description is not None

    def test_extract_imports_ietf_interfaces(self, parser, ietf_models_dir):
        """Test extracting imports from ietf-interfaces."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        imports = model.imports
        
        # ietf-interfaces imports ietf-yang-types
        assert len(imports) >= 1
        
        yang_types_import = next(
            (i for i in imports if i.module == "ietf-yang-types"), None
        )
        assert yang_types_import is not None
        assert yang_types_import.prefix == "yang"

    def test_extract_structure_ietf_interfaces(self, parser, ietf_models_dir):
        """Test extracting structure from ietf-interfaces."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        structure = model.structure
        
        # Verify structure has expected keys
        assert 'containers' in structure
        assert 'lists' in structure
        assert 'leafs' in structure
        assert 'typedefs' in structure
        
        # ietf-interfaces defines 'interfaces' container
        containers = structure['containers']
        assert len(containers) >= 1
        
        # Check for interfaces container
        interfaces_container = next(
            (c for c in containers if c['name'] == 'interfaces'), None
        )
        assert interfaces_container is not None

    def test_extract_dependencies(self, parser, ietf_models_dir):
        """Test extracting dependencies from a module."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        dependencies = parser.extract_dependencies(model)
        
        assert 'imports' in dependencies
        assert 'includes' in dependencies
        assert 'augmentations' in dependencies
        
        # Should have at least one import
        assert len(dependencies['imports']) >= 1

    def test_parse_ietf_ip(self, parser, ietf_models_dir):
        """Test parsing ietf-ip.yang which has augmentations."""
        yang_file = ietf_models_dir / "ietf-ip.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF IP module not found")
        
        # Add ietf directory to search path for imports
        parser_with_path = YANGParser(yang_path=[str(ietf_models_dir)])
        model = parser_with_path.parse_file(yang_file)
        
        assert model is not None
        assert model.name == "ietf-ip"
        assert model.namespace == "urn:ietf:params:xml:ns:yang:ietf-ip"
        
        # ietf-ip augments ietf-interfaces
        assert len(model.augmentations) >= 1

    def test_parse_openconfig_interfaces(self, parser, openconfig_models_dir):
        """Test parsing OpenConfig interfaces module."""
        yang_file = openconfig_models_dir / "interfaces" / "openconfig-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("OpenConfig interfaces module not found")
        
        # Add OpenConfig directories to search path
        oc_dirs = [
            str(openconfig_models_dir / "interfaces"),
            str(openconfig_models_dir / "types"),
            str(openconfig_models_dir / "extensions")
        ]
        parser_with_path = YANGParser(yang_path=oc_dirs)
        
        model = parser_with_path.parse_file(yang_file)
        
        assert model is not None
        assert model.name == "openconfig-interfaces"
        assert "openconfig" in model.namespace
        
        # OpenConfig modules typically have imports
        assert len(model.imports) >= 1

    def test_identity_dataclass(self):
        """Test Identity dataclass."""
        identity = Identity(
            name="test-identity",
            base="base-identity",
            description="Test identity",
            reference="RFC 1234"
        )
        
        assert identity.name == "test-identity"
        assert identity.base == "base-identity"
        assert identity.description == "Test identity"
        assert identity.reference == "RFC 1234"
        
        # Test string representation
        str_repr = str(identity)
        assert "test-identity" in str_repr
        assert "base-identity" in str_repr

    def test_import_dataclass(self):
        """Test Import dataclass."""
        import_obj = Import(
            module="test-module",
            prefix="test",
            revision="2024-01-01"
        )
        
        assert import_obj.module == "test-module"
        assert import_obj.prefix == "test"
        assert import_obj.revision == "2024-01-01"
        
        # Test string representation
        str_repr = str(import_obj)
        assert "test-module" in str_repr
        assert "2024-01-01" in str_repr
        assert "test" in str_repr

    def test_augmentation_dataclass(self):
        """Test Augmentation dataclass."""
        augmentation = Augmentation(
            target_path="/if:interfaces/if:interface",
            source_module="ietf-ip",
            description="Add IP configuration"
        )
        
        assert augmentation.target_path == "/if:interfaces/if:interface"
        assert augmentation.source_module == "ietf-ip"
        assert augmentation.description == "Add IP configuration"
        
        # Test string representation
        str_repr = str(augmentation)
        assert "/if:interfaces/if:interface" in str_repr
        assert "ietf-ip" in str_repr

    def test_yang_model_dataclass(self):
        """Test YANGModel dataclass."""
        model = YANGModel(
            name="test-module",
            namespace="urn:test:module",
            prefix="test",
            revision="2024-01-01"
        )
        
        assert model.name == "test-module"
        assert model.namespace == "urn:test:module"
        assert model.prefix == "test"
        assert model.revision == "2024-01-01"
        assert model.identities == []
        assert model.imports == []
        assert model.includes == []
        
        # Test string representation
        str_repr = str(model)
        assert "test-module" in str_repr
        assert "2024-01-01" in str_repr

    def test_extract_typedefs(self, parser, ietf_models_dir):
        """Test extracting typedefs from a module."""
        yang_file = ietf_models_dir / "ietf-interfaces.yang"
        
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        structure = model.structure
        
        # ietf-interfaces defines interface-ref and interface-state-ref typedefs
        typedefs = structure['typedefs']
        assert len(typedefs) >= 2
        
        typedef_names = [td['name'] for td in typedefs]
        assert 'interface-ref' in typedef_names

    def test_parse_multiple_files(self, parser, test_fixtures_dir):
        """Test parsing multiple YANG files."""
        yang_files = [
            test_fixtures_dir / "test-module.yang",
            test_fixtures_dir / "subdir1" / "nested-module.yang"
        ]
        
        models = []
        for yang_file in yang_files:
            if yang_file.exists():
                model = parser.parse_file(yang_file)
                if model:
                    models.append(model)
        
        # Should have parsed at least some files
        assert len(models) >= 1
        
        # All models should be YANGModel instances
        assert all(isinstance(m, YANGModel) for m in models)

    def test_convenience_methods(self, parser, test_fixtures_dir):
        """Test convenience methods for extracting data."""
        yang_file = test_fixtures_dir / "test-module.yang"
        
        if not yang_file.exists():
            pytest.skip("Test fixture not found")
        
        model = parser.parse_file(yang_file)
        
        assert model is not None
        
        # Test extract_identities convenience method
        identities = parser.extract_identities(model)
        assert isinstance(identities, list)
        
        # Test extract_structure convenience method
        structure = parser.extract_structure(model)
        assert isinstance(structure, dict)
        
        # Test extract_dependencies convenience method
        dependencies = parser.extract_dependencies(model)
        assert isinstance(dependencies, dict)
        assert 'imports' in dependencies
        assert 'includes' in dependencies
        assert 'augmentations' in dependencies


class TestParserEdgeCases:
    """Test edge cases and error handling."""

    def test_parse_invalid_yang_syntax(self, tmp_path):
        """Test parsing a file with invalid YANG syntax."""
        invalid_yang = tmp_path / "invalid.yang"
        invalid_yang.write_text("this is not valid YANG syntax")
        
        parser = YANGParser()
        model = parser.parse_file(invalid_yang)
        
        # Should return None for invalid syntax
        assert model is None

    def test_parse_empty_file(self, tmp_path):
        """Test parsing an empty file."""
        empty_yang = tmp_path / "empty.yang"
        empty_yang.write_text("")
        
        parser = YANGParser()
        model = parser.parse_file(empty_yang)
        
        # Should return None for empty file
        assert model is None

    def test_identity_without_base(self):
        """Test creating identity without base (root identity)."""
        identity = Identity(name="root-identity")
        
        assert identity.name == "root-identity"
        assert identity.base is None
        assert identity.description is None
        
        # String representation should not crash
        str(identity)

    def test_import_without_revision(self):
        """Test creating import without revision."""
        import_obj = Import(module="test-module", prefix="test")
        
        assert import_obj.module == "test-module"
        assert import_obj.prefix == "test"
        assert import_obj.revision is None
