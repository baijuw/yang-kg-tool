"""Unit tests for ontology generation modules."""

from pathlib import Path

import pytest
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SKOS

from yang_kg.mapping.uri_generator import URIGenerator
from yang_kg.ontology.skos_generator import SKOSGenerator
from yang_kg.parser import YANGParser


class TestURIGenerator:
    """Test cases for URIGenerator class."""

    def test_initialization_default(self):
        """Test URI generator initialization with default base URI."""
        uri_gen = URIGenerator()
        assert uri_gen.base_uri == "http://example.org/yang-kg"

    def test_initialization_custom(self):
        """Test URI generator with custom base URI."""
        uri_gen = URIGenerator(base_uri="http://custom.org/test")
        assert uri_gen.base_uri == "http://custom.org/test"

    def test_generate_module_uri_urn(self):
        """Test module URI generation with URN namespace."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_module_uri(
            "urn:ietf:params:xml:ns:yang:ietf-interfaces",
            "ietf-interfaces"
        )
        assert uri == "urn:ietf:params:xml:ns:yang:ietf-interfaces"

    def test_generate_module_uri_http(self):
        """Test module URI generation with HTTP namespace."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_module_uri(
            "http://openconfig.net/yang/interfaces",
            "openconfig-interfaces"
        )
        assert uri == "http://openconfig.net/yang/interfaces"

    def test_generate_module_uri_fallback(self):
        """Test module URI generation with fallback."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_module_uri("custom-namespace", "test-module")
        assert uri == "urn:yang:test-module"

    def test_generate_concept_uri(self):
        """Test concept URI generation."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_concept_uri("ietf-interfaces", "interface-type")
        assert uri == "urn:yang:ietf-interfaces#interface-type"

    def test_generate_concept_uri_with_namespace(self):
        """Test concept URI generation with namespace."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_concept_uri(
            "ietf-interfaces",
            "interface-type",
            "urn:ietf:params:xml:ns:yang:ietf-interfaces"
        )
        assert uri == "urn:ietf:params:xml:ns:yang:ietf-interfaces#interface-type"

    def test_generate_device_uri(self):
        """Test device URI generation."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_device_uri("router-1")
        assert uri == "http://example.org/yang-kg/device/router-1"

    def test_generate_interface_uri(self):
        """Test interface URI generation."""
        uri_gen = URIGenerator()
        uri = uri_gen.generate_interface_uri("router-1", "eth0")
        assert uri == "http://example.org/yang-kg/device/router-1/interface/eth0"

    def test_clean_name_special_chars(self):
        """Test name cleaning with special characters."""
        uri_gen = URIGenerator()
        cleaned = uri_gen._clean_name("test/name:with@special#chars")
        assert "/" not in cleaned
        assert ":" not in cleaned
        assert "@" not in cleaned
        assert "#" not in cleaned

    def test_parse_ietf_namespace(self):
        """Test parsing IETF YANG namespace."""
        uri_gen = URIGenerator()
        result = uri_gen.parse_yang_namespace("urn:ietf:params:xml:ns:yang:ietf-interfaces")
        assert result['type'] == 'ietf'
        assert result['authority'] == 'ietf'
        assert result['path'] == 'ietf-interfaces'

    def test_parse_http_namespace(self):
        """Test parsing HTTP namespace."""
        uri_gen = URIGenerator()
        result = uri_gen.parse_yang_namespace("http://openconfig.net/yang/interfaces")
        assert result['type'] == 'url'
        assert 'openconfig.net' in result['authority']


class TestSKOSGenerator:
    """Test cases for SKOSGenerator class."""

    @pytest.fixture
    def uri_generator(self):
        """Create URI generator for tests."""
        return URIGenerator()

    @pytest.fixture
    def skos_generator(self, uri_generator):
        """Create SKOS generator for tests."""
        return SKOSGenerator(uri_generator=uri_generator)

    @pytest.fixture
    def ietf_interfaces_model(self):
        """Parse ietf-interfaces model for tests."""
        yang_file = Path("/root/nmop/models/ietf/ietf-interfaces.yang")
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        if not model:
            pytest.skip("Failed to parse ietf-interfaces")
        return model

    @pytest.fixture
    def ietf_datastores_model(self):
        """Parse ietf-datastores model for tests."""
        yang_file = Path("/root/nmop/models/ietf/ietf-datastores@2018-02-14.yang")
        if not yang_file.exists():
            pytest.skip("IETF datastores module not found")
        
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        if not model:
            pytest.skip("Failed to parse ietf-datastores")
        return model

    def test_skos_generator_initialization(self, skos_generator):
        """Test SKOS generator initialization."""
        assert skos_generator.uri_generator is not None

    def test_generate_ontology(self, skos_generator, ietf_interfaces_model):
        """Test generating complete ontology."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        
        assert isinstance(graph, Graph)
        assert len(graph) > 0

    def test_concept_scheme_generated(self, skos_generator, ietf_interfaces_model):
        """Test that ConceptScheme is generated."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        
        # Check for ConceptScheme triples
        concept_schemes = list(graph.subjects(RDF.type, SKOS.ConceptScheme))
        assert len(concept_schemes) >= 1

    def test_concepts_generated(self, skos_generator, ietf_interfaces_model):
        """Test that Concepts are generated from identities."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        
        # Check for Concept triples
        concepts = list(graph.subjects(RDF.type, SKOS.Concept))
        assert len(concepts) == len(ietf_interfaces_model.identities)

    def test_concept_labels(self, skos_generator, ietf_interfaces_model):
        """Test that concepts have labels."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        
        # Check that concepts have prefLabels
        concepts = list(graph.subjects(RDF.type, SKOS.Concept))
        for concept in concepts:
            labels = list(graph.objects(concept, SKOS.prefLabel))
            assert len(labels) >= 1

    def test_hierarchy_generated(self, skos_generator, ietf_datastores_model):
        """Test that identity hierarchy is converted to SKOS hierarchy."""
        graph = skos_generator.generate_ontology(ietf_datastores_model)
        
        # Check for broader relationships
        broader_triples = list(graph.subject_objects(SKOS.broader))
        assert len(broader_triples) > 0

    def test_narrower_relationships(self, skos_generator, ietf_datastores_model):
        """Test that narrower relationships are created."""
        graph = skos_generator.generate_ontology(ietf_datastores_model)
        
        # Check for narrower relationships (inverse of broader)
        narrower_triples = list(graph.subject_objects(SKOS.narrower))
        assert len(narrower_triples) > 0

    def test_export_turtle(self, skos_generator, ietf_interfaces_model):
        """Test exporting ontology as Turtle."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        turtle = skos_generator.export_ontology(graph, format='turtle')
        
        assert isinstance(turtle, str)
        assert '@prefix skos:' in turtle
        assert 'skos:Concept' in turtle or 'a skos:Concept' in turtle

    def test_export_xml(self, skos_generator, ietf_interfaces_model):
        """Test exporting ontology as RDF/XML."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        xml = skos_generator.export_ontology(graph, format='xml')
        
        assert isinstance(xml, str)
        assert '<?xml' in xml or '<rdf:RDF' in xml

    def test_export_json_ld(self, skos_generator, ietf_interfaces_model):
        """Test exporting ontology as JSON-LD."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        jsonld = skos_generator.export_ontology(graph, format='json-ld')
        
        assert isinstance(jsonld, str)
        assert '{' in jsonld  # JSON structure

    def test_create_label(self, skos_generator):
        """Test label creation from identifier."""
        label = skos_generator._create_label("interface-type")
        assert label == "Interface Type"
        
        label = skos_generator._create_label("test_identifier")
        assert label == "Test Identifier"

    def test_generate_multiple_models(self, skos_generator, ietf_interfaces_model, ietf_datastores_model):
        """Test generating combined ontology from multiple models."""
        models = [ietf_interfaces_model, ietf_datastores_model]
        graph = skos_generator.generate_ontology_for_multiple_models(models)
        
        assert isinstance(graph, Graph)
        assert len(graph) > 0
        
        # Should have multiple ConceptSchemes
        concept_schemes = list(graph.subjects(RDF.type, SKOS.ConceptScheme))
        assert len(concept_schemes) >= 2

    def test_namespace_bindings(self, skos_generator, ietf_interfaces_model):
        """Test that proper namespaces are bound in graph."""
        graph = skos_generator.generate_ontology(ietf_interfaces_model)
        
        namespaces = dict(graph.namespaces())
        assert 'skos' in namespaces
        assert 'yangkg' in namespaces


class TestOntologyIntegration:
    """Integration tests for ontology generation."""

    def test_end_to_end_ietf_interfaces(self):
        """Test complete workflow for ietf-interfaces."""
        yang_file = Path("/root/nmop/models/ietf/ietf-interfaces.yang")
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        # Parse
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        assert model is not None
        
        # Generate ontology
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        graph = skos_gen.generate_ontology(model)
        
        assert len(graph) > 0
        
        # Export
        turtle = skos_gen.export_ontology(graph, format='turtle')
        assert len(turtle) > 0

    def test_end_to_end_ietf_datastores(self):
        """Test complete workflow for ietf-datastores with hierarchy."""
        yang_file = Path("/root/nmop/models/ietf/ietf-datastores@2018-02-14.yang")
        if not yang_file.exists():
            pytest.skip("IETF datastores module not found")
        
        # Parse
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        assert model is not None
        assert len(model.identities) == 8
        
        # Generate ontology
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        graph = skos_gen.generate_ontology(model)
        
        # Verify hierarchy is preserved
        broader_triples = list(graph.subject_objects(SKOS.broader))
        assert len(broader_triples) > 0
        
        # Export
        turtle = skos_gen.export_ontology(graph, format='turtle')
        assert 'skos:broader' in turtle

    def test_validate_generated_rdf(self):
        """Test that generated RDF is valid and parseable."""
        yang_file = Path("/root/nmop/models/ietf/ietf-interfaces.yang")
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        # Parse and generate
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        graph = skos_gen.generate_ontology(model)
        turtle = skos_gen.export_ontology(graph, format='turtle')
        
        # Try to parse the generated Turtle
        test_graph = Graph()
        test_graph.parse(data=turtle, format='turtle')
        
        # Should have same number of triples
        assert len(test_graph) == len(graph)
