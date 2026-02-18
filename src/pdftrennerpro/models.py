# models.py
from dataclasses import dataclass, field
from typing import List, Tuple, Dict

@dataclass
class Anchor:
    """Repräsentiert ein Anker-Wort und seine relative Position (x, y)."""
    word: str
    position: Tuple[float, float]

@dataclass
class PageRequirement:
    """Anforderungen für eine einzelne Seite eines Dokumenttyps."""
    page_nr: int
    anchors: List[Anchor] = field(default_factory=list)

@dataclass
class VariableDefinition:
    """
    Definiert Extraktionsregeln für Variablen.
    'name': Der Platzhalter im Dokumentnamen (z.B. IDkind).
    'var_type': 'global' (einmalig pro Stapel) oder 'local' (pro Dokument).
    'find_in_document': Falls gesetzt, wird nur in diesem Dokumenttyp gesucht.
    'pattern': Regex-Muster zur Extraktion.
    """
    internal_id: str  # z.B. "var1"
    name: str
    var_type: str
    pattern: str
    find_in_document: str = ""

@dataclass
class DocumentTemplate:
    """Repräsentiert einen Dokumenttyp aus 'dokument_typen'."""
    name: str
    description: str
    pages: List[PageRequirement] = field(default_factory=list)

@dataclass
class RecognitionConfig:
    """Die komplette Konfiguration aus der mapping.json."""
    variables: Dict[str, VariableDefinition] = field(default_factory=dict)
    templates: List[DocumentTemplate] = field(default_factory=list)