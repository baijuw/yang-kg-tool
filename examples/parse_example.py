#!/usr/bin/env python3
"""Example script demonstrating YANG parsing capabilities."""

from pathlib import Path
from yang_kg.scanner import YANGScanner
from yang_kg.parser import YANGParser

def main():
    """Parse and display information about YANG models."""
    
    # Initialize scanner and parser
    scanner = YANGScanner()
    
    # Scan for YANG files in IETF directory
    ietf_dir = Path("/root/nmop/models/ietf")
    if ietf_dir.exists():
        print("=== Scanning IETF Models ===")
        yang_files = scanner.scan_directory(str(ietf_dir))
        print(f"Found {len(yang_files)} YANG files\n")
        
        # Parse first few files
        parser = YANGParser(yang_path=[str(ietf_dir)])
        
        for yang_file in yang_files[:3]:  # Parse first 3 files
            print(f"--- Parsing: {yang_file.name} ---")
            model = parser.parse_file(yang_file)
            
            if model:
                print(f"Module: {model.name}")
                print(f"Namespace: {model.namespace}")
                print(f"Prefix: {model.prefix}")
                print(f"Revision: {model.revision}")
                print(f"Identities: {len(model.identities)}")
                if model.identities:
                    for identity in model.identities[:2]:
                        print(f"  - {identity}")
                print(f"Imports: {len(model.imports)}")
                if model.imports:
                    for imp in model.imports[:2]:
                        print(f"  - {imp}")
                print(f"Containers: {len(model.structure['containers'])}")
                print(f"Typedefs: {len(model.structure['typedefs'])}")
                print()
    
    # Scan OpenConfig models
    oc_dir = Path("/root/nmop/models/openconfig")
    if oc_dir.exists():
        print("\n=== OpenConfig Models Statistics ===")
        stats = scanner.get_statistics(str(oc_dir))
        print(f"Total files: {stats['count']}")
        print(f"Total size: {stats['total_size']:,} bytes")
        print(f"Average file size: {stats['average_size']:,} bytes")

if __name__ == "__main__":
    main()
