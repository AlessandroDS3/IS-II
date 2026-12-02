"""Autenticación sin estado: emite tokens de acceso (JWT) para clientes SPA o móviles y los valida en cada petición."""
from modulos.identidad_acceso.aplicacion.puertos.i_emisor_tokens import IEmisorTokens


class TokenAccesoAppService:
    def __init__(self, cuentas, emisor: IEmisorTokens):
        """cuentas: CuentaUsuarioAppService (consultar_cuenta_activa); emisor: adaptador de tokens."""
        self.cuentas = cuentas
        self.emisor = emisor

    def emitir(self, cuenta):
        """Token para una cuenta ya autenticada: {'token', 'tipo', 'expira_en', 'usuario'}."""
        token, vigencia = self.emisor.emitir({'sub': cuenta['usuario'], 'uid': cuenta['id'],
                                              'nombre': cuenta['nombre'], 'roles': list(cuenta['roles'])})
        return {'token': token, 'tipo': 'Bearer', 'expira_en': vigencia, 'usuario': cuenta}

    def validar(self, token):
        """Reclamos si el token es auténtico y vigente, y la cuenta sigue activa con el mismo id; None en otro caso.
        Los roles se toman de la cuenta actual: un cambio de roles se aplica sin esperar a que el token venza."""
        reclamos = self.emisor.verificar(token)
        if not reclamos:
            return None
        cuenta = self.cuentas.consultar_cuenta_activa(reclamos['sub'])
        if not cuenta or cuenta['id'] != reclamos.get('uid'):
            return None
        return {**reclamos, 'roles': list(cuenta['roles'])}
