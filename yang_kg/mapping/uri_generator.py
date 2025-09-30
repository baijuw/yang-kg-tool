"""URI generator module for creating consistent URIs for YANG entities."""

import logging
import re
from typing import Optional
from urllib.parse import quote

logger = logging.getLogger(__name__)


class URIGenerator:
    """Generator for consistent, unique URIs for YANG entities."""
    
    def __init__(self, base_uri: str = "http://example.org/yang-kg") -> None:
        """Initialize the URI generator.
        
        Args:
            base_uri: Base URI for generated URIs
        """
        self.base_uri = base_uri.rstrip('/')
        logger.info(f"Initialized URIGenerator with base URI: {self.base_uri}")
    
    def generate_module_uri(self, namespace: str, module_name: str) -> str:
        """Generate URI for a YANG module.
        
        Args:
            namespace: YANG module namespace
            module_name: YANG module name
            
        Returns:
            URI for the module
        """
        # Use the YANG namespace if it looks like a URN
        if namespace.startswith('urn:'):
            return namespace
        elif namespace.startswith('http://') or namespace.startswith('https://'):
            return namespace
        else:
            # Fallback to creating a URN
            return f"urn:yang:{module_name}"
    
    def generate_concept_uri(self, module: str, concept: str, namespace: Optional[str] = None) -> str:
        """Generate URI for a YANG identity/concept.
        
        Args:
            module: Module name
            concept: Concept/identity name
            namespace: Optional module namespace
            
        Returns:
            URI for the concept
        """
        # Clean the concept name
        clean_concept = self._clean_name(concept)
        
        # If namespace provided and is a URN/URL, use it
        if namespace:
            if namespace.startswith('urn:'):
                return f"{namespace}#{clean_concept}"
            elif namespace.startswith('http://') or namespace.startswith('https://'):
                return f"{namespace}#{clean_concept}"
        
        # Default: use module-based URN
        return f"urn:yang:{module}#{clean_concept}"
    
    def generate_concept_scheme_uri(self, module: str, namespace: Optional[str] = None) -> str:
        """Generate URI for a SKOS ConceptScheme (YANG module).
        
        Args:
            module: Module name
            namespace: Optional module namespace
            
        Returns:
            URI for the concept scheme
        """
        if namespace:
            if namespace.startswith('urn:') or namespace.startswith('http://') or namespace.startswith('https://'):
                return namespace
        
        return f"urn:yang:{module}"
    
    def generate_device_uri(self, device_id: str) -> str:
        """Generate URI for a network device.
        
        Args:
            device_id: Device identifier
            
        Returns:
            URI for the device
        """
        clean_id = self._clean_name(device_id)
        return f"{self.base_uri}/device/{clean_id}"
    
    def generate_interface_uri(self, device_id: str, interface_name: str) -> str:
        """Generate URI for a network interface.
        
        Args:
            device_id: Device identifier
            interface_name: Interface name
            
        Returns:
            URI for the interface
        """
        clean_device = self._clean_name(device_id)
        clean_interface = self._clean_name(interface_name)
        return f"{self.base_uri}/device/{clean_device}/interface/{clean_interface}"
    
    def generate_container_uri(self, module: str, container_name: str, namespace: Optional[str] = None) -> str:
        """Generate URI for a YANG container.
        
        Args:
            module: Module name
            container_name: Container name
            namespace: Optional module namespace
            
        Returns:
            URI for the container
        """
        clean_container = self._clean_name(container_name)
        
        if namespace and (namespace.startswith('urn:') or namespace.startswith('http://')):
            return f"{namespace}#{clean_container}"
        
        return f"urn:yang:{module}#{clean_container}"
    
    def generate_typedef_uri(self, module: str, typedef_name: str, namespace: Optional[str] = None) -> str:
        """Generate URI for a YANG typedef.
        
        Args:
            module: Module name
            typedef_name: Typedef name
            namespace: Optional module namespace
            
        Returns:
            URI for the typedef
        """
        clean_typedef = self._clean_name(typedef_name)
        
        if namespace and (namespace.startswith('urn:') or namespace.startswith('http://')):
            return f"{namespace}#{clean_typedef}"
        
        return f"urn:yang:{module}#{clean_typedef}"
    
    def generate_property_uri(self, module: str, property_name: str, namespace: Optional[str] = None) -> str:
        """Generate URI for a YANG property (leaf, leaf-list).
        
        Args:
            module: Module name
            property_name: Property name
            namespace: Optional module namespace
            
        Returns:
            URI for the property
        """
        clean_property = self._clean_name(property_name)
        
        if namespace and (namespace.startswith('urn:') or namespace.startswith('http://')):
            return f"{namespace}#{clean_property}"
        
        return f"urn:yang:{module}#{clean_property}"
    
    def _clean_name(self, name: str) -> str:
        """Clean a name for use in URIs.
        
        Args:
            name: Name to clean
            
        Returns:
            Cleaned name safe for URIs
        """
        # Remove or replace characters that are problematic in URIs
        # Keep alphanumeric, hyphens, underscores, and periods
        cleaned = re.sub(r'[^\w\-\.]', '-', name)
        # Remove leading/trailing hyphens
        cleaned = cleaned.strip('-')
        # URL encode if needed
        return quote(cleaned, safe='-_.')
    
    def parse_yang_namespace(self, namespace: str) -> dict:
        """Parse a YANG namespace into components.
        
        Args:
            namespace: YANG namespace string
            
        Returns:
            Dictionary with namespace components
        """
        result = {
            'namespace': namespace,
            'type': 'unknown',
            'authority': None,
            'path': None
        }
        
        if namespace.startswith('urn:ietf:params:xml:ns:yang:'):
            result['type'] = 'ietf'
            result['authority'] = 'ietf'
            result['path'] = namespace.replace('urn:ietf:params:xml:ns:yang:', '')
        elif namespace.startswith('urn:'):
            result['type'] = 'urn'
            parts = namespace.split(':')
            if len(parts) > 1:
                result['authority'] = parts[1]
        elif namespace.startswith('http://') or namespace.startswith('https://'):
            result['type'] = 'url'
            # Extract domain as authority
            parts = namespace.replace('http://', '').replace('https://', '').split('/')
            if parts:
                result['authority'] = parts[0]
        
        return result
