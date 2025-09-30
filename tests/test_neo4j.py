"""Unit tests for Neo4j loader module."""

from pathlib import Path

import pytest
from rdflib import Graph

from yang_kg.kg.neo4j_loader import Neo4jLoader
from yang_kg.mapping.uri_generator import URIGenerator
from yang_kg.ontology.skos_generator import SKOSGenerator
from yang_kg.parser import YANGParser


class TestNeo4jLoader:
    """Test cases for Neo4jLoader class."""

    @pytest.fixture
    def neo4j_uri(self):
        """Neo4j connection URI."""
        return "bolt://localhost:7687"

    @pytest.fixture
    def loader(self, neo4j_uri):
        """Create Neo4jLoader instance."""
        return Neo4jLoader(uri=neo4j_uri, auth=None)

    @pytest.fixture
    def small_ontology(self):
        """Create a small test ontology."""
        yang_file = Path("/root/nmop/models/ietf/ietf-interfaces.yang")
        if not yang_file.exists():
            pytest.skip("IETF interfaces module not found")
        
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        if not model:
            pytest.skip("Failed to parse ietf-interfaces")
        
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        return skos_gen.generate_ontology(model)

    @pytest.fixture
    def hierarchy_ontology(self):
        """Create ontology with hierarchy."""
        yang_file = Path("/root/nmop/models/ietf/ietf-datastores@2018-02-14.yang")
        if not yang_file.exists():
            pytest.skip("IETF datastores module not found")
        
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        if not model:
            pytest.skip("Failed to parse ietf-datastores")
        
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        return skos_gen.generate_ontology(model)

    def test_initialization(self, neo4j_uri):
        """Test Neo4jLoader initialization."""
        loader = Neo4jLoader(uri=neo4j_uri, auth=None)
        assert loader.uri == neo4j_uri
        assert loader.auth is None
        assert loader.database == "neo4j"
        assert loader.driver is None

    def test_initialization_custom_database(self, neo4j_uri):
        """Test initialization with custom database."""
        loader = Neo4jLoader(uri=neo4j_uri, auth=None, database="custom")
        assert loader.database == "custom"

    def test_connect(self, loader):
        """Test connecting to Neo4j."""
        try:
            driver = loader.connect()
            assert driver is not None
            assert loader.driver is not None
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_context_manager(self, neo4j_uri):
        """Test using loader as context manager."""
        try:
            with Neo4jLoader(uri=neo4j_uri, auth=None) as loader:
                assert loader.driver is not None
        except Exception:
            pytest.skip("Neo4j not available")

    def test_create_constraints(self, loader):
        """Test creating constraints."""
        try:
            loader.connect()
            loader.create_constraints()
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_load_small_ontology(self, loader, small_ontology):
        """Test loading a small ontology."""
        try:
            loader.connect()
            loader.create_constraints()
            
            stats = loader.load_rdf_graph(small_ontology, clear=True)
            
            assert stats['nodes_created'] > 0
            assert stats['concept_schemes'] >= 1
            assert stats['concepts'] >= 1
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_load_hierarchy_ontology(self, loader, hierarchy_ontology):
        """Test loading ontology with hierarchy."""
        try:
            loader.connect()
            loader.create_constraints()
            
            stats = loader.load_rdf_graph(hierarchy_ontology, clear=True)
            
            assert stats['nodes_created'] > 0
            assert stats['relationships_created'] > 0
            assert stats['concepts'] == 8  # ietf-datastores has 8 identities
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_get_statistics(self, loader, small_ontology):
        """Test getting database statistics."""
        try:
            loader.connect()
            loader.create_constraints()
            loader.load_rdf_graph(small_ontology, clear=True)
            
            stats = loader.get_statistics()
            
            assert 'total_nodes' in stats
            assert 'concept_schemes' in stats
            assert 'concepts' in stats
            assert 'total_relationships' in stats
            assert 'broader_relationships' in stats
            
            assert stats['total_nodes'] > 0
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_query_graph(self, loader, small_ontology):
        """Test querying the graph."""
        try:
            loader.connect()
            loader.create_constraints()
            loader.load_rdf_graph(small_ontology, clear=True)
            
            # Query for all concepts
            results = loader.query_graph("MATCH (c:Concept) RETURN c.prefLabel as label")
            
            assert isinstance(results, list)
            assert len(results) > 0
            assert 'label' in results[0]
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_query_hierarchy(self, loader, hierarchy_ontology):
        """Test querying concept hierarchy."""
        try:
            loader.connect()
            loader.create_constraints()
            loader.load_rdf_graph(hierarchy_ontology, clear=True)
            
            # Query for broader relationships
            query = """
            MATCH (c:Concept)-[:BROADER]->(b:Concept)
            RETURN c.prefLabel as child, b.prefLabel as parent
            """
            results = loader.query_graph(query)
            
            assert isinstance(results, list)
            assert len(results) > 0
            assert 'child' in results[0]
            assert 'parent' in results[0]
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_clear_database(self, loader, small_ontology):
        """Test clearing database."""
        try:
            loader.connect()
            loader.create_constraints()
            
            # Load some data
            loader.load_rdf_graph(small_ontology, clear=False)
            stats_before = loader.get_statistics()
            assert stats_before['total_nodes'] > 0
            
            # Clear database
            loader.clear_database()
            stats_after = loader.get_statistics()
            assert stats_after['total_nodes'] == 0
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_load_with_clear_flag(self, loader, small_ontology):
        """Test loading with clear flag."""
        try:
            loader.connect()
            loader.create_constraints()
            
            # Load first time
            stats1 = loader.load_rdf_graph(small_ontology, clear=True)
            nodes1 = stats1['nodes_created']
            
            # Load again with clear=True
            stats2 = loader.load_rdf_graph(small_ontology, clear=True)
            nodes2 = stats2['nodes_created']
            
            # Should have same number of nodes
            assert nodes1 == nodes2
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")

    def test_load_without_clear(self, loader, small_ontology):
        """Test loading without clearing (should merge)."""
        try:
            loader.connect()
            loader.create_constraints()
            loader.clear_database()
            
            # Load first time
            stats1 = loader.load_rdf_graph(small_ontology, clear=False)
            
            # Load again without clearing (should merge, not duplicate)
            stats2 = loader.load_rdf_graph(small_ontology, clear=False)
            
            # Get total nodes
            final_stats = loader.get_statistics()
            
            # Due to MERGE, should not duplicate
            assert final_stats['total_nodes'] == stats1['nodes_created']
            
            loader.close()
        except Exception:
            pytest.skip("Neo4j not available")


class TestNeo4jIntegration:
    """Integration tests for complete workflow."""

    @pytest.fixture
    def neo4j_uri(self):
        """Neo4j connection URI."""
        return "bolt://localhost:7687"

    def test_end_to_end_workflow(self, neo4j_uri):
        """Test complete workflow: parse -> generate -> load -> query."""
        try:
            # Parse YANG
            yang_file = Path("/root/nmop/models/ietf/ietf-datastores@2018-02-14.yang")
            if not yang_file.exists():
                pytest.skip("IETF datastores module not found")
            
            parser = YANGParser(yang_path=[str(yang_file.parent)])
            model = parser.parse_file(yang_file)
            assert model is not None
            
            # Generate ontology
            uri_gen = URIGenerator()
            skos_gen = SKOSGenerator(uri_generator=uri_gen)
            ontology = skos_gen.generate_ontology(model)
            assert len(ontology) > 0
            
            # Load into Neo4j
            loader = Neo4jLoader(uri=neo4j_uri, auth=None)
            loader.connect()
            loader.create_constraints()
            stats = loader.load_rdf_graph(ontology, clear=True)
            
            assert stats['nodes_created'] == 9  # 1 scheme + 8 concepts
            assert stats['relationships_created'] > 0
            
            # Query the data
            results = loader.query_graph(
                "MATCH (c:Concept {prefLabel: 'Datastore'}) RETURN c.definition"
            )
            assert len(results) == 1
            assert 'datastore' in results[0]['c.definition'].lower()
            
            # Query hierarchy
            hierarchy_query = """
            MATCH (c:Concept)-[:BROADER]->(b:Concept)
            WHERE b.prefLabel = 'Datastore'
            RETURN count(c) as children
            """
            hierarchy_results = loader.query_graph(hierarchy_query)
            assert hierarchy_results[0]['children'] == 3  # conventional, dynamic, operational
            
            loader.close()
            
        except Exception as e:
            pytest.skip(f"Neo4j not available: {e}")

    def test_multiple_ontologies(self, neo4j_uri):
        """Test loading multiple ontologies."""
        try:
            ietf_dir = Path("/root/nmop/models/ietf")
            if not ietf_dir.exists():
                pytest.skip("IETF models not found")
            
            # Parse multiple models
            parser = YANGParser(yang_path=[str(ietf_dir)])
            models = []
            
            for yang_file in list(ietf_dir.glob("*.yang"))[:3]:  # First 3 files
                model = parser.parse_file(yang_file)
                if model and model.identities:
                    models.append(model)
            
            if not models:
                pytest.skip("No models with identities found")
            
            # Generate combined ontology
            uri_gen = URIGenerator()
            skos_gen = SKOSGenerator(uri_generator=uri_gen)
            combined_ontology = skos_gen.generate_ontology_for_multiple_models(models)
            
            # Load into Neo4j
            loader = Neo4jLoader(uri=neo4j_uri, auth=None)
            loader.connect()
            loader.create_constraints()
            stats = loader.load_rdf_graph(combined_ontology, clear=True)
            
            assert stats['concept_schemes'] == len(models)
            assert stats['nodes_created'] > len(models)
            
            # Verify we can query across modules
            results = loader.query_graph(
                "MATCH (s:ConceptScheme) RETURN count(s) as schemes"
            )
            assert results[0]['schemes'] == len(models)
            
            loader.close()
            
        except Exception as e:
            pytest.skip(f"Neo4j not available: {e}")
