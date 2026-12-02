"""Puerto para emitir y verificar tokens de acceso sin estado (JWT u otro formato)."""
from typing import Protocol


class IEmisorTokens(Protocol):
    def emitir(self, reclamos: dict) -> tuple[str, int]:
        """Firma los reclamos y devuelve (token, segundos de vigencia)."""

    def verificar(self, token: str) -> dict | None:
        """Devuelve los reclamos si el token es auténtico y vigente; None en otro caso."""
