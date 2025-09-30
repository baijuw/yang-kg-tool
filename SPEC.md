# YANG Knowledge Graph Tool - Implementation Specification

## Project Overview

Build a Python-based tool that accepts YANG models from directories and subdirectories, then creates a knowledge graph according to RFC draft-marcas-nmop-knowledge-graph-yang-03.

**Reference RFC:** https://www.ietf.org/archive/id/draft-marcas-nmop-knowledge-graph-yang-03.html

## Python Environment Setup

**CRITICAL:** This project MUST use `uv` for Python project management and MUST always operate within a virtual environment.

### Initial Setup with uv

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Initialize the project with uv
uv init yang-kg-tool
cd yang-kg-tool

# Create and activate virtual environment
uv venv
source .venv/bin/activate  # On Unix/macOS
# OR
.venv\Scripts\activate     # On Windows

# Add dependencies using uv
uv add pyang rdflib lxml PyYAML click neo4j
uv add --dev pytest pytest-cov black ruff mypy

# Sync environment
uv sync
```

### Environment Requirements

- **Package Manager:** `uv` (https://github.com/astral-sh/uv)
- **Python Version:** 3.10 or higher
- **Virtual Environment:** REQUIRED - all development and execution must happen in `.venv/`
- **Dependency Management:** Use `pyproject.toml` managed by `uv`

### Project Files for uv

The project will include:
- `pyproject.toml` - Project metadata and dependencies (managed by uv)
- `.python-version` - Python version specification
- `uv.lock` - Locked dependencies (committed to git)
- `.venv/` - Virtual environment directory (NOT committed to git)

### Working in the Project

```bash
# Always activate virtual environment first
source .venv/bin/activate

# Install/update dependencies
uv sync

# Add new dependency
uv add <package-name>

# Add development dependency
uv add --dev <package-name>

# Run the tool (within venv)
uv run yang-kg scan ./models

# Run tests (within venv)
uv run pytest

# Run with specific Python version
uv run --python 3.11 yang-kg scan ./models
```

## Core Requirements

### 1. Input
- Recursively scan directories for `.yang` files
- Parse YANG models to extract structure, identities, and relationships
- Support standard YANG models (IETF, OpenConfig)

### 2. Output
- SKOS/OWL ontology files (Turtle format)
- RML mapping files
- Knowledge graph as RDF triples (Turtle, N-Triples, or JSON-LD)
- Optional: Support for triple store loading (Apache Jena Fuseki)

### 3. Key Features
- Automatic YANG identity → SKOS concept conversion
- YANG module → SKOS ConceptScheme conversion
- Identity inheritance → skos:broader relationships
- Capture YANG augmentations, imports, and includes
- Generate unique URIs for all entities
- Support JSON and XML instance data transformation

## Technical Stack

### Required Dependencies (via uv)

Add these using `uv add`:
```bash
uv add pyang>=2.5.0          # YANG parsing
uv add rdflib>=6.0.0         # RDF graph manipulation
uv add lxml>=4.9.0           # XML processing
uv add PyYAML>=6.0           # Configuration files
uv add click>=8.0.0          # CLI interface
uv add neo4j>=5.0.0          # Neo4j graph database driver
uv add rdflib-jsonld>=0.6.0  # JSON-LD support
uv add requests>=2.28.0      # HTTP requests for remote models
```

### Development Dependencies (via uv)

Add these using `uv add --dev`:
```bash
uv add --dev pytest>=7.0.0         # Testing framework
uv add --dev pytest-cov>=4.0.0     # Test coverage
uv add --dev black>=23.0.0         # Code formatting
uv add --dev ruff>=0.1.0           # Linting
uv add --dev mypy>=1.0.0           # Type checking
uv add --dev types-PyYAML          # Type stubs
uv add --dev types-requests        # Type stubs
```

### pyproject.toml Structure

The project uses `pyproject.toml` managed by `uv`:

```toml
[project]
name = "yang-kg-tool"
version = "0.1.0"
description = "YANG to Knowledge Graph conversion tool"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "pyang>=2.5.0",
    "rdflib>=6.0.0",
    "lxml>=4.9.0",
    "PyYAML>=6.0",
    "click>=8.0.0",
    "neo4j>=5.0.0",
    "rdflib-jsonld>=0.6.0",
    "requests>=2.28.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "black>=23.0.0",
    "ruff>=0.1.0",
    "mypy>=1.0.0",
    "types-PyYAML",
    "types-requests",
]

[project.scripts]
yang-kg = "yang_kg.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.black]
line-length = 100
target-version = ['py310']

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
```

## Project Structure

```
yang-kg-tool/
├── .venv/                     # Virtual environment (DO NOT COMMIT)
├── .python-version            # Python version for uv
├── pyproject.toml             # Project config managed by uv
├── uv.lock                    # Locked dependencies (COMMIT THIS)
├── .gitignore                 # Ignore .venv, __pycache__, etc.
├── README.md
├── SPEC.md
├── models/                    # YANG model directory
│   ├── iana/                  # IANA YANG models
│   ├── ietf/                  # IETF YANG models
│   ├── openconfig/            # OpenConfig YANG models
│   │   ├── acl/
│   │   ├── aft/
│   │   ├── bfd/
│   │   ├── bgp/
│   │   ├── defined-sets/
│   │   ├── extensions/
│   │   ├── gnsi/
│   │   ├── gribi/
│   │   ├── interfaces/
│   │   ├── isis/
│   │   ├── keychain/
│   │   ├── lacp/
│   │   ├── lldp/
│   │   ├── local-routing/
│   │   ├── mpls/
│   │   ├── multicast/
│   │   ├── network-instance/
│   │   ├── optical-transport/
│   │   ├── ospf/
│   │   ├── p4rt/
│   │   ├── pcep/
│   │   ├── platform/
│   │   ├── policy/
│   │   ├── policy-forwarding/
│   │   ├── qos/
│   │   ├── rib/
│   │   ├── sampling/
│   │   ├── segment-routing/
│   │   ├── system/
│   │   ├── test/
│   │   ├── types/
│   │   └── vlan/
│   └── srl_nokia/             # Nokia SR Linux YANG models
│       └── models/
│           ├── acl/
│           ├── bfd/
│           ├── common/
│           ├── ethcfm/
│           ├── grpc/
│           ├── interfaces/
│           ├── network-instance/
│           ├── oam/
│           ├── platform/
│           ├── qos/
│           ├── routing-policy/
│           ├── sync/
│           ├── system/
│           ├── transport-security/
│           ├── tunnel/
│           └── twamp/
├── yang_kg/
│   ├── __init__.py
│   ├── cli.py                 # CLI interface
│   ├── scanner.py             # Directory scanning
│   ├── parser.py              # YANG parsing
│   ├── ontology/
│   │   ├── __init__.py
│   │   ├── skos_generator.py  # SKOS generation
│   │   └── owl_generator.py   # OWL generation (optional)
│   ├── mapping/
│   │   ├── __init__.py
│   │   ├── rml_generator.py   # RML mapping creation
│   │   └── uri_generator.py   # URI pattern management
│   ├── kg/
│   │   ├── __init__.py
│   │   ├── materializer.py    # RDF triple generation
│   │   ├── loader.py          # Triple store loading
│   │   └── neo4j_loader.py    # Neo4j LPG loading
│   └── utils/
│       ├── __init__.py
│       ├── config.py          # Configuration management
│       └── validator.py       # Validation utilities
├── tests/
│   ├── __init__.py
│   ├── test_scanner.py
│   ├── test_parser.py
│   ├── test_ontology.py
│   ├── test_neo4j.py
│   └── fixtures/
│       └── sample_yang/       # Sample YANG files
├── examples/
│   ├── sample_config.yaml
│   └── sample_yang_models/
└── docs/
    ├── user_guide.md
    └── api_reference.md
```

### .gitignore

```gitignore
# Virtual environment
.venv/
venv/
env/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Testing
.pytest_cache/
.coverage
htmlcov/
*.cover

# IDEs
.vscode/
.idea/
*.swp
*.swo
*~

# Project specific
output/
*.ttl
*.rdf
*.log
yang-kg.log

# OS
.DS_Store
Thumbs.db
```

## Component Specifications

### 1. Scanner Module (`scanner.py`)

**Purpose:** Recursively discover YANG files in directories

**Class:** `YANGScanner`

**Methods:**
- `scan_directory(path: str, recursive: bool = True) -> List[Path]`
  - Returns list of `.yang` file paths
  - Handles symlinks appropriately
  - Logs discovered files

**Output:** List of YANG file paths with metadata (size, modified date)

---

### 2. Parser Module (`parser.py`)

**Purpose:** Parse YANG models and extract structure

**Class:** `YANGParser`

**Dependencies:** Uses `pyang` library

**Methods:**
- `parse_file(yang_file: Path) -> YANGModel`
  - Parse single YANG file
  - Return structured model object

- `extract_identities(model: YANGModel) -> List[Identity]`
  - Extract all identity statements
  - Capture base relationships

- `extract_structure(model: YANGModel) -> Dict`
  - Extract containers, lists, leafs
  - Capture paths and types

- `extract_dependencies(model: YANGModel) -> Dict`
  - Extract imports and includes
  - Capture augmentations and deviations

**Data Classes:**
```python
@dataclass
class YANGModel:
    name: str
    namespace: str
    prefix: str
    revision: str
    identities: List[Identity]
    imports: List[str]
    includes: List[str]
    augmentations: List[Augmentation]
    structure: Dict

@dataclass
class Identity:
    name: str
    base: Optional[str]
    description: Optional[str]
    reference: Optional[str]
```

---

### 3. SKOS Generator Module (`ontology/skos_generator.py`)

**Purpose:** Convert YANG models to SKOS representation

**Class:** `SKOSGenerator`

**Methods:**
- `generate_concept_scheme(model: YANGModel) -> Graph`
  - Create skos:ConceptScheme for YANG module
  - Use YANG namespace as base URI

- `generate_concepts(identities: List[Identity]) -> List[Resource]`
  - Convert each identity to skos:Concept
  - Add labels and descriptions

- `generate_hierarchy(identities: List[Identity]) -> Graph`
  - Create skos:broader relationships based on base statements
  - Build complete taxonomy

- `export_ontology(graph: Graph, format: str = 'turtle') -> str`
  - Serialize to RDF format
  - Support: turtle, xml, json-ld, n3

**RDF Namespaces:**
```python
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
YANG = Namespace("urn:ietf:params:xml:ns:yang:")
YANGKG = Namespace("http://example.org/yang-kg#")
```

**Example Output (Turtle):**
```turtle
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix yang: <urn:ietf:params:xml:ns:yang:ietf-interfaces#> .

yang:ietf-interfaces a skos:ConceptScheme ;
    skos:prefLabel "IETF Interfaces Module" ;
    skos:definition "YANG module for managing network interfaces" .

yang:interface-type a skos:Concept ;
    skos:inScheme yang:ietf-interfaces ;
    skos:prefLabel "Interface Type" .

yang:ethernet a skos:Concept ;
    skos:inScheme yang:ietf-interfaces ;
    skos:broader yang:interface-type ;
    skos:prefLabel "Ethernet Interface" .
```

---

### 4. RML Generator Module (`mapping/rml_generator.py`)

**Purpose:** Generate RML mappings for YANG data transformation

**Class:** `RMLGenerator`

**Methods:**
- `generate_mapping(model: YANGModel, format: str = 'json') -> str`
  - Create RML mapping for JSON or XML YANG data
  - Map YANG paths to ontology URIs

- `create_triples_map(path: str, concept_uri: str) -> str`
  - Generate RML TriplesMap for specific YANG node

**RML Template Structure:**
```turtle
@prefix rr: <http://www.w3.org/ns/r2rml#> .
@prefix rml: <http://semweb.mmlab.be/ns/rml#> .

<#InterfaceMapping> a rr:TriplesMap ;
    rml:logicalSource [
        rml:source "interfaces.json" ;
        rml:referenceFormulation ql:JSONPath ;
        rml:iterator "$.interfaces.interface[*]"
    ] ;
    rr:subjectMap [
        rr:template "http://example.org/device/{device-id}/interface/{name}" ;
        rr:class yang:Interface
    ] ;
    rr:predicateObjectMap [
        rr:predicate yang:hasName ;
        rr:objectMap [ rml:reference "name" ]
    ] .
```

---

### 5. URI Generator Module (`mapping/uri_generator.py`)

**Purpose:** Generate consistent, unique URIs for entities

**Class:** `URIGenerator`

**Methods:**
- `generate_device_uri(device_id: str) -> str`
- `generate_interface_uri(device_id: str, interface_name: str) -> str`
- `generate_concept_uri(module: str, concept: str) -> str`

**URI Patterns:**
```
Device:    http://example.org/device/{device-id}
Interface: http://example.org/device/{device-id}/interface/{name}
Concept:   urn:ietf:params:xml:ns:yang:{module}#{concept}
```

---

### 6. Materializer Module (`kg/materializer.py`)

**Purpose:** Generate RDF triples from YANG instance data

**Class:** `KGMaterializer`

**Methods:**
- `materialize(instance_data: Dict, mappings: str, format: str) -> Graph`
  - Apply RML mappings to instance data
  - Generate RDF graph

- `load_instance_data(file: Path, format: str) -> Dict`
  - Load JSON or XML YANG instance data

- `export_graph(graph: Graph, output: Path, format: str)`
  - Write RDF graph to file

---

### 7. Neo4j Loader Module (`kg/neo4j_loader.py`)

**Purpose:** Load knowledge graph into Neo4j database

**Class:** `Neo4jLoader`

**Connection Details:**
- **URI:** `bolt://localhost:7687`
- **Authentication:** None (NEO4J_AUTH=none)
- **Docker Container:** `neo4j-anon`
- **Web Interface:** http://localhost:7474

**Methods:**
- `connect() -> Driver`
  - Connect to Neo4j instance
  - Return Neo4j driver object

- `create_constraints()`
  - Create uniqueness constraints on URIs
  - Create indexes for performance

- `load_rdf_graph(graph: Graph)`
  - Convert RDF triples to Neo4j nodes and relationships
  - Use neosemantics (n10s) plugin if available
  - Alternative: Custom RDF-to-LPG transformation

- `load_yang_ontology(ontology: Graph)`
  - Load SKOS concepts as Neo4j nodes
  - Create hierarchy relationships (broader/narrower)

- `query_graph(cypher: str) -> List[Dict]`
  - Execute Cypher query
  - Return results

- `close()`
  - Close driver connection

**Neo4j Node Structure:**
```cypher
// Concept node from SKOS
(:Concept {
  uri: "urn:ietf:params:xml:ns:yang:ietf-interfaces#ethernet",
  prefLabel: "Ethernet Interface",
  inScheme: "urn:ietf:params:xml:ns:yang:ietf-interfaces"
})

// Relationship
(:Concept)-[:BROADER]->(:Concept)
(:Concept)-[:IN_SCHEME]->(:ConceptScheme)

// Instance data nodes
(:Device {
  uri: "http://example.org/device/router-1",
  name: "router-1"
})

(:Interface {
  uri: "http://example.org/device/router-1/interface/eth0",
  name: "eth0",
  type: "ethernet"
})

(:Device)-[:HAS_INTERFACE]->(:Interface)
```

**Usage Example:**
```python
from yang_kg.kg.neo4j_loader import Neo4jLoader

loader = Neo4jLoader(uri="bolt://localhost:7687", auth=None)
loader.connect()
loader.create_constraints()
loader.load_rdf_graph(rdf_graph)
loader.close()
```

---

### 8. CLI Module (`cli.py`)

**Purpose:** Command-line interface

**Using:** `click` library

**Commands:**

```bash
# Scan and parse YANG models from the models directory
yang-kg scan ./models --output ontology.ttl

# Scan specific vendor models
yang-kg scan ./models/openconfig --output openconfig-ontology.ttl
yang-kg scan ./models/ietf --output ietf-ontology.ttl
yang-kg scan ./models/srl_nokia --output nokia-ontology.ttl

# Generate ontology only
yang-kg ontology ./models --format turtle

# Generate RML mappings
yang-kg mappings ./models --data-format json

# Full pipeline: ontology + mappings + materialize
yang-kg build ./models --instance-data data.json --output kg.ttl

# Load to Neo4j (NEW)
yang-kg load-neo4j kg.ttl --uri bolt://localhost:7687

# Full pipeline with Neo4j loading
yang-kg build ./models \
  --instance-data data.json \
  --output kg.ttl \
  --load-neo4j

# Query Neo4j
yang-kg query-neo4j "MATCH (n:Concept) RETURN n LIMIT 10"

# Validate YANG models
yang-kg validate ./models

# Load to RDF triple store
yang-kg load kg.ttl --endpoint http://localhost:3030/yang --dataset default
```

**Options:**
- `--recursive / --no-recursive`: Scan subdirectories (default: true)
- `--format`: RDF serialization format (turtle, xml, json-ld, nt)
- `--config`: Configuration file path
- `--verbose`: Detailed logging
- `--output`: Output file/directory
- `--neo4j-uri`: Neo4j connection URI (default: bolt://localhost:7687)
- `--neo4j-auth`: Neo4j authentication (default: none)
- `--load-neo4j`: Load results into Neo4j after generation

---

### 8. Configuration Module (`utils/config.py`)

**Purpose:** Manage configuration

**Config File Format (YAML):**
```yaml
# config.yaml
scanner:
  recursive: true
  extensions: [".yang"]
  base_path: "./models"  # Default path to YANG models
  
ontology:
  base_uri: "http://example.org/yang-kg#"
  format: "turtle"
  include_owl: false
  
mappings:
  data_format: "json"
  generate_rml: true
  
materialization:
  output_format: "turtle"
  validate: true

neo4j:
  enabled: true
  uri: "bolt://localhost:7687"
  auth: null  # No authentication (NEO4J_AUTH=none)
  database: "neo4j"
  batch_size: 1000
  create_constraints: true
  use_neosemantics: false  # Use custom RDF-to-LPG if true requires n10s plugin
  
triple_store:
  endpoint: "http://localhost:3030/yang"
  dataset: "default"
  username: null
  password: null

logging:
  level: "INFO"
  file: "yang-kg.log"
```

---

### 9. Validator Module (`utils/validator.py`)

**Purpose:** Validate YANG models and RDF graphs

**Functions:**
- `validate_yang_model(file: Path) -> Tuple[bool, List[str]]`
  - Use pyang validation
  - Return success + error messages

- `validate_rdf_graph(graph: Graph) -> Tuple[bool, List[str]]`
  - Check RDF syntax
  - Validate against SHACL shapes (optional)

---

## Implementation Phases

### Phase 0: Project Initialization (Priority: CRITICAL)
**MUST BE COMPLETED FIRST**
- Initialize project with `uv init yang-kg-tool`
- Create virtual environment with `uv venv`
- Set up `.python-version` file (3.10 or higher)
- Create initial `pyproject.toml` with project metadata
- Add all required dependencies using `uv add`
- Add all development dependencies using `uv add --dev`
- Create `.gitignore` file
- Verify virtual environment activation works
- Run `uv sync` to ensure environment is ready
- **All subsequent phases MUST run within the virtual environment**

### Phase 1: Core Infrastructure (Priority: HIGH)
**Prerequisite: Phase 0 must be complete, venv must be activated**
- Project setup with proper structure
- Scanner module with support for models/ directory structure
- Parser module with pyang integration
- Basic CLI interface
- Unit tests for scanner and parser
- **Run all commands with `uv run` or within activated venv**

### Phase 2: Ontology Generation (Priority: HIGH)
**Prerequisite: Phase 1 complete, venv activated**
- SKOS generator for identities
- URI generator
- RDF serialization
- Tests with sample YANG models from models/ietf and models/openconfig
- **All development in virtual environment**

### Phase 3: Neo4j Integration (Priority: HIGH)
**Prerequisite: Phase 2 complete, venv activated**
- Neo4j loader module
- RDF to LPG conversion
- Connection to bolt://localhost:7687 with no auth
- Constraint and index creation
- CLI commands for Neo4j operations
- Integration tests with Neo4j container
- **Use `uv run` for all test executions**

### Phase 4: Mapping & Materialization (Priority: MEDIUM)
**Prerequisite: Phase 3 complete, venv activated**
- RML generator
- Basic materializer for JSON data
- Integration tests
- Support for cross-vendor model integration
- **Maintain virtual environment throughout**

### Phase 5: Advanced Features (Priority: LOW)
- OWL class generation
- RDF triple store loader
- XML data support
- Validation enhancements
- Performance optimization for large model sets

### Phase 6: Multi-Vendor Support (Priority: MEDIUM)
- Test with all vendor models (iana, ietf, openconfig, nokia)
- Handle vendor-specific augmentations
- Cross-reference between vendor models
- Unified concept mapping across vendors

### Phase 7: Polish & Documentation (Priority: MEDIUM)
- Complete documentation
- Example queries for Neo4j (Cypher) and SPARQL
- Performance optimization
- Docker compose file for complete stack
- Update README with uv usage instructions

---

## Testing Requirements

### Unit Tests
- Test scanner with nested directories (use actual models/ structure)
- Test parser with various YANG models from iana/, ietf/, openconfig/, srl_nokia/
- Test SKOS generation with identity hierarchies
- Test URI generation uniqueness
- Test Neo4j connection and data loading
- Test RDF to LPG conversion

### Integration Tests
- End-to-end: YANG files → RDF graph
- End-to-end: YANG files → Neo4j graph
- Test with real YANG models from models/ directory
- Test with models from all vendors (iana, ietf, openconfig, nokia)
- Validate RDF output structure
- Validate Neo4j graph structure

### Test Fixtures
- Use actual models from `models/` directory
- Include sample YANG models in `tests/fixtures/` for unit tests
- Test cross-vendor integration (e.g., ietf-interfaces with openconfig-interfaces)

---

## Success Criteria

1. ✅ Successfully scan models/ directory and all subdirectories, finding all `.yang` files
2. ✅ Parse YANG models from all vendors (iana, ietf, openconfig, nokia) without errors using pyang
3. ✅ Generate valid SKOS ontology with concept hierarchies
4. ✅ Generate consistent URIs for all entities
5. ✅ Export valid RDF graphs in multiple formats
6. ✅ Successfully connect to Neo4j at bolt://localhost:7687 with no auth
7. ✅ Load RDF graph into Neo4j as labeled property graph
8. ✅ Handle YANG imports and augmentations correctly
9. ✅ Support cross-vendor model integration
10. ✅ Provide clear CLI interface with help documentation
11. ✅ Pass all unit and integration tests
12. ✅ Work with all vendor YANG models in models/ directory
13. ✅ Query Neo4j graph using Cypher
14. ✅ Generate relationship mappings between vendor-specific models

---

## Example Usage

```bash
# Install
pip install -e .

# Basic usage: Generate ontology from all YANG models
yang-kg scan ./models --output ontology.ttl

# Generate ontology from specific vendor
yang-kg scan ./models/openconfig/interfaces --output oc-interfaces.ttl

# Load into Neo4j
yang-kg scan ./models --output ontology.ttl --load-neo4j

# Full pipeline with instance data and Neo4j
yang-kg build ./models \
  --instance-data network-state.json \
  --output knowledge-graph.ttl \
  --load-neo4j \
  --config config.yaml

# Generate only mappings for OpenConfig BGP
yang-kg mappings ./models/openconfig/bgp \
  --data-format json \
  --output openconfig-bgp-mapping.rml.ttl

# Query Neo4j for all interface concepts
yang-kg query-neo4j "MATCH (c:Concept)-[:IN_SCHEME]->(s:ConceptScheme) WHERE s.prefLabel =~ '.*[Ii]nterface.*' RETURN c.prefLabel, c.uri LIMIT 20"

# Compare IETF and OpenConfig interface models
yang-kg compare ./models/ietf/ietf-interfaces.yang ./models/openconfig/interfaces
```

---

## Neo4j Setup

The Neo4j database is already running via Docker with the following configuration:

```bash
# Container is already running
docker run --name neo4j-anon \
  -p 7474:7474 \
  -p 7687:7687 \
  -d \
  --env NEO4J_AUTH=none \
  neo4j
```

**Access Points:**
- **Bolt Protocol:** bolt://localhost:7687 (for drivers)
- **HTTP API:** http://localhost:7474 (for web interface)
- **Authentication:** None (NEO4J_AUTH=none)

**Web Interface:**
Navigate to http://localhost:7474 in your browser to:
- Visualize the knowledge graph
- Run Cypher queries interactively
- Explore relationships between YANG concepts

**Example Cypher Queries:**
```cypher
// Find all concept schemes (YANG modules)
MATCH (cs:ConceptScheme)
RETURN cs.prefLabel, cs.uri

// Find identity hierarchy in ietf-interfaces
MATCH path = (c:Concept)-[:BROADER*]->(root:Concept)
WHERE c.inScheme = 'urn:ietf:params:xml:ns:yang:ietf-interfaces'
RETURN path

// Find concepts that appear in multiple vendor models
MATCH (c1:Concept)-[:EQUIVALENT_TO]-(c2:Concept)
WHERE c1.inScheme CONTAINS 'ietf' AND c2.inScheme CONTAINS 'openconfig'
RETURN c1.prefLabel, c1.inScheme, c2.inScheme

// Find all interfaces across devices
MATCH (d:Device)-[:HAS_INTERFACE]->(i:Interface)
RETURN d.name, collect(i.name) as interfaces
```

---

## References

- RFC Draft: https://www.ietf.org/archive/id/draft-marcas-nmop-knowledge-graph-yang-03.html
- YANG RFC 7950: https://www.rfc-editor.org/rfc/rfc7950
- SKOS Specification: https://www.w3.org/TR/skos-reference/
- RML Specification: https://rml.io/specs/rml/
- pyang Documentation: https://github.com/mbj4668/pyang

---

## Notes for Implementation

- Start with Phase 1 to establish solid foundation
- Use test-driven development approach
- Phase 3 (Neo4j Integration) should be prioritized after Phase 2
- The models/ directory structure is already in place with 4 vendors:
  - **iana/**: IANA YANG models
  - **ietf/**: IETF standard models
  - **openconfig/**: OpenConfig models (30+ subdirectories)
  - **srl_nokia/models/**: Nokia SR Linux vendor models (15+ subdirectories)
- Neo4j is accessible at bolt://localhost:7687 with no authentication
- Focus on handling large model sets efficiently (100+ YANG files)
- Prioritize working with standard YANG models first (ietf, openconfig)
- Keep code modular and well-documented
- Follow PEP 8 style guidelines
- Use type hints throughout the codebase
- Handle vendor-specific extensions and augmentations gracefully
- Support querying across multiple vendor implementations of the same concepts (e.g., interfaces)

## Docker Environment

### Neo4j Container
```bash
# Already running - verify with:
docker ps | grep neo4j-anon

# If needed to restart:
docker restart neo4j-anon

# View logs:
docker logs neo4j-anon

# Stop container:
docker stop neo4j-anon

# Remove container (if needed to recreate):
docker rm neo4j-anon
```

### Future: Complete Stack with Docker Compose
```yaml
# docker-compose.yml (future enhancement)
version: '3.8'
services:
  neo4j:
    image: neo4j:latest
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=none
    volumes:
      - neo4j_data:/data
      
  yang-kg-tool:
    build: .
    volumes:
      - ./models:/app/models
      - ./output:/app/output
    depends_on:
      - neo4j
    command: yang-kg scan /app/models --load-neo4j

volumes:
  neo4j_data:
```