# -*- coding: utf-8 -*-
# Operation properties
from operations.classes.document_operation import DocumentOperation
from core.exceptions import AthentoseError
from django.utils.translation import gettext as _
from django.http import HttpResponse
from custom.sp_libs.python.logging import SpLogger, SpFeatureLogger, NullSpFeatureLogger
from file.foperations import op_send_by_email
from custom.ucasal2.utils import ProgramasStates, UcasalConfig
from custom.ucasal2.external_services.ucasal.programas_services import ProgramasServices, ProgramaEstadoUcasal
from datetime import datetime
import time
import pytz
import requests

class RechazaPrograma3(DocumentOperation):
    version = "1.0"
    name = _("RechazaProgramas v3")
    description = _("Rechaza un programa si aún no está firmado")
    configuration_parameters = {}
    _logger: SpLogger = SpLogger("athentose", "RechazaPrograma3s")

    # Estados desde los que se puede rechazar -> area a notificar
    AREA_BY_STATE = {
        ProgramasStates.pendiente_validacion_doc: "Pendiente de Validación Docente",
        ProgramasStates.pendiente_firma_otp: "Pendiente de Firma OTP",
        ProgramasStates.pendiente_firma_jc: "Pendiente Firma Jefe de Carrera",
    }

    def execute(self, *args, **kwargs):
        flogger: SpFeatureLogger = NullSpFeatureLogger()
        logger = self._logger
        logger.entry()

        fil = self.document
        uuid = str(fil.uuid)
        flogger: SpFeatureLogger = SpFeatureLogger.getLogger(fil)
        flogger.entry("Rechazando el programa...")
        flogger.entry(f"Datos del documento: UUID {uuid}")

        try:
            # 1. Validar que el estado actual permite el rechazo (antes de mutar)
            lifecycle_state = fil.life_cycle_state.name if fil.life_cycle_state else ""
            estado_meta = fil.gfv("estado") or lifecycle_state

            if estado_meta not in self.AREA_BY_STATE:
                raise AthentoseError(
                    f"El estado actual del programas ({estado_meta or 'sin estado'}) no permite el rechazo."
                )
            area = self.AREA_BY_STATE[estado_meta]

            # 2. Obtener motivo de rechazo
            comment = str(fil.gmv("metadata.delivery.comment") or "").strip() #link publico            
            motivo_formulario = str(fil.gmv("metadata.programas_motivo_de_rechazo") or "").strip() 
            motivo = motivo_formulario or comment
            if motivo == "":
                error = "Debe ingresar un motivo de rechazo para continuar."                
                raise AthentoseError(error)

            # Notificar rechazo a UCASAL (estado 1 + motivo) antes de cambiar el estado en Athento
            ProgramasServices.update_state(
                uuid=uuid,
                state=ProgramaEstadoUcasal.RECHAZADO,
                motivo=motivo
            )
            """
            # 4. Notificar rechazo a UCASAL
            try:
                response = requests.post(
                    UcasalConfig.programas_rejection_url(),                    
                    json={"status": "4", "uuid": uuid},
                    verify=False,
                    timeout=30,
                )
                flogger.entry(f"Notificación rechazo enviada a UCASAL - Status: {response.status_code}, Response: {response.text[:200]}")
            except Exception as notif_err:
                flogger.entry(f"Error al notificar rechazo a UCASAL: {str(notif_err)}")
            """
            flogger.entry("Rechazo notificado a UCASAL (estado 1)")

            # 3. Persistir motivo y cambiar estado a RECHAZADO
            fil.set_metadata(
                "metadata.programas_motivo_de_rechazo",
                motivo,
                overwrite=True,
            )
            fil.set_metadata("estado", ProgramasStates.rechazado, overwrite=True)

            if fil.life_cycle_state:
                fil.change_life_cycle_state(ProgramasStates.rechazado, force_transition=True)

            # 5. Guardar fecha de rechazo del programa
            tz = pytz.timezone("America/Argentina/Buenos_Aires")
            date_str = datetime.now(tz=tz).strftime("%Y-%m-%d")
            fil.set_metadata("metadata.programas_fecha_rechazo", date_str, overwrite=True)

            flogger.debug("Programa rechazado exitosamente")
            flogger.debug("ultima actualizacion 2026-12")

            #delete programa
            """
            url_api = UcasalConfig.get_url_api().replace(
                "{{uuid}}", uuid
            )
            headers ={'Content-Type': 'application/x-www-form-urlencoded'}
            user = UcasalConfig.get_user()
            password = UcasalConfig.get_password()
            data = f'usuario={user}&clave={password}' 
            response = requests.delete(url=url_api, data=data, headers=headers)            
            """
            op_send_by_email.run(uuid,
                notifications_template="programas_notificacion_rechazo",
                send_to_groups='Docentes',
                area=area,
            )
            time.sleep(4)
            #envia a la papelera
            fil.removed = True
            fil.save()
            
            return logger.exit(HttpResponse("Programa rechazado exitosamente"))

        except AthentoseError as e:
            flogger.error(f"Error rechazando el programa: {e}")
            #time.sleep(5)   
            return logger.exit(
                {
                    "msg_type": "error",
                    "msg": f"Error rechazando el programa: {e}",
                },
                exc_info=True,
            )

        except Exception as e:  # noqa: BLE001
            flogger.error(f"Error inesperado rechazando el programa: {e}")
            #time.sleep(5)
            return logger.exit(
                {
                    "msg_type": "error",
                    "msg": _("Error inesperado rechazando el programa."),
                },
                exc_info=True,
            )

VERSION = RechazaPrograma3.version
NAME = RechazaPrograma3.name
DESCRIPTION = RechazaPrograma3.description
ORDER = 100
CATEGORY = ""
POSTLOAD = False
POSTCHARACT = False
POSTCLASSIF = False
POSTEXTRACTION = False
CONFIGURATION_PARAMETERS = RechazaPrograma3.configuration_parameters


def run(uuid=None, **params):
    return RechazaPrograma3(uuid, **params).run()
