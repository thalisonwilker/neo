"""Utilitário de grafos: detecção de ciclos para dependências."""


def reaches(start, target, neighbors):
    """True se `target` é alcançável a partir de `start` seguindo `neighbors` (dict id -> iterável de ids)."""
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node == target:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(neighbors.get(node, ()))
    return False
