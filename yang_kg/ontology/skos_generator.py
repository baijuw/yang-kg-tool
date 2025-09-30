"""SKOS generator module for converting YANG models to SKOS ontologies."""

import logging
from typing import List, Optional

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import SKOS, XSD

from yang_kg.mapping.uri_generator import URIGenerator
from yang_kg.parser import Identity, YANGModel

logger = logging.getLogger(__name__)

# Define YANG-specific namespaces
YANG_NS = Namespace("urn:ietf:params:xml:ns:yang:")
YANGKG = Namespace("http://example.org/yang-kg#")


class SKOSGenerator:
    """Generator for SKOS ontologies from YANG models."""
    
    def __init__(self, uri_generator: Optional[URIGenerator] = None) -> None:
        """Initialize the SKOS generator.
        
        Args:
            uri_generator: URI generator instance (creates default if None)
        """
        self.uri_generator = uri_generator or URIGenerator()
        logger.info("Initialized SKOSGenerator")
    
    def generate_ontology(self, model: YANGModel) -> Graph:
        """Generate complete SKOS ontology from a YANG model.
        
        Args:
            model: Parsed YANG model
            
        Returns:
            RDF graph containing SKOS ontology
        """
        logger.info(f"Generating SKOS ontology for module: {model.name}")
        
        # Create RDF graph
        graph = Graph()
        
        # Bind namespaces
        graph.bind('skos', SKOS)
        graph.bind('rdfs', RDFS)
        graph.bind('yang', YANG_NS)
        graph.bind('yangkg', YANGKG)
        
        # Generate ConceptScheme
        self.generate_concept_scheme(graph, model)
        
        # Generate Concepts from identities
        if model.identities:
            self.generate_concepts(graph, model)
            self.generate_hierarchy(graph, model)
        
        logger.info(f"Generated ontology with {len(graph)} triples")
        return graph
    
    def generate_concept_scheme(self, graph: Graph, model: YANGModel) -> URIRef:
        """Generate SKOS ConceptScheme for a YANG module.
        
        Args:
            graph: RDF graph to add triples to
            model: YANG model
            
        Returns:
            URI of the generated ConceptScheme
        """
        # Generate URI for the concept scheme
        scheme_uri = URIRef(self.uri_generator.generate_concept_scheme_uri(
            model.name, model.namespace
        ))
        
        # Add ConceptScheme type
        graph.add((scheme_uri, RDF.type, SKOS.ConceptScheme))
        
        # Add preferred label
        label = self._create_label(model.name)
        graph.add((scheme_uri, SKOS.prefLabel, Literal(label, lang='en')))
        
        # Add definition from description
        if model.description:
            # Clean description (first line or first 200 chars)
            desc = model.description.strip().split('\n')[0][:200]
            graph.add((scheme_uri, SKOS.definition, Literal(desc, lang='en')))
        
        # Add notation (prefix)
        if model.prefix:
            graph.add((scheme_uri, SKOS.notation, Literal(model.prefix)))
        
        # Add revision as modification date
        if model.revision:
            graph.add((scheme_uri, YANGKG.revision, Literal(model.revision, datatype=XSD.date)))
        
        # Add namespace
        graph.add((scheme_uri, YANGKG.namespace, Literal(model.namespace)))
        
        logger.debug(f"Generated ConceptScheme: {scheme_uri}")
        return scheme_uri
    
    def generate_concepts(self, graph: Graph, model: YANGModel) -> List[URIRef]:
        """Generate SKOS Concepts from YANG identities.
        
        Args:
            graph: RDF graph to add triples to
            model: YANG model
            
        Returns:
            List of generated concept URIs
        """
        concept_uris = []
        scheme_uri = URIRef(self.uri_generator.generate_concept_scheme_uri(
            model.name, model.namespace
        ))
        
        for identity in model.identities:
            concept_uri = self._generate_concept(graph, identity, model, scheme_uri)
            concept_uris.append(concept_uri)
        
        logger.debug(f"Generated {len(concept_uris)} concepts")
        return concept_uris
    
    def _generate_concept(
        self, 
        graph: Graph, 
        identity: Identity, 
        model: YANGModel,
        scheme_uri: URIRef
    ) -> URIRef:
        """Generate a single SKOS Concept from an identity.
        
        Args:
            graph: RDF graph
            identity: YANG identity
            model: YANG model
            scheme_uri: URI of the ConceptScheme
            
        Returns:
            URI of the generated concept
        """
        # Generate URI for the concept
        concept_uri = URIRef(self.uri_generator.generate_concept_uri(
            model.name, identity.name, model.namespace
        ))
        
        # Add Concept type
        graph.add((concept_uri, RDF.type, SKOS.Concept))
        
        # Link to ConceptScheme
        graph.add((concept_uri, SKOS.inScheme, scheme_uri))
        
        # Add preferred label
        label = self._create_label(identity.name)
        graph.add((concept_uri, SKOS.prefLabel, Literal(label, lang='en')))
        
        # Add notation (original identity name)
        graph.add((concept_uri, SKOS.notation, Literal(identity.name)))
        
        # Add definition from description
        if identity.description:
            desc = identity.description.strip()[:500]  # Limit length
            graph.add((concept_uri, SKOS.definition, Literal(desc, lang='en')))
        
        # Add reference as note
        if identity.reference:
            graph.add((concept_uri, SKOS.note, Literal(identity.reference, lang='en')))
        
        # Add original module info
        if identity.module:
            graph.add((concept_uri, YANGKG.definedIn, Literal(identity.module)))
        
        return concept_uri
    
    def generate_hierarchy(self, graph: Graph, model: YANGModel) -> None:
        """Generate SKOS broader/narrower relationships from identity hierarchy.
        
        Args:
            graph: RDF graph
            model: YANG model
        """
        # Build identity lookup by name
        identity_map = {identity.name: identity for identity in model.identities}
        
        for identity in model.identities:
            if identity.base:
                # Generate URIs
                concept_uri = URIRef(self.uri_generator.generate_concept_uri(
                    model.name, identity.name, model.namespace
                ))
                
                # Handle base identity - might be from another module
                base_parts = identity.base.split(':')
                if len(base_parts) == 2:
                    # Prefixed reference (e.g., "if:interface-type")
                    base_module_prefix, base_name = base_parts
                    # Try to resolve prefix to module name
                    base_module = self._resolve_prefix_to_module(model, base_module_prefix)
                    base_uri = URIRef(self.uri_generator.generate_concept_uri(
                        base_module, base_name, None
                    ))
                else:
                    # Local reference
                    base_name = identity.base
                    base_uri = URIRef(self.uri_generator.generate_concept_uri(
                        model.name, base_name, model.namespace
                    ))
                
                # Add broader relationship
                graph.add((concept_uri, SKOS.broader, base_uri))
                # Add narrower relationship (inverse)
                graph.add((base_uri, SKOS.narrower, concept_uri))
                
                logger.debug(f"Added hierarchy: {identity.name} broader {identity.base}")
    
    def _resolve_prefix_to_module(self, model: YANGModel, prefix: str) -> str:
        """Resolve a module prefix to module name.
        
        Args:
            model: YANG model
            prefix: Module prefix
            
        Returns:
            Module name (or prefix if not found)
        """
        # Check imports
        for imp in model.imports:
            if imp.prefix == prefix:
                return imp.module
        
        # Check if it's the current module's prefix
        if prefix == model.prefix:
            return model.name
        
        # Fallback: return prefix as-is
        return prefix
    
    def _create_label(self, name: str) -> str:
        """Create a human-readable label from a YANG identifier.
        
        Args:
            name: YANG identifier (e.g., "interface-type")
            
        Returns:
            Human-readable label (e.g., "Interface Type")
        """
        # Replace hyphens and underscores with spaces
        label = name.replace('-', ' ').replace('_', ' ')
        # Capitalize words
        label = ' '.join(word.capitalize() for word in label.split())
        return label
    
    def export_ontology(self, graph: Graph, format: str = 'turtle') -> str:
        """Export ontology to string in specified format.
        
        Args:
            graph: RDF graph
            format: Serialization format (turtle, xml, json-ld, n3, nt)
            
        Returns:
            Serialized ontology as string
        """
        logger.debug(f"Exporting ontology in format: {format}")
        
        # Map format names to rdflib format strings
        format_map = {
            'turtle': 'turtle',
            'ttl': 'turtle',
            'xml': 'xml',
            'rdf': 'xml',
            'json-ld': 'json-ld',
            'jsonld': 'json-ld',
            'n3': 'n3',
            'nt': 'nt',
            'n-triples': 'nt'
        }
        
        rdf_format = format_map.get(format.lower(), 'turtle')
        
        try:
            serialized = graph.serialize(format=rdf_format)
            logger.info(f"Exported ontology ({len(serialized)} bytes)")
            return serialized
        except Exception as e:
            logger.error(f"Error exporting ontology: {e}")
            raise
    
    def generate_ontology_for_multiple_models(self, models: List[YANGModel]) -> Graph:
        """Generate combined SKOS ontology from multiple YANG models.
        
        Args:
            models: List of parsed YANG models
            
        Returns:
            Combined RDF graph
        """
        logger.info(f"Generating combined ontology for {len(models)} modules")
        
        # Create combined graph
        graph = Graph()
        graph.bind('skos', SKOS)
        graph.bind('rdfs', RDFS)
        graph.bind('yang', YANG_NS)
        graph.bind('yangkg', YANGKG)
        
        # Generate ontology for each model
        for model in models:
            model_graph = self.generate_ontology(model)
            # Merge graphs
            graph += model_graph
        
        logger.info(f"Generated combined ontology with {len(graph)} triples")
        return graph
