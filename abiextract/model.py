# Dataclass models for canonical ABI items and extracted digests.

from dataclasses import dataclass

from .keccak import keccak256


class AbiExtractError(ValueError):
    ...


@dataclass(frozen=True)
class AbiItem:
    kind: str
    name: str
    signature: str
    digest: str
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class Extraction:
    selectors: tuple[AbiItem, ...]
    topics: tuple[AbiItem, ...]


def canonical_type(param):
    if not isinstance(param, dict):
        raise AbiExtractError('ABI input must be an object')
    type_name = param.get('type')
    if not isinstance(type_name, str) or not type_name:
        raise AbiExtractError('ABI input is missing a type')
    if type_name.startswith('tuple'):
        components = param.get('components')
        if not isinstance(components, list):
            raise AbiExtractError('tuple input is missing components')
        inner = ','.join(canonical_type(component) for component in components)
        return f'({inner}){type_name[5:]}'
    return type_name


def _signature(name, inputs):
    return f"{name}({','.join(canonical_type(item) for item in inputs)})"


def _digest(kind, signature):
    digest = keccak256(signature.encode('utf-8')).hex()
    return '0x' + (digest[:8] if kind == 'function' else digest)


def _build_item(kind, entry):
    name = entry.get('name')
    inputs = entry.get('inputs', [])
    if not isinstance(name, str) or not name:
        raise AbiExtractError(f'{kind} entry is missing a name')
    if not isinstance(inputs, list):
        raise AbiExtractError(f'{kind} inputs must be a list')
    signature = _signature(name, inputs)
    types = tuple(canonical_type(item) for item in inputs)
    return AbiItem(kind, name, signature, _digest(kind, signature), types)


def extract_abi(abi):
    if not isinstance(abi, list):
        raise AbiExtractError('ABI document must be a JSON array')
    selectors = []
    topics = []
    for entry in abi:
        if not isinstance(entry, dict):
            raise AbiExtractError('ABI entries must be objects')
        kind = entry.get('type')
        if kind == 'function':
            selectors.append(_build_item(kind, entry))
        elif kind == 'event':
            topics.append(_build_item(kind, entry))
    return Extraction(tuple(selectors), tuple(topics))
