# -*- coding: utf-8 -*-
import requests
from core.exceptions import AthentoseError
from custom.sp_libs.python.logging import SpLogger
from custom.ucasal2.utils import UcasalConfig


class ProgramaEstadoUcasal:
    RECHAZADO = 1
    FIRMADO = 5

class ProgramasServices:
    logger = SpLogger("athentose", "ProgramasServices")

    # TODO: cambiar a True cuando el entorno tenga certificado válido
    VERIFY_CERTIFICATE = False

    @classmethod
    def get_callback_url(cls, uuid: str) -> str:
        base = UcasalConfig.programas_bfaresponse_endpoint().rstrip("/")
        return f"{base}/{uuid}/bfaresponse"

    @classmethod
    def get_jwt(cls) -> str:
        logger = cls.logger
        logger.entry("Token URL:"+UcasalConfig.token_svc_url()+" User:"+UcasalConfig.token_svc_user()+" Password:"+UcasalConfig.token_svc_password())
        try:
            resp = requests.post(
                url=UcasalConfig.token_svc_url(),
                files={
                    "usuario": (None, UcasalConfig.token_svc_user()),
                    "clave": (None, UcasalConfig.token_svc_password()),
                },
                timeout=30,
                verify=cls.VERIFY_CERTIFICATE,
            )
        except requests.RequestException as e:
            raise AthentoseError(f"Error de conexión obteniendo JWT de programas: {e}") from e
 
        if resp.status_code != requests.codes.ok:
            raise AthentoseError(
                f"Error obteniendo JWT de programas - Status: {resp.status_code}, Body: {resp.text[:300]}"
            )
        return logger.exit(resp.text.strip())

    @classmethod
    def notify_change_state(cls, auth_token: str, uuid: str, state: int):
        logger = cls.logger
        logger.entry()

        try:
            base = UcasalConfig.programas_change_state_svc_url().rstrip("/")
            endpoint = f"{base}/{uuid}"
            data = {"estado": state}
            headers = {
                "Authorization": f"Bearer {auth_token}",
                "Content-Type": "application/json",
            }

            logger.debug("[Programas] PATCH %s con payload=%s", endpoint, data)
            resp = requests.patch(
                url=endpoint,
                json=data,
                headers=headers,
                timeout=30,
                verify=cls.VERIFY_CERTIFICATE,
            )

            body = resp.text[:500] if resp.text else "N/A"
            logger.debug("[Programas] Respuesta UCASAL (%s): %s", resp.status_code, body)
            resp.raise_for_status()
            return resp
        except Exception as e:
            logger.error(
                "[Programas] Error notificando estado %s para %s: %s",
                state,
                uuid,
                str(e),
            )
            raise AthentoseError(
                f"Error notificando estado del programa a UCASAL: {e}"
            ) from e

    @classmethod
    def update_state(cls, uuid: str, state: int, motivo: str = None):
        logger = cls.logger
        logger.entry()

        motivo = (motivo or "").strip()
        if state == ProgramaEstadoUcasal.RECHAZADO and not motivo:
            raise AthentoseError("El motivo es obligatorio para rechazar el programa (estado 1).")

        data = {"estado": state}
        if motivo:
            data["motivo"] = motivo

        endpoint = f"{UcasalConfig.programas_ucasal_estados().rstrip('/')}/{uuid}"
        headers = {
            "Authorization": f"Bearer {cls.get_jwt()}",
            "Content-Type": "application/json",
        }

        try:
            logger.debug(f"[Programas] PATCH {endpoint} payload={data}")
            resp = requests.patch(
                url=endpoint,
                json=data,
                headers=headers,
                timeout=30,
                verify=cls.VERIFY_CERTIFICATE,
            )
        except requests.RequestException as e:
            raise AthentoseError(f"Error de conexión actualizando estado {state} del programa {uuid}: {e}") from e

        body = resp.text[:500] if resp.text else "N/A"
        logger.debug(f"[Programas] Respuesta UCASAL ({resp.status_code}): {body}")

        if not resp.ok:
            raise AthentoseError(
                f"UCASAL rechazó el cambio a estado {state} del programa {uuid} - "
                f"Status: {resp.status_code}, Body: {body}"
            )
        return logger.exit(resp)

