#!/bin/bash
# Phase 1 Demonstration Script

echo "========================================"
echo "YANG-KG Tool - Phase 1 Demo"
echo "========================================"
echo ""

echo "1. Check version"
uv run yang-kg --version
echo ""

echo "2. Show help"
uv run yang-kg --help
echo ""

echo "3. Scan IETF models with statistics"
uv run yang-kg scan /root/nmop/models/ietf --stats 2>/dev/null
echo ""

echo "4. Validate all IETF models"
uv run yang-kg validate /root/nmop/models/ietf 2>/dev/null
echo ""

echo "5. Show detailed info for ietf-interfaces"
uv run yang-kg info /root/nmop/models/ietf/ietf-interfaces.yang 2>/dev/null | head -50
echo ""

echo "6. Run full test suite"
uv run pytest tests/ -q
echo ""

echo "========================================"
echo "Phase 1 Demo Complete!"
echo "========================================"
