# YANG Knowledge Graph Tool

A comprehensive tool for converting YANG network models into knowledge graphs stored in Neo4j. This tool scans YANG files, parses them using pyang, generates SKOS ontologies, and loads them into a Neo4j graph database for exploration and querying.

## Features

- **YANG File Discovery**: Recursively scan directories for `.yang` files
- **YANG Parsing**: Extract identities, structures, imports, and dependencies using pyang
- **SKOS Ontology Generation**: Convert YANG models to W3C SKOS ontologies
- **RDF Serialization**: Export ontologies in multiple formats (Turtle, RDF/XML, JSON-LD, N-Triples, N3)
- **Neo4j Integration**: Load ontologies into Neo4j as labeled property graphs
- **CLI Interface**: User-friendly command-line interface with progress indicators
- **Hierarchy Preservation**: Maintain YANG identity hierarchies as graph relationships

## Quick Start

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Neo4j database (optional, for graph storage)

### Installation

```bash
# Clone the repository
cd /root/nmop/yang-kg-tool

# Create virtual environment and install dependencies
uv sync

# Verify installation
uv run yang-kg --help
```

### One-Command Workflow

**To scan, parse, generate ontology, and load into Neo4j in a single operation:**

```bash
# Full workflow: scan ’ parse ’ generate ’ load
uv run yang-kg ontology /root/nmop/models \
  --output /tmp/full-ontology.ttl \
  --combine \
  --recursive && \
uv run yang-kg load-neo4j /tmp/full-ontology.ttl --clear
```

**What this does:**
1. Scans `/root/nmop/models` recursively for all `.yang` files
2. Parses all YANG modules and extracts identities
3. Generates a combined SKOS ontology with all modules
4. Exports to `/tmp/full-ontology.ttl` (Turtle format)
5. Loads the ontology into Neo4j, clearing previous data
6. Creates 2,000+ nodes and 5,000+ relationships

**Run this command whenever your models directory is updated to refresh the knowledge graph!**

### Quick Verification

After loading, verify your data:

```bash
# Check database statistics
uv run yang-kg neo4j-stats

# View loaded modules
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme) RETURN s.prefLabel, count(s) as total"

# Explore in browser
# Open http://localhost:7474 in your web browser
```

## CLI Commands

The `yang-kg` CLI provides several commands for working with YANG models and knowledge graphs.

### 1. Scanning Commands

#### `scan` - Discover YANG Files

Recursively scan directories for YANG files.

```bash
# Basic scan
uv run yang-kg scan /path/to/yang/files

# Show statistics
uv run yang-kg scan /path/to/yang/files --stats

# Non-recursive scan
uv run yang-kg scan /path/to/yang/files --no-recursive

# Save output to file
uv run yang-kg scan /path/to/yang/files --output files.json --format json
```

**Options:**
- `--recursive/--no-recursive` - Enable/disable recursive scanning (default: recursive)
- `--stats` - Show file statistics (count, sizes, dates)
- `--format` - Output format: text, json, yaml (default: text)
- `--output/-o` - Save output to file

**Example:**
```bash
uv run yang-kg scan /root/nmop/models --stats
# Found 488 YANG file(s)
# Total size: 6,197,122 bytes
# Average size: 12,699 bytes
```

### 2. Validation Commands

#### `validate` - Validate YANG Files

Parse and validate YANG files for syntax errors.

```bash
# Validate single file
uv run yang-kg validate /path/to/file.yang

# Validate directory
uv run yang-kg validate /path/to/yang/files

# Verbose output
uv run yang-kg validate /path/to/yang/files --verbose
```

**Options:**
- `--verbose/-v` - Show detailed validation output
- `--recursive/--no-recursive` - Enable/disable recursive validation

**Example:**
```bash
uv run yang-kg validate /root/nmop/models/ietf/ietf-interfaces.yang
#  Valid: ietf-interfaces@2014-05-08
```

### 3. Information Commands

#### `info` - Show YANG Model Details

Display detailed information about a YANG module.

```bash
# Show module information
uv run yang-kg info /path/to/file.yang

# Verbose output with structure details
uv run yang-kg info /path/to/file.yang --verbose
```

**Displays:**
- Module name and revision
- Namespace and prefix
- Description
- Identities (with base relationships)
- Imports and dependencies
- Containers and structure (with --verbose)

**Example:**
```bash
uv run yang-kg info /root/nmop/models/ietf/ietf-datastores@2018-02-14.yang

# Output:
# Module: ietf-datastores
# Revision: 2018-02-14
# Namespace: urn:ietf:params:xml:ns:yang:ietf-datastores
# Identities: 8
#   - datastore (base identity)
#   - conventional ’ datastore
#   - running ’ conventional
#   - candidate ’ conventional
#   ...
```

### 4. Ontology Generation Commands

#### `ontology` - Generate SKOS Ontology

Convert YANG models to SKOS ontologies in RDF format.

```bash
# Generate from single file
uv run yang-kg ontology /path/to/file.yang --output ontology.ttl

# Generate from directory (separate files)
uv run yang-kg ontology /path/to/yang/files --output /output/directory/

# Generate combined ontology
uv run yang-kg ontology /path/to/yang/files --output combined.ttl --combine

# Different RDF format
uv run yang-kg ontology /path/to/yang/files --output ontology.rdf --format xml

# JSON-LD output
uv run yang-kg ontology /path/to/yang/files --output ontology.jsonld --format json-ld
```

**Options:**
- `--output/-o` (required) - Output file or directory path
- `--format/-f` - RDF format: turtle, xml, json-ld, n3, nt (default: turtle)
- `--recursive/--no-recursive` - Enable/disable recursive scanning
- `--combine` - Combine all modules into single ontology

**Supported RDF Formats:**
- `turtle` - Turtle/TTL format (default, most readable)
- `xml` - RDF/XML format
- `json-ld` - JSON-LD format
- `n3` - N3 format
- `nt` - N-Triples format

**Example:**
```bash
uv run yang-kg ontology /root/nmop/models --output /tmp/full-ontology.ttl --combine --recursive
# Found 488 YANG file(s)
# Parsing YANG files...
# Successfully parsed 488 module(s)
# Generating SKOS ontology...
#  Ontology exported (18827 triples)
# Generated from 488 modules with 1981 identities
```

### 5. Neo4j Commands

#### `load-neo4j` - Load Ontology into Neo4j

Load RDF ontology into Neo4j graph database.

```bash
# Basic load (clears database first)
uv run yang-kg load-neo4j /path/to/ontology.ttl --clear

# Load without clearing
uv run yang-kg load-neo4j /path/to/ontology.ttl

# Custom Neo4j connection
uv run yang-kg load-neo4j /path/to/ontology.ttl \
  --uri bolt://remote-host:7687 \
  --username neo4j \
  --password mypassword \
  --database yang-kg

# Load with authentication
uv run yang-kg load-neo4j /path/to/ontology.ttl \
  --username neo4j \
  --password password \
  --clear
```

**Options:**
- `INPUT` (required) - Path to RDF file (Turtle, RDF/XML, JSON-LD)
- `--uri` - Neo4j connection URI (default: bolt://localhost:7687)
- `--username/-u` - Neo4j username
- `--password/-p` - Neo4j password
- `--database/-d` - Database name (default: neo4j)
- `--clear` - Clear database before loading

**Example:**
```bash
uv run yang-kg load-neo4j /tmp/full-ontology.ttl --clear
# Loading ontology from: /tmp/full-ontology.ttl
# Parsed 18827 triples
# Connecting to Neo4j...
# Creating constraints...
# Clearing database...
# Loading graph into Neo4j...
#  Successfully loaded into Neo4j!
# Nodes created: 2469 (488 ConceptSchemes, 1981 Concepts)
# Relationships created: 5527
```

#### `query-neo4j` - Execute Cypher Queries

Execute Cypher queries against Neo4j database.

```bash
# Simple query
uv run yang-kg query-neo4j "MATCH (n) RETURN count(n)"

# Query with formatting
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme) RETURN s.prefLabel, s.namespace LIMIT 10"

# JSON output
uv run yang-kg query-neo4j "MATCH (c:Concept) RETURN c.prefLabel" --format json

# Query with authentication
uv run yang-kg query-neo4j "MATCH (n) RETURN n LIMIT 5" \
  --username neo4j \
  --password password
```

**Options:**
- `QUERY` (required) - Cypher query string
- `--uri` - Neo4j connection URI
- `--username/-u` - Neo4j username
- `--password/-p` - Neo4j password
- `--database/-d` - Database name
- `--format/-f` - Output format: table, json, yaml (default: table)

**Example Queries:**

```bash
# Count all nodes
uv run yang-kg query-neo4j "MATCH (n) RETURN count(n) as total"

# List all modules
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme) RETURN s.prefLabel ORDER BY s.prefLabel"

# Find identity hierarchies
uv run yang-kg query-neo4j "MATCH (c:Concept)-[:BROADER]->(p:Concept) RETURN c.prefLabel as child, p.prefLabel as parent"

# Count concepts per module
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme)<-[:IN_SCHEME]-(c:Concept) RETURN s.prefLabel as module, count(c) as concepts ORDER BY concepts DESC"

# Find root identities (no parent)
uv run yang-kg query-neo4j "MATCH (c:Concept) WHERE NOT (c)-[:BROADER]->() RETURN c.prefLabel, c.definition"

# Find all children of a specific concept
uv run yang-kg query-neo4j "MATCH (c:Concept)-[:BROADER]->(p:Concept {prefLabel: 'Datastore'}) RETURN c.prefLabel"
```

#### `neo4j-stats` - Show Database Statistics

Display Neo4j database statistics.

```bash
# Show statistics
uv run yang-kg neo4j-stats

# With authentication
uv run yang-kg neo4j-stats --username neo4j --password password
```

**Options:**
- `--uri` - Neo4j connection URI
- `--username/-u` - Neo4j username
- `--password/-p` - Neo4j password
- `--database/-d` - Database name

**Example:**
```bash
uv run yang-kg neo4j-stats
# Total nodes: 2469
#   - ConceptSchemes: 488
#   - Concepts: 1981
# Total relationships: 5527
#   - BROADER: 1773
```

## Complete Workflow Examples

### Example 1: Process New YANG Models

When you add new YANG files to your models directory:

```bash
# Single command to refresh everything
uv run yang-kg ontology /root/nmop/models \
  --output /tmp/full-ontology.ttl \
  --combine \
  --recursive && \
uv run yang-kg load-neo4j /tmp/full-ontology.ttl --clear

# Verify the update
uv run yang-kg neo4j-stats
```

### Example 2: Process Single Module

Work with a specific YANG module:

```bash
# Scan and validate
uv run yang-kg validate /path/to/ietf-interfaces.yang

# View details
uv run yang-kg info /path/to/ietf-interfaces.yang

# Generate ontology
uv run yang-kg ontology /path/to/ietf-interfaces.yang --output ietf-interfaces.ttl

# Load into Neo4j
uv run yang-kg load-neo4j ietf-interfaces.ttl
```

### Example 3: Generate Multiple Formats

Export ontology in different formats:

```bash
# Turtle (human-readable)
uv run yang-kg ontology /root/nmop/models/ietf --output ietf.ttl --combine

# RDF/XML (standard interchange)
uv run yang-kg ontology /root/nmop/models/ietf --output ietf.rdf --format xml --combine

# JSON-LD (web-friendly)
uv run yang-kg ontology /root/nmop/models/ietf --output ietf.jsonld --format json-ld --combine
```

### Example 4: Query and Explore

Explore the knowledge graph:

```bash
# Get statistics
uv run yang-kg neo4j-stats

# Find most complex modules (most identities)
uv run yang-kg query-neo4j "
  MATCH (s:ConceptScheme)<-[:IN_SCHEME]-(c:Concept)
  RETURN s.prefLabel as module, count(c) as concepts
  ORDER BY concepts DESC
  LIMIT 10
"

# Find all datastore types
uv run yang-kg query-neo4j "
  MATCH (c:Concept)-[:BROADER*]->(root:Concept {prefLabel: 'Datastore'})
  RETURN c.prefLabel, c.definition
"

# Export query results to JSON
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme) RETURN s" --format json > modules.json
```

## Neo4j Graph Schema

### Node Types

**ConceptScheme (YANG Module)**
- `uri`: Unique identifier (URN or HTTP URI)
- `prefLabel`: Human-readable module name
- `definition`: Module description
- `notation`: Module prefix
- `namespace`: YANG namespace URI
- `revision`: Module revision date

**Concept (YANG Identity)**
- `uri`: Unique identifier
- `prefLabel`: Human-readable identity name
- `definition`: Identity description
- `notation`: Identity name in YANG
- `definedIn`: Module where identity is defined

### Relationship Types

- `BROADER`: Hierarchical parent relationship (child ’ parent)
- `NARROWER`: Hierarchical child relationship (parent ’ child)
- `IN_SCHEME`: Concept belongs to ConceptScheme (concept ’ scheme)
- `RELATED`: Related concepts (non-hierarchical)

### Example Graph Structure

```
(ConceptScheme: ietf-datastores)
  ‘ IN_SCHEME
(Concept: datastore)
  ‘ BROADER
(Concept: conventional)   BROADER  > (Concept: datastore)
  ‘ BROADER
(Concept: running)   BROADER  > (Concept: conventional)
```

## Project Structure

```
yang-kg-tool/
   README.md                    # This file
   pyproject.toml               # Project configuration
   .python-version              # Python version (3.10)
   yang_kg/                     # Main package
      __init__.py
      scanner.py               # YANG file discovery
      parser.py                # YANG parsing with pyang
      cli.py                   # Command-line interface
      ontology/
         skos_generator.py   # SKOS ontology generation
      mapping/
         uri_generator.py    # URI generation for entities
      kg/
          neo4j_loader.py      # Neo4j graph database loader
   tests/                       # Test suite
      test_scanner.py          # Scanner tests
      test_parser.py           # Parser tests
      test_cli.py              # CLI tests
      test_ontology.py         # Ontology generation tests
      test_neo4j.py            # Neo4j integration tests
   PHASE1_COMPLETE.md           # Phase 1 documentation
   PHASE2_COMPLETE.md           # Phase 2 documentation
   PHASE3_COMPLETE.md           # Phase 3 documentation
```

## Development

### Running Tests

```bash
# Run all tests
uv run pytest tests/ -v

# Run specific test module
uv run pytest tests/test_parser.py -v

# Run with coverage
uv run pytest tests/ --cov=yang_kg --cov-report=html
```

### Code Quality

```bash
# Format code
uv run black yang_kg/ tests/

# Lint code
uv run ruff check yang_kg/ tests/

# Type checking
uv run mypy yang_kg/
```

## Configuration

### Neo4j Setup

1. **Install Neo4j** (using Docker):
```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=none \
  neo4j:latest
```

2. **Verify Connection**:
```bash
uv run yang-kg neo4j-stats
```

3. **Access Web Interface**:
   - Open http://localhost:7474 in your browser
   - No authentication required (if NEO4J_AUTH=none)

### Environment Variables

You can set default Neo4j connection parameters:

```bash
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USERNAME="neo4j"
export NEO4J_PASSWORD="password"
export NEO4J_DATABASE="neo4j"
```

## Troubleshooting

### Neo4j Connection Issues

```bash
# Check if Neo4j is running
docker ps | grep neo4j

# Check Neo4j logs
docker logs neo4j

# Test connection manually
uv run yang-kg neo4j-stats
```

### YANG Parsing Errors

```bash
# Validate files first
uv run yang-kg validate /path/to/yang/files --verbose

# Check pyang directly
uv run pyang --version
```

### Large Model Directories

For directories with many files, increase timeout:

```bash
# Process in smaller batches
uv run yang-kg ontology /root/nmop/models/ietf --output ietf.ttl --combine
uv run yang-kg ontology /root/nmop/models/openconfig --output openconfig.ttl --combine

# Then load separately or combine RDF files manually
```

## Performance

- **Scanning**: ~500 files in <1 second
- **Parsing**: ~500 modules in ~20 seconds
- **Ontology Generation**: ~500 modules ’ 18,000 triples in ~5 seconds
- **Neo4j Loading**: ~18,000 triples ’ 2,500 nodes + 5,500 relationships in ~25 seconds

Total workflow: **~50 seconds for 488 YANG modules**

## API Documentation

For detailed API documentation, see:
- `PHASE1_COMPLETE.md` - Scanner and Parser
- `PHASE2_COMPLETE.md` - Ontology Generation
- `PHASE3_COMPLETE.md` - Neo4j Integration

## License

This project is part of the NMOP (Network Management Operations) research.

## Contributing

For issues, improvements, or questions:
1. Create an issue describing the problem or enhancement
2. Submit a pull request with tests
3. Ensure all tests pass: `uv run pytest tests/ -v`

## Acknowledgments

- Built with [pyang](https://github.com/mbj4668/pyang) for YANG parsing
- Uses [RDFLib](https://github.com/RDFLib/rdflib) for RDF operations
- Neo4j integration via [neo4j-python-driver](https://github.com/neo4j/neo4j-python-driver)
- CLI powered by [Click](https://click.palletsprojects.com/)