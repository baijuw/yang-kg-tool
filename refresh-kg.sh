#!/bin/bash
#
# refresh-kg.sh - Refresh YANG Knowledge Graph in Neo4j
#
# This script performs the complete workflow:
# 1. Scans YANG models directory
# 2. Parses all YANG modules
# 3. Generates combined SKOS ontology
# 4. Loads ontology into Neo4j (clearing previous data)
#
# Usage:
#   ./refresh-kg.sh [MODELS_DIR] [OUTPUT_FILE]
#
# Arguments:
#   MODELS_DIR   - Directory containing YANG files (default: /root/nmop/models)
#   OUTPUT_FILE  - Temporary ontology file (default: /tmp/full-ontology.ttl)
#
# Environment Variables:
#   NEO4J_URI      - Neo4j connection URI (default: bolt://localhost:7687)
#   NEO4J_USERNAME - Neo4j username (optional)
#   NEO4J_PASSWORD - Neo4j password (optional)
#   NEO4J_DATABASE - Neo4j database name (default: neo4j)
#
# Example:
#   ./refresh-kg.sh
#   ./refresh-kg.sh /path/to/models /tmp/ontology.ttl
#   NEO4J_USERNAME=neo4j NEO4J_PASSWORD=password ./refresh-kg.sh

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
MODELS_DIR="${1:-/root/nmop/models}"
OUTPUT_FILE="${2:-/tmp/full-ontology.ttl}"
NEO4J_URI="${NEO4J_URI:-bolt://localhost:7687}"
NEO4J_DATABASE="${NEO4J_DATABASE:-neo4j}"

# Print banner
echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║    YANG Knowledge Graph Refresh Tool                  ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if models directory exists
if [ ! -d "$MODELS_DIR" ]; then
    echo -e "${RED}✗ Error: Models directory not found: $MODELS_DIR${NC}"
    exit 1
fi

echo -e "${YELLOW}Configuration:${NC}"
echo -e "  Models directory: ${BLUE}$MODELS_DIR${NC}"
echo -e "  Output file:      ${BLUE}$OUTPUT_FILE${NC}"
echo -e "  Neo4j URI:        ${BLUE}$NEO4J_URI${NC}"
echo -e "  Neo4j database:   ${BLUE}$NEO4J_DATABASE${NC}"
echo ""

# Step 1: Generate ontology
echo -e "${YELLOW}[1/2] Generating SKOS ontology...${NC}"
if [ -n "$NEO4J_USERNAME" ] && [ -n "$NEO4J_PASSWORD" ]; then
    echo -e "  Using authentication: ${BLUE}$NEO4J_USERNAME${NC}"
fi

uv run yang-kg ontology "$MODELS_DIR" \
    --output "$OUTPUT_FILE" \
    --combine \
    --recursive

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Failed to generate ontology${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Ontology generated successfully${NC}"
echo ""

# Step 2: Load into Neo4j
echo -e "${YELLOW}[2/2] Loading ontology into Neo4j...${NC}"

# Build neo4j command
NEO4J_CMD="uv run yang-kg load-neo4j \"$OUTPUT_FILE\" --clear"

if [ -n "$NEO4J_URI" ]; then
    NEO4J_CMD="$NEO4J_CMD --uri \"$NEO4J_URI\""
fi

if [ -n "$NEO4J_DATABASE" ]; then
    NEO4J_CMD="$NEO4J_CMD --database \"$NEO4J_DATABASE\""
fi

if [ -n "$NEO4J_USERNAME" ]; then
    NEO4J_CMD="$NEO4J_CMD --username \"$NEO4J_USERNAME\""
fi

if [ -n "$NEO4J_PASSWORD" ]; then
    NEO4J_CMD="$NEO4J_CMD --password \"$NEO4J_PASSWORD\""
fi

# Execute load command
eval $NEO4J_CMD

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ Failed to load into Neo4j${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Loaded into Neo4j successfully${NC}"
echo ""

# Get statistics
echo -e "${YELLOW}Fetching database statistics...${NC}"
STATS_CMD="uv run yang-kg neo4j-stats"

if [ -n "$NEO4J_URI" ]; then
    STATS_CMD="$STATS_CMD --uri \"$NEO4J_URI\""
fi

if [ -n "$NEO4J_DATABASE" ]; then
    STATS_CMD="$STATS_CMD --database \"$NEO4J_DATABASE\""
fi

if [ -n "$NEO4J_USERNAME" ]; then
    STATS_CMD="$STATS_CMD --username \"$NEO4J_USERNAME\""
fi

if [ -n "$NEO4J_PASSWORD" ]; then
    STATS_CMD="$STATS_CMD --password \"$NEO4J_PASSWORD\""
fi

eval $STATS_CMD
echo ""

# Success message
echo -e "${GREEN}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  Knowledge Graph Refresh Complete!                    ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "Explore your knowledge graph:"
echo -e "  • Web UI: ${BLUE}http://localhost:7474${NC}"
echo -e "  • Query:  ${BLUE}uv run yang-kg query-neo4j \"MATCH (n) RETURN n LIMIT 10\"${NC}"
echo ""