# Quick Start Guide

## Installation

```bash
cd /root/nmop/yang-kg-tool
uv sync
```

## Single Command to Refresh Knowledge Graph

**When models are updated, run this single command:**

```bash
./refresh-kg.sh
```

Or using the CLI directly:

```bash
uv run yang-kg ontology /root/nmop/models \
  --output /tmp/full-ontology.ttl \
  --combine \
  --recursive && \
uv run yang-kg load-neo4j /tmp/full-ontology.ttl --clear
```

## Common Commands

### Check what's in Neo4j
```bash
uv run yang-kg neo4j-stats
```

### Scan for YANG files
```bash
uv run yang-kg scan /root/nmop/models --stats
```

### Validate a YANG file
```bash
uv run yang-kg validate /path/to/file.yang
```

### Get module info
```bash
uv run yang-kg info /path/to/file.yang
```

### Query Neo4j
```bash
# Count all nodes
uv run yang-kg query-neo4j "MATCH (n) RETURN count(n)"

# List all modules
uv run yang-kg query-neo4j "MATCH (s:ConceptScheme) RETURN s.prefLabel ORDER BY s.prefLabel"

# Find hierarchies
uv run yang-kg query-neo4j "MATCH (c:Concept)-[:BROADER]->(p:Concept) RETURN c.prefLabel, p.prefLabel LIMIT 10"
```

### Browse in Web UI
Open http://localhost:7474 in your browser

## Useful Cypher Queries

```cypher
// Count nodes and relationships
MATCH (n) RETURN count(n)
MATCH ()-[r]->() RETURN count(r)

// Find modules with most identities
MATCH (s:ConceptScheme)<-[:IN_SCHEME]-(c:Concept)
RETURN s.prefLabel as module, count(c) as concepts
ORDER BY concepts DESC
LIMIT 10

// Find root identities (no parent)
MATCH (c:Concept)
WHERE NOT (c)-[:BROADER]->()
RETURN c.prefLabel, c.definition

// Find all children of a concept
MATCH (c:Concept)-[:BROADER]->(p:Concept {prefLabel: 'Datastore'})
RETURN c.prefLabel as child

// Find hierarchy depth
MATCH path = (c:Concept)-[:BROADER*]->(root:Concept)
WHERE NOT (root)-[:BROADER]->()
RETURN c.prefLabel, length(path) as depth
ORDER BY depth DESC
```

## Workflow Summary

1. **Scan** - Discover YANG files
2. **Parse** - Extract identities and structure (automatic in ontology command)
3. **Generate** - Create SKOS ontology
4. **Load** - Import into Neo4j
5. **Query** - Explore the knowledge graph

**All in one command:** `./refresh-kg.sh`

## Troubleshooting

**Neo4j not running?**
```bash
docker ps | grep neo4j
docker start neo4j  # If stopped
```

**Test Neo4j connection:**
```bash
uv run yang-kg neo4j-stats
```

**Check YANG file validity:**
```bash
uv run yang-kg validate /path/to/file.yang --verbose
```

## Help

```bash
uv run yang-kg --help
uv run yang-kg scan --help
uv run yang-kg ontology --help
uv run yang-kg load-neo4j --help
uv run yang-kg query-neo4j --help
```

## Full Documentation

See `README.md` for complete documentation.
