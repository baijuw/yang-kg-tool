"""Neo4j loader module for loading RDF graphs into Neo4j database."""

import logging
from typing import Any, Dict, List, Optional

from neo4j import Driver, GraphDatabase, Result
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, RDFS, SKOS

logger = logging.getLogger(__name__)


class Neo4jLoader:
    """Loader for importing RDF graphs into Neo4j as labeled property graphs."""
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        auth: Optional[tuple] = None,
        database: str = "neo4j"
    ) -> None:
        """Initialize Neo4j loader.
        
        Args:
            uri: Neo4j connection URI
            auth: Authentication tuple (username, password) or None
            database: Database name
        """
        self.uri = uri
        self.auth = auth
        self.database = database
        self.driver: Optional[Driver] = None
        logger.info(f"Initialized Neo4jLoader for {uri}")
    
    def connect(self) -> Driver:
        """Connect to Neo4j instance.
        
        Returns:
            Neo4j driver instance
            
        Raises:
            Exception: If connection fails
        """
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=self.auth)
            # Verify connectivity
            self.driver.verify_connectivity()
            logger.info(f"Successfully connected to Neo4j at {self.uri}")
            return self.driver
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self) -> None:
        """Close Neo4j driver connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    def clear_database(self) -> None:
        """Clear all nodes and relationships from database.
        
        WARNING: This deletes all data!
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j")
        
        logger.warning("Clearing Neo4j database...")
        
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
        
        logger.info("Database cleared")
    
    def create_constraints(self) -> None:
        """Create uniqueness constraints and indexes."""
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j")
        
        logger.info("Creating constraints and indexes...")
        
        constraints = [
            # Unique constraints on URIs
            "CREATE CONSTRAINT concept_uri IF NOT EXISTS FOR (c:Concept) REQUIRE c.uri IS UNIQUE",
            "CREATE CONSTRAINT scheme_uri IF NOT EXISTS FOR (s:ConceptScheme) REQUIRE s.uri IS UNIQUE",
            
            # Indexes for performance
            "CREATE INDEX concept_label IF NOT EXISTS FOR (c:Concept) ON (c.prefLabel)",
            "CREATE INDEX scheme_label IF NOT EXISTS FOR (s:ConceptScheme) ON (s.prefLabel)",
        ]
        
        with self.driver.session(database=self.database) as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                    logger.debug(f"Created: {constraint.split()[1]}")
                except Exception as e:
                    # Constraint might already exist
                    logger.debug(f"Constraint creation note: {e}")
        
        logger.info("Constraints and indexes created")
    
    def load_rdf_graph(self, graph: Graph, clear: bool = False) -> Dict[str, int]:
        """Load RDF graph into Neo4j as labeled property graph.
        
        Args:
            graph: RDFLib graph to load
            clear: If True, clear database before loading
            
        Returns:
            Dictionary with statistics (nodes_created, relationships_created)
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j")
        
        if clear:
            self.clear_database()
        
        logger.info(f"Loading RDF graph with {len(graph)} triples...")
        
        stats = {
            'nodes_created': 0,
            'relationships_created': 0,
            'concept_schemes': 0,
            'concepts': 0
        }
        
        # Load ConceptSchemes
        concept_schemes = list(graph.subjects(RDF.type, SKOS.ConceptScheme))
        stats['concept_schemes'] = len(concept_schemes)
        
        for scheme_uri in concept_schemes:
            self._create_concept_scheme_node(graph, scheme_uri)
            stats['nodes_created'] += 1
        
        # Load Concepts
        concepts = list(graph.subjects(RDF.type, SKOS.Concept))
        stats['concepts'] = len(concepts)
        
        for concept_uri in concepts:
            self._create_concept_node(graph, concept_uri)
            stats['nodes_created'] += 1
        
        # Create relationships
        stats['relationships_created'] += self._create_relationships(graph)
        
        logger.info(f"Loaded graph: {stats}")
        return stats
    
    def _create_concept_scheme_node(self, graph: Graph, scheme_uri: URIRef) -> None:
        """Create a ConceptScheme node in Neo4j.
        
        Args:
            graph: RDF graph
            scheme_uri: URI of the ConceptScheme
        """
        properties = self._extract_properties(graph, scheme_uri)
        properties['uri'] = str(scheme_uri)
        
        # Create node
        query = """
        MERGE (s:ConceptScheme {uri: $uri})
        SET s += $properties
        """
        
        with self.driver.session(database=self.database) as session:
            session.run(query, uri=str(scheme_uri), properties=properties)
    
    def _create_concept_node(self, graph: Graph, concept_uri: URIRef) -> None:
        """Create a Concept node in Neo4j.
        
        Args:
            graph: RDF graph
            concept_uri: URI of the Concept
        """
        properties = self._extract_properties(graph, concept_uri)
        properties['uri'] = str(concept_uri)
        
        # Create node
        query = """
        MERGE (c:Concept {uri: $uri})
        SET c += $properties
        """
        
        with self.driver.session(database=self.database) as session:
            session.run(query, uri=str(concept_uri), properties=properties)
    
    def _extract_properties(self, graph: Graph, subject: URIRef) -> Dict[str, Any]:
        """Extract properties from RDF node.
        
        Args:
            graph: RDF graph
            subject: Subject URI
            
        Returns:
            Dictionary of properties
        """
        properties = {}
        
        # Property mappings (RDF predicate -> Neo4j property)
        mappings = {
            SKOS.prefLabel: 'prefLabel',
            SKOS.definition: 'definition',
            SKOS.notation: 'notation',
            RDFS.label: 'label',
        }
        
        for pred, prop_name in mappings.items():
            for obj in graph.objects(subject, pred):
                if isinstance(obj, Literal):
                    properties[prop_name] = str(obj)
                    break  # Take first value
        
        # Handle custom namespace properties
        for pred, obj in graph.predicate_objects(subject):
            pred_str = str(pred)
            if 'yang-kg' in pred_str:
                # Extract local name from URI
                local_name = pred_str.split('#')[-1].split('/')[-1]
                if isinstance(obj, Literal):
                    properties[local_name] = str(obj)
                elif isinstance(obj, URIRef):
                    properties[local_name] = str(obj)
        
        return properties
    
    def _create_relationships(self, graph: Graph) -> int:
        """Create relationships between nodes.
        
        Args:
            graph: RDF graph
            
        Returns:
            Number of relationships created
        """
        count = 0
        
        # SKOS relationships
        relationship_mappings = [
            (SKOS.broader, 'BROADER'),
            (SKOS.narrower, 'NARROWER'),
            (SKOS.related, 'RELATED'),
            (SKOS.inScheme, 'IN_SCHEME'),
        ]
        
        with self.driver.session(database=self.database) as session:
            for predicate, rel_type in relationship_mappings:
                for subj, obj in graph.subject_objects(predicate):
                    # Determine node labels based on RDF types
                    subj_label = self._get_node_label(graph, subj)
                    obj_label = self._get_node_label(graph, obj)
                    
                    if subj_label and obj_label:
                        query = f"""
                        MATCH (a:{subj_label} {{uri: $from_uri}})
                        MATCH (b:{obj_label} {{uri: $to_uri}})
                        MERGE (a)-[r:{rel_type}]->(b)
                        """
                        
                        session.run(query, from_uri=str(subj), to_uri=str(obj))
                        count += 1
        
        return count
    
    def _get_node_label(self, graph: Graph, uri: URIRef) -> Optional[str]:
        """Get Neo4j node label for an RDF resource.
        
        Args:
            graph: RDF graph
            uri: Resource URI
            
        Returns:
            Node label string or None
        """
        for rdf_type in graph.objects(uri, RDF.type):
            if rdf_type == SKOS.Concept:
                return 'Concept'
            elif rdf_type == SKOS.ConceptScheme:
                return 'ConceptScheme'
        return None
    
    def query_graph(self, cypher: str, parameters: Optional[Dict] = None) -> List[Dict]:
        """Execute Cypher query and return results.
        
        Args:
            cypher: Cypher query string
            parameters: Query parameters
            
        Returns:
            List of result records as dictionaries
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j")
        
        logger.debug(f"Executing query: {cypher}")
        
        with self.driver.session(database=self.database) as session:
            result: Result = session.run(cypher, parameters or {})
            records = [dict(record) for record in result]
        
        logger.debug(f"Query returned {len(records)} records")
        return records
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics.
        
        Returns:
            Dictionary with node and relationship counts
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j")
        
        stats = {}
        
        queries = {
            'total_nodes': "MATCH (n) RETURN count(n) as count",
            'concept_schemes': "MATCH (s:ConceptScheme) RETURN count(s) as count",
            'concepts': "MATCH (c:Concept) RETURN count(c) as count",
            'total_relationships': "MATCH ()-[r]->() RETURN count(r) as count",
            'broader_relationships': "MATCH ()-[r:BROADER]->() RETURN count(r) as count",
        }
        
        with self.driver.session(database=self.database) as session:
            for key, query in queries.items():
                result = session.run(query)
                record = result.single()
                stats[key] = record['count'] if record else 0
        
        return stats
    
    def load_yang_ontology(self, ontology: Graph, clear: bool = False) -> Dict[str, int]:
        """Load YANG ontology (SKOS) into Neo4j.
        
        This is a convenience method that wraps load_rdf_graph for YANG ontologies.
        
        Args:
            ontology: RDF graph containing SKOS ontology
            clear: If True, clear database before loading
            
        Returns:
            Dictionary with loading statistics
        """
        logger.info("Loading YANG ontology into Neo4j...")
        return self.load_rdf_graph(ontology, clear=clear)
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
