# -*- coding: utf-8 -*-
# Operation properties

from operations.classes.document_operation import DocumentOperation
from django.http import HttpResponse
from django.utils.translation import gettext as _
from custom.sp_libs.python.logging import SpLogger, SpFeatureLogger, NullSpFeatureLogger
from core.exceptions import AthentoseError
from django_currentuser.middleware import get_current_user
from file.foperations import op_send_by_email
from custom.ucasal2.external_services.ucasal.ucasal_services import UcasalServices
from custom.ucasal2.utils import ProgramasStates, is_digit



class ApruebaProgramas(DocumentOperation):
    version = "1.0"
    name = _("AprobacionProgramas")
    description = _("Aprueba un programa y lo avanza de estado")
    configuration_parameters = {}
    _logger: SpLogger = SpLogger("athentose", "ApruebaProgramas")    
        

    def execute(self, *args, **kwargs):
        flogger: SpFeatureLogger = NullSpFeatureLogger()
        logger = self._logger
        logger.entry()

        fil = self.document
        uuid = str(fil.uuid)

        try:
            flogger = SpFeatureLogger.getLogger(fil)

            # Leer estado actual (lifecycle + metadato 'estado' si lo usas)
            lifecycle_state = fil.life_cycle_state.name if fil.life_cycle_state else ""
            estado_meta = fil.gfv("estado") or lifecycle_state
          
            flogger.entry(f"Response: {estado_meta} ")

            if estado_meta == ProgramasStates.pendiente_firma_jc:
                flogger.entry("El programa ya fue aprobado por el docente")
                return

            if estado_meta == ProgramasStates.pendiente_validacion_doc:              

                nuevo_estado = ProgramasStates.pendiente_firma_jc
                fil.set_metadata("estado", nuevo_estado, overwrite=True)
                if fil.life_cycle_state:
                    fil.change_life_cycle_state(nuevo_estado)

                area = ProgramasStates.pendiente_firma_jc
                nombre_serie = fil.serie.name
                if(nombre_serie =='programas_trabajo_social'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Trabajo_Social',
                            area=area  
                        )
                elif(nombre_serie =='programas_turismo'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Turismo',
                            area=area)
                elif(nombre_serie =='programas_salud'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud',
                            area=area)
                elif(nombre_serie ==''):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='DECANO',
                            area=area)
                elif(nombre_serie =='programas_buenos_aires'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Buenos_Aires',
                            area=area)
                elif(nombre_serie =='programas_negocios'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Negocios',
                            area=area)
                elif(nombre_serie =='programas_musica'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Musica',
                            area=area)
                elif(nombre_serie =='programas_vice_rectorado'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Vice_Rectorado',
                            area=area)
                elif(nombre_serie =='programas_educacion_fisica'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion_Fisica',
                            area=area)
                elif(nombre_serie =='programas_artes_ciencias'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Artes_Ciencias',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas',
                            area=area)
                elif(nombre_serie =='programas_agrarias_veterinarias'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Veterinarias',
                            area=area)
                elif(nombre_serie =='programas_educacion'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion',
                            area=area)
                elif(nombre_serie =='programas_arquitextura'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Arquitextura',
                            area=area)
                elif(nombre_serie =='programas_teologia_filosofia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Teologia',
                            area=area)
                elif(nombre_serie =='programas_ingenieria'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria',
                            area=area)
                elif(nombre_serie =='programas_vicerectorado_tecnologia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Tecnologia',
                            area=area)
                elif(nombre_serie =='programas_instituto_familia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Familia_Vida',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Adm',
                            area=area) 

                op_send_by_email.run(
                    uuid,
                    notifications_template='programas_notificacion_pendiente_firma',
                    send_to_groups='Docentes',
                    area='Docentes'
                )    

                return logger.exit(
                    {
                        "msg": f"El programa {uuid} avanzó a '{nuevo_estado}'",
                        "msg_type": "success",
                    }
                )

            # Si no se reconoce el estado, devolver error controlado
            raise AthentoseError(
                f"El estado actual del programa ({estado_meta or 'sin estado'}) no permite la aprobación."
            )

        except FileNotFoundError as e:  # noqa: F821,BLE001
            flogger.error(f"Error al procesar el archivo: {e}")
            return logger.exit(
                HttpResponse(str(e), status=404),
                exc_info=True,
            )
        except AthentoseError as e:
            flogger.error(f"Error en la operación de aprobación de programas: {e}")
            return logger.exit(
                {
                    "msg_type": "error",
                    "msg": f"Error en el proceso de aprobar el título: {e}",
                },
                exc_info=True,
            )
        except Exception as e:  # noqa: BLE001
            flogger.error(f"Error inesperado al aprobar el programa: {e}")
            return logger.exit(
                HttpResponse(str(e), status=500),
                exc_info=True,
            )


VERSION = ApruebaProgramas.version
NAME = ApruebaProgramas.name
DESCRIPTION = ApruebaProgramas.description
ORDER = 100
CATEGORY = ""
POSTLOAD = False
POSTCHARACT = False
POSTCLASSIF = False
POSTEXTRACTION = False
CONFIGURATION_PARAMETERS = ApruebaProgramas.configuration_parameters


def run(uuid=None, **params):
    return ApruebaProgramas(uuid, **params).run()