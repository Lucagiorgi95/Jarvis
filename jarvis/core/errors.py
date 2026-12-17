"""Gerarchia degli errori di Jarvis (CONTRACTS.md §7).

I moduli non lasciano uscire eccezioni di librerie terze: le convertono in questi tipi.
"""

from __future__ import annotations


class JarvisError(Exception):
    """Base di tutti gli errori di Jarvis."""


class ConfigError(JarvisError):
    """Configurazione non valida; `key` è il percorso puntato (es. `voice.vad.silence_ms`)."""

    def __init__(self, message: str, *, key: str | None = None) -> None:
        super().__init__(message)
        self.key = key


class ExternalServiceError(JarvisError):
    """Un servizio esterno (server LLM, Home Assistant…) ha fallito."""

    def __init__(self, message: str, *, service: str, recoverable: bool = True) -> None:
        super().__init__(message)
        self.service = service
        self.recoverable = recoverable


class PermissionDenied(JarvisError):
    """Il Permission Gate ha negato l'esecuzione di uno strumento."""


class ToolTimeout(JarvisError):
    """Uno strumento non ha risposto entro il suo `timeout_s`."""


class ContractViolation(JarvisError):
    """Un modulo ha ricevuto o prodotto dati che violano un contratto."""
