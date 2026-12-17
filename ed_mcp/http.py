"""Transport HTTP. Le jeton n'est jamais journalisé."""

from __future__ import annotations

from dataclasses import dataclass

from ed_mcp.client_erreur import EdErreur


@dataclass
class ReponseHttp:
    status: int
    headers: dict[str, str]
    cookies: dict[str, str]
    texte: str


def _session_curl():
    from curl_cffi import requests

    derniere: Exception | None = None
    for navigateur in ("chrome131", "chrome124", "chrome120"):
        try:
            return requests.Session(impersonate=navigateur)
        except Exception as exc:
            derniere = exc
    if derniere is not None:
        try:
            return requests.Session()
        except Exception as exc:
            raise EdErreur("Impossible d'ouvrir une session HTTP.") from exc
    raise EdErreur("Impossible d'ouvrir une session HTTP.")


class CurlTransport:
    def __init__(self) -> None:
        self.session = _session_curl()

    def installer_cookies(self, cookies: dict[str, str]) -> None:
        for nom, valeur in cookies.items():
            self.session.cookies.set(nom, valeur)

    def vider(self) -> None:
        self.session.cookies.clear()

    def get(self, url: str, headers: dict[str, str]) -> ReponseHttp:
        return self._appeler("GET", url, headers, None)

    def post(self, url: str, corps: str, headers: dict[str, str]) -> ReponseHttp:
        return self._appeler("POST", url, headers, corps)

    def post_octets(self, url: str, corps: str, headers: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
        reponse = self._reponse_curl("POST", url, headers, corps.encode("utf-8") if corps else b"")
        return reponse.status_code, {str(cle).lower(): str(valeur) for cle, valeur in reponse.headers.items()}, reponse.content or b""

    def post_fichier(self, url: str, nom: str, contenu: bytes, headers: dict[str, str]) -> ReponseHttp:
        entetes = {cle: valeur for cle, valeur in headers.items() if cle.lower() != "content-type"}
        try:
            reponse = self.session.post(url, files={"file": (nom, contenu)}, headers=entetes, timeout=60)
        except Exception as exc:
            raise EdErreur("Le serveur École Directe n'a pas répondu.") from exc
        entetes_reponse = {str(cle).lower(): str(valeur) for cle, valeur in reponse.headers.items()}
        return ReponseHttp(reponse.status_code, entetes_reponse, {}, reponse.text or "")

    def _reponse_curl(self, methode: str, url: str, headers: dict[str, str], corps: bytes | None):
        try:
            if methode == "GET":
                reponse = self.session.get(url, headers=headers, timeout=30)
            else:
                reponse = self.session.post(url, data=corps or b"", headers=headers, timeout=30)
        except Exception as exc:
            raise EdErreur("Le serveur École Directe n'a pas répondu.") from exc
        return reponse

    def _appeler(self, methode: str, url: str, headers: dict[str, str], corps: str | None) -> ReponseHttp:
        reponse = self._reponse_curl(methode, url, headers, corps.encode("utf-8") if corps else b"")
        entetes = {str(cle).lower(): str(valeur) for cle, valeur in reponse.headers.items()}
        cookies: dict[str, str] = {}
        jar = getattr(self.session, "cookies", None)
        if jar is not None:
            try:
                cookies = {str(nom): str(valeur) for nom, valeur in jar.items()}
            except Exception:
                cookies = {}
        return ReponseHttp(reponse.status_code, entetes, cookies, reponse.text or "")
