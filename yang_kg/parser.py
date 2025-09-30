"""Parser module for extracting data from YANG models using pyang."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from pyang import context, repository, statements

logger = logging.getLogger(__name__)


@dataclass
class Identity:
    """Represents a YANG identity statement."""
    
    name: str
    base: Optional[str] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    module: Optional[str] = None
    
    def __str__(self) -> str:
        base_str = f" (base: {self.base})" if self.base else ""
        return f"Identity: {self.name}{base_str}"


@dataclass
class Augmentation:
    """Represents a YANG augment statement."""
    
    target_path: str
    source_module: str
    description: Optional[str] = None
    
    def __str__(self) -> str:
        return f"Augment: {self.target_path} from {self.source_module}"


@dataclass
class Import:
    """Represents a YANG import statement."""
    
    module: str
    prefix: str
    revision: Optional[str] = None
    
    def __str__(self) -> str:
        rev_str = f"@{self.revision}" if self.revision else ""
        return f"{self.module}{rev_str} (prefix: {self.prefix})"


@dataclass
class YANGModel:
    """Represents a parsed YANG model with extracted metadata."""
    
    name: str
    namespace: str
    prefix: str
    revision: Optional[str] = None
    description: Optional[str] = None
    organization: Optional[str] = None
    contact: Optional[str] = None
    identities: List[Identity] = field(default_factory=list)
    imports: List[Import] = field(default_factory=list)
    includes: List[str] = field(default_factory=list)
    augmentations: List[Augmentation] = field(default_factory=list)
    structure: Dict[str, Any] = field(default_factory=dict)
    file_path: Optional[Path] = None
    
    def __str__(self) -> str:
        rev_str = f"@{self.revision}" if self.revision else ""
        return f"YANGModel: {self.name}{rev_str}"


class YANGParser:
    """Parser for YANG models using pyang library."""
    
    def __init__(self, yang_path: Optional[List[str]] = None) -> None:
        """Initialize the YANG parser.
        
        Args:
            yang_path: List of directories to search for YANG modules
        """
        self.yang_path = yang_path or []
        self.repos = repository.FileRepository(path=":".join(self.yang_path)) if self.yang_path else repository.FileRepository()
        logger.info(f"Initialized YANGParser with search path: {self.yang_path}")
    
    def parse_file(self, yang_file: Path) -> Optional[YANGModel]:
        """Parse a YANG file and extract its structure.
        
        Args:
            yang_file: Path to the YANG file to parse
            
        Returns:
            YANGModel object with extracted data, or None if parsing fails
        """
        if not yang_file.exists():
            logger.error(f"YANG file does not exist: {yang_file}")
            return None
        
        logger.info(f"Parsing YANG file: {yang_file}")
        
        try:
            # Create pyang context
            ctx = context.Context(self.repos)

            # Add the directory of the YANG file to the search path
            yang_dir = str(yang_file.parent)
            if yang_dir not in ctx.repository.dirs:
                ctx.repository.dirs.append(yang_dir)
            
            # Parse the module
            with open(yang_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            module = ctx.add_module(str(yang_file), text)
            
            if module is None:
                logger.error(f"Failed to parse YANG module: {yang_file}")
                for err_pos, err_tag, err_args in ctx.errors:
                    logger.error(f"  {err_pos}: {err_tag}: {err_args}")
                return None
            
            # Validate the module
            ctx.validate()
            
            # Extract data from the parsed module
            yang_model = self._extract_model_data(module, yang_file)
            
            logger.info(f"Successfully parsed: {yang_model}")
            return yang_model
            
        except Exception as e:
            logger.error(f"Error parsing YANG file {yang_file}: {e}", exc_info=True)
            return None
    
    def _extract_model_data(self, module: statements.Statement, file_path: Path) -> YANGModel:
        """Extract data from a parsed pyang module.
        
        Args:
            module: Parsed pyang module statement
            file_path: Path to the YANG file
            
        Returns:
            YANGModel with extracted data
        """
        # Extract basic module info
        name = module.arg
        namespace = self._get_child_arg(module, 'namespace') or ""
        prefix = self._get_child_arg(module, 'prefix') or ""
        
        # Get latest revision
        revision = None
        revision_stmts = module.search('revision')
        if revision_stmts:
            # Revisions are sorted in descending order by pyang
            revision = revision_stmts[0].arg
        
        # Extract description, organization, contact
        description = self._get_child_arg(module, 'description')
        organization = self._get_child_arg(module, 'organization')
        contact = self._get_child_arg(module, 'contact')
        
        # Extract identities
        identities = self._extract_identities(module)
        
        # Extract imports
        imports = self._extract_imports(module)
        
        # Extract includes
        includes = self._extract_includes(module)
        
        # Extract augmentations
        augmentations = self._extract_augmentations(module)
        
        # Extract structure
        structure = self._extract_structure(module)
        
        return YANGModel(
            name=name,
            namespace=namespace,
            prefix=prefix,
            revision=revision,
            description=description,
            organization=organization,
            contact=contact,
            identities=identities,
            imports=imports,
            includes=includes,
            augmentations=augmentations,
            structure=structure,
            file_path=file_path
        )
    
    def _get_child_arg(self, stmt: statements.Statement, keyword: str) -> Optional[str]:
        """Get the argument of a child statement by keyword.
        
        Args:
            stmt: Parent statement
            keyword: Keyword to search for
            
        Returns:
            Argument string or None
        """
        child = stmt.search_one(keyword)
        return child.arg if child else None
    
    def _extract_identities(self, module: statements.Statement) -> List[Identity]:
        """Extract identity statements from a module.
        
        Args:
            module: Parsed module statement
            
        Returns:
            List of Identity objects
        """
        identities: List[Identity] = []
        
        for identity_stmt in module.search('identity'):
            name = identity_stmt.arg
            
            # Get base identity if present
            base = None
            base_stmt = identity_stmt.search_one('base')
            if base_stmt:
                base = base_stmt.arg
            
            # Get description
            description = self._get_child_arg(identity_stmt, 'description')
            
            # Get reference
            reference = self._get_child_arg(identity_stmt, 'reference')
            
            identity = Identity(
                name=name,
                base=base,
                description=description,
                reference=reference,
                module=module.arg
            )
            identities.append(identity)
            logger.debug(f"Extracted identity: {identity}")
        
        return identities
    
    def _extract_imports(self, module: statements.Statement) -> List[Import]:
        """Extract import statements from a module.
        
        Args:
            module: Parsed module statement
            
        Returns:
            List of Import objects
        """
        imports: List[Import] = []
        
        for import_stmt in module.search('import'):
            module_name = import_stmt.arg
            prefix = self._get_child_arg(import_stmt, 'prefix') or ""
            revision = self._get_child_arg(import_stmt, 'revision-date')
            
            import_obj = Import(
                module=module_name,
                prefix=prefix,
                revision=revision
            )
            imports.append(import_obj)
            logger.debug(f"Extracted import: {import_obj}")
        
        return imports
    
    def _extract_includes(self, module: statements.Statement) -> List[str]:
        """Extract include statements from a module.
        
        Args:
            module: Parsed module statement
            
        Returns:
            List of included submodule names
        """
        includes: List[str] = []
        
        for include_stmt in module.search('include'):
            includes.append(include_stmt.arg)
            logger.debug(f"Extracted include: {include_stmt.arg}")
        
        return includes
    
    def _extract_augmentations(self, module: statements.Statement) -> List[Augmentation]:
        """Extract augment statements from a module.
        
        Args:
            module: Parsed module statement
            
        Returns:
            List of Augmentation objects
        """
        augmentations: List[Augmentation] = []
        
        for augment_stmt in module.search('augment'):
            target_path = augment_stmt.arg
            description = self._get_child_arg(augment_stmt, 'description')
            
            augmentation = Augmentation(
                target_path=target_path,
                source_module=module.arg,
                description=description
            )
            augmentations.append(augmentation)
            logger.debug(f"Extracted augmentation: {augmentation}")
        
        return augmentations
    
    def _extract_structure(self, module: statements.Statement) -> Dict[str, Any]:
        """Extract structural elements from a module.
        
        Args:
            module: Parsed module statement
            
        Returns:
            Dictionary with structure information
        """
        structure: Dict[str, Any] = {
            'containers': [],
            'lists': [],
            'leafs': [],
            'leaf-lists': [],
            'typedefs': [],
            'groupings': [],
            'rpcs': [],
            'notifications': []
        }
        
        # Extract top-level containers
        for container_stmt in module.search('container'):
            structure['containers'].append(self._extract_node_info(container_stmt))
        
        # Extract top-level lists
        for list_stmt in module.search('list'):
            structure['lists'].append(self._extract_node_info(list_stmt))
        
        # Extract top-level leafs
        for leaf_stmt in module.search('leaf'):
            structure['leafs'].append(self._extract_node_info(leaf_stmt))
        
        # Extract leaf-lists
        for leaf_list_stmt in module.search('leaf-list'):
            structure['leaf-lists'].append(self._extract_node_info(leaf_list_stmt))
        
        # Extract typedefs
        for typedef_stmt in module.search('typedef'):
            structure['typedefs'].append({
                'name': typedef_stmt.arg,
                'type': self._get_child_arg(typedef_stmt, 'type'),
                'description': self._get_child_arg(typedef_stmt, 'description')
            })
        
        # Extract groupings
        for grouping_stmt in module.search('grouping'):
            structure['groupings'].append(grouping_stmt.arg)
        
        # Extract RPCs
        for rpc_stmt in module.search('rpc'):
            structure['rpcs'].append({
                'name': rpc_stmt.arg,
                'description': self._get_child_arg(rpc_stmt, 'description')
            })
        
        # Extract notifications
        for notif_stmt in module.search('notification'):
            structure['notifications'].append({
                'name': notif_stmt.arg,
                'description': self._get_child_arg(notif_stmt, 'description')
            })
        
        return structure
    
    def _extract_node_info(self, stmt: statements.Statement) -> Dict[str, Any]:
        """Extract information from a data node statement.
        
        Args:
            stmt: Data node statement
            
        Returns:
            Dictionary with node information
        """
        node_info: Dict[str, Any] = {
            'name': stmt.arg,
            'keyword': stmt.keyword,
            'description': self._get_child_arg(stmt, 'description'),
            'config': self._get_child_arg(stmt, 'config'),
            'mandatory': self._get_child_arg(stmt, 'mandatory')
        }
        
        # Add type information for leafs
        if stmt.keyword in ('leaf', 'leaf-list'):
            type_stmt = stmt.search_one('type')
            if type_stmt:
                node_info['type'] = type_stmt.arg
        
        # Add key information for lists
        if stmt.keyword == 'list':
            key = self._get_child_arg(stmt, 'key')
            if key:
                node_info['key'] = key
        
        return node_info
    
    def extract_identities(self, model: YANGModel) -> List[Identity]:
        """Extract identities from a parsed model (convenience method).
        
        Args:
            model: Parsed YANG model
            
        Returns:
            List of Identity objects
        """
        return model.identities
    
    def extract_structure(self, model: YANGModel) -> Dict[str, Any]:
        """Extract structure from a parsed model (convenience method).
        
        Args:
            model: Parsed YANG model
            
        Returns:
            Dictionary with structure information
        """
        return model.structure
    
    def extract_dependencies(self, model: YANGModel) -> Dict[str, Any]:
        """Extract dependencies from a parsed model.
        
        Args:
            model: Parsed YANG model
            
        Returns:
            Dictionary with dependency information
        """
        return {
            'imports': [str(imp) for imp in model.imports],
            'includes': model.includes,
            'augmentations': [str(aug) for aug in model.augmentations]
        }
