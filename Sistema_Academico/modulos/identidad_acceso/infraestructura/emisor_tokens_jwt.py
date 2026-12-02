"""Adaptador del puerto IEmisorTokens con JSON Web Tokens firmados con HS256 (PyJWT)."""
from datetime import datetime, timedelta, timezone

import jwt

EMISOR = 'sistema-academico'
ALGORITMO = 'HS256'
VIGENCIA_POR_DEFECTO = 3600


class EmisorTokensJWT:
    def __init__(self, clave, vigencia_segundos=VIGENCIA_POR_DEFECTO):
        if not clave:
            raise ValueError('Se requiere una clave para firmar los tokens.')
        self.clave = clave
        self.vigencia = vigencia_segundos

    def emitir(self, reclamos):
        ahora = datetime.now(timezone.utc)
        carga = {**reclamos, 'iss': EMISOR, 'iat': ahora, 'exp': ahora + timedelta(seconds=self.vigencia)}
        return jwt.encode(carga, self.clave, algorithm=ALGORITMO), self.vigencia

    def verificar(self, token):
        try:
            return jwt.decode(token, self.clave, algorithms=[ALGORITMO], issuer=EMISOR,
                              options={'require': ['exp', 'iat', 'sub']})
        except jwt.PyJWTError:
            return None
