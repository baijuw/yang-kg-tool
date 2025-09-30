"""Command-line interface for YANG Knowledge Graph tool."""

import logging
import sys
from pathlib import Path
from typing import Optional

import click

from yang_kg.parser import YANGParser
from yang_kg.scanner import YANGScanner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="0.1.0")
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file path')
@click.pass_context
def cli(ctx: click.Context, verbose: bool, config: Optional[str]) -> None:
    """YANG Knowledge Graph Tool - Convert YANG models to knowledge graphs.
    
    This tool parses YANG models and generates:
    - SKOS/OWL ontologies
    - RDF knowledge graphs
    - Neo4j graph databases
    """
    # Ensure that ctx.obj exists and is a dict
    ctx.ensure_object(dict)
    
    # Configure logging level
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")
    
    # Store config path in context
    ctx.obj['config'] = config
    ctx.obj['verbose'] = verbose


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--recursive/--no-recursive', default=True, help='Scan subdirectories recursively')
@click.option('--output', '-o', type=click.Path(), help='Output file for results')
@click.option('--format', '-f', 
              type=click.Choice(['turtle', 'xml', 'json-ld', 'nt'], case_sensitive=False),
              default='turtle',
              help='Output format')
@click.option('--stats', is_flag=True, help='Show statistics only')
@click.pass_context
def scan(
    ctx: click.Context,
    path: str,
    recursive: bool,
    output: Optional[str],
    format: str,
    stats: bool
) -> None:
    """Scan directory for YANG files and parse them.
    
    PATH: Directory path to scan for YANG files
    
    Examples:
    
        yang-kg scan ./models
        
        yang-kg scan ./models/ietf --output ietf-models.json
        
        yang-kg scan ./models --stats
    """
    click.echo(f"Scanning directory: {path}")
    
    try:
        # Initialize scanner
        scanner = YANGScanner()
        
        # Scan for YANG files
        yang_files = scanner.scan_directory(path, recursive=recursive)
        
        if not yang_files:
            click.echo(click.style("No YANG files found.", fg='yellow'))
            return
        
        click.echo(f"Found {len(yang_files)} YANG file(s)")
        
        # If stats only, show statistics and exit
        if stats:
            stats_data = scanner.get_statistics(path, recursive=recursive)
            click.echo("\n" + "=" * 50)
            click.echo("STATISTICS")
            click.echo("=" * 50)
            click.echo(f"Total files: {stats_data['count']}")
            click.echo(f"Total size: {stats_data['total_size']:,} bytes")
            click.echo(f"Average size: {stats_data['average_size']:,} bytes")
            click.echo(f"Oldest file: {stats_data['oldest_file']}")
            click.echo(f"Newest file: {stats_data['newest_file']}")
            return
        
        # Parse files
        click.echo("\nParsing YANG files...")
        
        # Add parent directory to search path for imports
        search_paths = [str(Path(path).resolve())]
        parser = YANGParser(yang_path=search_paths)
        
        parsed_models = []
        failed_count = 0
        
        with click.progressbar(yang_files, label='Processing files') as bar:
            for yang_file in bar:
                model = parser.parse_file(yang_file)
                if model:
                    parsed_models.append(model)
                else:
                    failed_count += 1
        
        # Display results
        click.echo(f"\n✓ Successfully parsed: {len(parsed_models)} modules")
        if failed_count > 0:
            click.echo(click.style(f"✗ Failed to parse: {failed_count} modules", fg='red'))
        
        # Display summary
        click.echo("\n" + "=" * 50)
        click.echo("SUMMARY")
        click.echo("=" * 50)
        
        total_identities = sum(len(m.identities) for m in parsed_models)
        total_imports = sum(len(m.imports) for m in parsed_models)
        total_containers = sum(len(m.structure.get('containers', [])) for m in parsed_models)
        total_typedefs = sum(len(m.structure.get('typedefs', [])) for m in parsed_models)
        
        click.echo(f"Modules parsed: {len(parsed_models)}")
        click.echo(f"Total identities: {total_identities}")
        click.echo(f"Total imports: {total_imports}")
        click.echo(f"Total containers: {total_containers}")
        click.echo(f"Total typedefs: {total_typedefs}")
        
        # Show sample modules
        if parsed_models:
            click.echo("\nSample modules:")
            for model in parsed_models[:5]:
                click.echo(f"  • {model.name} ({model.prefix}) - rev: {model.revision}")
        
        # Save output if requested
        if output:
            click.echo(f"\nSaving results to: {output}")
            # TODO: Implement output saving in Phase 2
            click.echo(click.style("Note: Full output generation will be available in Phase 2", fg='yellow'))
        
        click.echo(click.style("\n✓ Scan complete!", fg='green'))
        
    except Exception as e:
        logger.error(f"Error during scan: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--recursive/--no-recursive', default=True, help='Validate subdirectories recursively')
@click.pass_context
def validate(ctx: click.Context, path: str, recursive: bool) -> None:
    """Validate YANG models for syntax errors.
    
    PATH: Directory path or single YANG file to validate
    
    Examples:
    
        yang-kg validate ./models
        
        yang-kg validate ./models/ietf/ietf-interfaces.yang
    """
    click.echo(f"Validating YANG files in: {path}")
    
    try:
        path_obj = Path(path)
        
        # Determine if path is a file or directory
        if path_obj.is_file():
            yang_files = [path_obj]
        else:
            scanner = YANGScanner()
            yang_files = scanner.scan_directory(path, recursive=recursive)
        
        if not yang_files:
            click.echo(click.style("No YANG files found.", fg='yellow'))
            return
        
        click.echo(f"Validating {len(yang_files)} file(s)...")
        
        # Parse and validate files
        search_paths = [str(path_obj.parent if path_obj.is_file() else path_obj.resolve())]
        parser = YANGParser(yang_path=search_paths)
        
        valid_count = 0
        invalid_count = 0
        errors = []
        
        with click.progressbar(yang_files, label='Validating') as bar:
            for yang_file in bar:
                model = parser.parse_file(yang_file)
                if model:
                    valid_count += 1
                else:
                    invalid_count += 1
                    errors.append(yang_file.name)
        
        # Display results
        click.echo(f"\n{'=' * 50}")
        click.echo("VALIDATION RESULTS")
        click.echo(f"{'=' * 50}")
        click.echo(click.style(f"✓ Valid: {valid_count}", fg='green'))
        
        if invalid_count > 0:
            click.echo(click.style(f"✗ Invalid: {invalid_count}", fg='red'))
            click.echo("\nFiles with errors:")
            for error_file in errors[:10]:  # Show first 10
                click.echo(f"  • {error_file}")
            if len(errors) > 10:
                click.echo(f"  ... and {len(errors) - 10} more")
            sys.exit(1)
        else:
            click.echo(click.style("\n✓ All files are valid!", fg='green'))
        
    except Exception as e:
        logger.error(f"Error during validation: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.pass_context
def info(ctx: click.Context, path: str) -> None:
    """Display detailed information about a YANG module.
    
    PATH: Path to a YANG file
    
    Examples:
    
        yang-kg info ./models/ietf/ietf-interfaces.yang
    """
    try:
        yang_file = Path(path)
        
        if not yang_file.is_file():
            click.echo(click.style("Error: Path must be a file", fg='red'), err=True)
            sys.exit(1)
        
        if not yang_file.suffix == '.yang':
            click.echo(click.style("Error: File must have .yang extension", fg='red'), err=True)
            sys.exit(1)
        
        click.echo(f"Analyzing: {yang_file.name}\n")
        
        # Parse the file
        parser = YANGParser(yang_path=[str(yang_file.parent)])
        model = parser.parse_file(yang_file)
        
        if not model:
            click.echo(click.style("Failed to parse YANG file", fg='red'), err=True)
            sys.exit(1)
        
        # Display detailed information
        click.echo("=" * 70)
        click.echo("MODULE INFORMATION")
        click.echo("=" * 70)
        click.echo(f"Name:       {model.name}")
        click.echo(f"Namespace:  {model.namespace}")
        click.echo(f"Prefix:     {model.prefix}")
        click.echo(f"Revision:   {model.revision or 'N/A'}")
        
        if model.organization:
            click.echo(f"\nOrganization:\n  {model.organization[:100]}...")
        
        if model.description:
            click.echo(f"\nDescription:\n  {model.description[:200]}...")
        
        # Imports
        if model.imports:
            click.echo(f"\n{'=' * 70}")
            click.echo(f"IMPORTS ({len(model.imports)})")
            click.echo("=" * 70)
            for imp in model.imports:
                click.echo(f"  • {imp}")
        
        # Includes
        if model.includes:
            click.echo(f"\n{'=' * 70}")
            click.echo(f"INCLUDES ({len(model.includes)})")
            click.echo("=" * 70)
            for inc in model.includes:
                click.echo(f"  • {inc}")
        
        # Identities
        if model.identities:
            click.echo(f"\n{'=' * 70}")
            click.echo(f"IDENTITIES ({len(model.identities)})")
            click.echo("=" * 70)
            for identity in model.identities:
                click.echo(f"  • {identity}")
                if identity.description:
                    click.echo(f"    {identity.description[:80]}...")
        
        # Augmentations
        if model.augmentations:
            click.echo(f"\n{'=' * 70}")
            click.echo(f"AUGMENTATIONS ({len(model.augmentations)})")
            click.echo("=" * 70)
            for aug in model.augmentations:
                click.echo(f"  • {aug}")
        
        # Structure summary
        structure = model.structure
        click.echo(f"\n{'=' * 70}")
        click.echo("STRUCTURE")
        click.echo("=" * 70)
        click.echo(f"Containers:     {len(structure.get('containers', []))}")
        click.echo(f"Lists:          {len(structure.get('lists', []))}")
        click.echo(f"Leafs:          {len(structure.get('leafs', []))}")
        click.echo(f"Leaf-lists:     {len(structure.get('leaf-lists', []))}")
        click.echo(f"Typedefs:       {len(structure.get('typedefs', []))}")
        click.echo(f"Groupings:      {len(structure.get('groupings', []))}")
        click.echo(f"RPCs:           {len(structure.get('rpcs', []))}")
        click.echo(f"Notifications:  {len(structure.get('notifications', []))}")
        
        # Show containers
        if structure.get('containers'):
            click.echo(f"\nTop-level containers:")
            for container in structure['containers'][:5]:
                click.echo(f"  • {container['name']}")
                if container.get('description'):
                    click.echo(f"    {container['description'][:60]}...")
        
        # Show typedefs
        if structure.get('typedefs'):
            click.echo(f"\nTypedefs:")
            for typedef in structure['typedefs'][:5]:
                click.echo(f"  • {typedef['name']} (type: {typedef.get('type', 'N/A')})")
        
        click.echo(click.style(f"\n✓ Analysis complete!", fg='green'))
        
    except Exception as e:
        logger.error(f"Error analyzing file: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


def main() -> None:
    """Main entry point for the CLI."""
    cli(obj={})


if __name__ == '__main__':
    main()


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), required=True, help='Output file for ontology')
@click.option('--format', '-f',
              type=click.Choice(['turtle', 'xml', 'json-ld', 'n3', 'nt'], case_sensitive=False),
              default='turtle',
              help='RDF serialization format')
@click.option('--recursive/--no-recursive', default=True, help='Scan subdirectories recursively')
@click.option('--combine', is_flag=True, help='Combine multiple modules into single ontology')
@click.pass_context
def ontology(
    ctx: click.Context,
    path: str,
    output: str,
    format: str,
    recursive: bool,
    combine: bool
) -> None:
    """Generate SKOS ontology from YANG models.
    
    PATH: Directory or file path containing YANG models
    
    Examples:
    
        yang-kg ontology ./models/ietf --output ietf-ontology.ttl
        
        yang-kg ontology ./models --output combined.ttl --combine
        
        yang-kg ontology ./models/ietf/ietf-interfaces.yang --output interfaces.ttl
    """
    try:
        from yang_kg.mapping.uri_generator import URIGenerator
        from yang_kg.ontology.skos_generator import SKOSGenerator
        
        click.echo(f"Generating SKOS ontology from: {path}")
        
        path_obj = Path(path)
        
        # Determine if path is file or directory
        if path_obj.is_file():
            yang_files = [path_obj]
        else:
            scanner = YANGScanner()
            yang_files = scanner.scan_directory(path, recursive=recursive)
        
        if not yang_files:
            click.echo(click.style("No YANG files found.", fg='yellow'))
            return
        
        click.echo(f"Found {len(yang_files)} YANG file(s)")
        
        # Parse YANG files
        click.echo("Parsing YANG files...")
        search_paths = [str(path_obj.parent if path_obj.is_file() else path_obj.resolve())]
        parser = YANGParser(yang_path=search_paths)
        
        parsed_models = []
        with click.progressbar(yang_files, label='Parsing') as bar:
            for yang_file in bar:
                model = parser.parse_file(yang_file)
                if model:
                    parsed_models.append(model)
        
        if not parsed_models:
            click.echo(click.style("No models successfully parsed.", fg='red'))
            sys.exit(1)
        
        click.echo(f"Successfully parsed {len(parsed_models)} module(s)")
        
        # Generate ontology
        click.echo("Generating SKOS ontology...")
        uri_gen = URIGenerator()
        skos_gen = SKOSGenerator(uri_generator=uri_gen)
        
        if combine or len(parsed_models) == 1:
            # Generate combined ontology
            if len(parsed_models) == 1:
                graph = skos_gen.generate_ontology(parsed_models[0])
            else:
                graph = skos_gen.generate_ontology_for_multiple_models(parsed_models)
            
            # Export ontology
            click.echo(f"Exporting ontology to: {output}")
            ontology_str = skos_gen.export_ontology(graph, format=format)
            
            with open(output, 'w', encoding='utf-8') as f:
                f.write(ontology_str)
            
            click.echo(click.style(f"✓ Ontology exported ({len(graph)} triples)", fg='green'))
        else:
            # Generate separate ontologies
            output_path = Path(output)
            output_dir = output_path.parent
            output_dir.mkdir(parents=True, exist_ok=True)
            
            for model in parsed_models:
                graph = skos_gen.generate_ontology(model)
                model_output = output_dir / f"{model.name}.{format}"
                
                ontology_str = skos_gen.export_ontology(graph, format=format)
                with open(model_output, 'w', encoding='utf-8') as f:
                    f.write(ontology_str)
                
                click.echo(f"  Exported: {model_output.name} ({len(graph)} triples)")
            
            click.echo(click.style(f"✓ Exported {len(parsed_models)} ontologies", fg='green'))
        
        # Show summary
        total_identities = sum(len(m.identities) for m in parsed_models)
        click.echo(f"\nGenerated from {len(parsed_models)} modules with {total_identities} identities")
        
    except Exception as e:
        logger.error(f"Error generating ontology: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command('load-neo4j')
@click.argument('ontology_file', type=click.Path(exists=True))
@click.option('--uri', default='bolt://localhost:7687', help='Neo4j connection URI')
@click.option('--clear', is_flag=True, help='Clear database before loading')
@click.pass_context
def load_neo4j(
    ctx: click.Context,
    ontology_file: str,
    uri: str,
    clear: bool
) -> None:
    """Load RDF ontology into Neo4j database.
    
    ONTOLOGY_FILE: Path to RDF file (Turtle, RDF/XML, etc.)
    
    Examples:
    
        yang-kg load-neo4j ontology.ttl
        
        yang-kg load-neo4j ontology.ttl --clear
        
        yang-kg load-neo4j ontology.ttl --uri bolt://192.168.1.100:7687
    """
    try:
        from rdflib import Graph
        from yang_kg.kg.neo4j_loader import Neo4jLoader
        
        click.echo(f"Loading ontology from: {ontology_file}")
        click.echo(f"Neo4j URI: {uri}")
        
        # Parse RDF file
        click.echo("Parsing RDF file...")
        graph = Graph()
        
        # Detect format from file extension
        file_path = Path(ontology_file)
        format_map = {
            '.ttl': 'turtle',
            '.rdf': 'xml',
            '.xml': 'xml',
            '.jsonld': 'json-ld',
            '.nt': 'nt',
            '.n3': 'n3'
        }
        rdf_format = format_map.get(file_path.suffix.lower(), 'turtle')
        
        graph.parse(ontology_file, format=rdf_format)
        click.echo(f"Parsed {len(graph)} triples")
        
        # Connect to Neo4j
        click.echo("Connecting to Neo4j...")
        loader = Neo4jLoader(uri=uri, auth=None)
        loader.connect()
        
        # Create constraints
        click.echo("Creating constraints...")
        loader.create_constraints()
        
        # Load graph
        if clear:
            click.echo(click.style("Clearing database...", fg='yellow'))
        
        click.echo("Loading graph into Neo4j...")
        with click.progressbar(length=len(graph), label='Loading') as bar:
            stats = loader.load_rdf_graph(graph, clear=clear)
            bar.update(len(graph))
        
        # Display statistics
        click.echo("\n" + "=" * 50)
        click.echo("LOAD STATISTICS")
        click.echo("=" * 50)
        click.echo(f"Nodes created: {stats['nodes_created']}")
        click.echo(f"  - ConceptSchemes: {stats['concept_schemes']}")
        click.echo(f"  - Concepts: {stats['concepts']}")
        click.echo(f"Relationships created: {stats['relationships_created']}")
        
        # Get final statistics
        db_stats = loader.get_statistics()
        click.echo(f"\nDatabase totals:")
        click.echo(f"  Total nodes: {db_stats['total_nodes']}")
        click.echo(f"  Total relationships: {db_stats['total_relationships']}")
        
        loader.close()
        
        click.echo(click.style(f"\n✓ Successfully loaded into Neo4j!", fg='green'))
        click.echo(f"Web interface: http://localhost:7474")
        
    except Exception as e:
        logger.error(f"Error loading to Neo4j: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command('query-neo4j')
@click.argument('cypher_query')
@click.option('--uri', default='bolt://localhost:7687', help='Neo4j connection URI')
@click.option('--limit', default=10, help='Limit number of results')
@click.pass_context
def query_neo4j(
    ctx: click.Context,
    cypher_query: str,
    uri: str,
    limit: int
) -> None:
    """Execute Cypher query against Neo4j database.
    
    CYPHER_QUERY: Cypher query string
    
    Examples:
    
        yang-kg query-neo4j "MATCH (c:Concept) RETURN c.prefLabel LIMIT 5"
        
        yang-kg query-neo4j "MATCH (c:Concept)-[:BROADER]->(b) RETURN c.prefLabel, b.prefLabel"
    """
    try:
        from yang_kg.kg.neo4j_loader import Neo4jLoader
        
        click.echo(f"Connecting to Neo4j at {uri}...")
        
        loader = Neo4jLoader(uri=uri, auth=None)
        loader.connect()
        
        click.echo(f"Executing query...\n")
        
        # Add LIMIT if not present
        query = cypher_query
        if 'LIMIT' not in query.upper():
            query += f" LIMIT {limit}"
        
        results = loader.query_graph(query)
        
        if not results:
            click.echo(click.style("No results found.", fg='yellow'))
        else:
            # Display results
            click.echo("=" * 70)
            click.echo(f"RESULTS ({len(results)} records)")
            click.echo("=" * 70)
            
            for i, record in enumerate(results, 1):
                click.echo(f"\nRecord {i}:")
                for key, value in record.items():
                    # Format value
                    if isinstance(value, dict):
                        click.echo(f"  {key}:")
                        for k, v in value.items():
                            click.echo(f"    {k}: {v}")
                    else:
                        click.echo(f"  {key}: {value}")
        
        loader.close()
        
    except Exception as e:
        logger.error(f"Error querying Neo4j: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)


@cli.command('neo4j-stats')
@click.option('--uri', default='bolt://localhost:7687', help='Neo4j connection URI')
@click.pass_context
def neo4j_stats(ctx: click.Context, uri: str) -> None:
    """Show Neo4j database statistics.
    
    Examples:
    
        yang-kg neo4j-stats
        
        yang-kg neo4j-stats --uri bolt://192.168.1.100:7687
    """
    try:
        from yang_kg.kg.neo4j_loader import Neo4jLoader
        
        click.echo(f"Connecting to Neo4j at {uri}...")
        
        loader = Neo4jLoader(uri=uri, auth=None)
        loader.connect()
        
        stats = loader.get_statistics()
        
        click.echo("\n" + "=" * 50)
        click.echo("NEO4J DATABASE STATISTICS")
        click.echo("=" * 50)
        click.echo(f"Total nodes: {stats['total_nodes']}")
        click.echo(f"  - ConceptSchemes: {stats['concept_schemes']}")
        click.echo(f"  - Concepts: {stats['concepts']}")
        click.echo(f"Total relationships: {stats['total_relationships']}")
        click.echo(f"  - BROADER: {stats['broader_relationships']}")
        
        loader.close()
        
        click.echo(f"\nWeb interface: http://localhost:7474")
        
    except Exception as e:
        logger.error(f"Error getting Neo4j stats: {e}", exc_info=ctx.obj.get('verbose', False))
        click.echo(click.style(f"Error: {e}", fg='red'), err=True)
        sys.exit(1)
