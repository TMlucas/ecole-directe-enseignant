"""Erreurs métier, sans jeton ni mot de passe dans le message."""


class EdErreur(Exception):
    """Échec explicite côté École Directe ou dans la configuration locale."""
