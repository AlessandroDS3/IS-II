"""Protección de las rutas por sesión y rol. Lo usan las rutas de todos los módulos."""
from functools import wraps

from flask import abort, redirect, session, url_for
from sqlalchemy.exc import SQLAlchemyError

from identidad_acceso.dominio.autorizacion import Autorizacion


def crear_proteger(app, acceso):
    """Decorador que exige sesión válida, cuenta activa y el rol indicado."""
    def proteger(rol):
        def decorador(funcion):
            @wraps(funcion)
            def vista(*args, **kwargs):
                if not session.get('usuario'):
                    return redirect(url_for('login'))
                if not acceso:
                    abort(503)
                try:
                    cuenta = acceso.consultar_cuenta_activa(session['usuario'])
                except SQLAlchemyError:
                    app.logger.exception('No se pudo verificar la sesión')
                    abort(503)
                if not cuenta or cuenta['id'] != session.get('usuario_id'):
                    session.clear()
                    return redirect(url_for('login'))
                session['roles'] = cuenta['roles']
                if not Autorizacion.puede_acceder(cuenta['roles'], rol):
                    abort(403)
                return funcion(*args, **kwargs)
            return vista
        return decorador
    return proteger
