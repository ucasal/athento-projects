# -*- coding: utf-8 -*-
# Operation properties

from operations.classes.document_operation import DocumentOperation
from django.http import HttpResponse
from django.utils.translation import gettext as _
from custom.sp_libs.python.logging import SpLogger, SpFeatureLogger, NullSpFeatureLogger
from core.exceptions import AthentoseError
from file.foperations import op_send_by_email
from custom.ucasal2.utils import ProgramasStates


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

                elif(nombre_serie =='programas_turismo'):#lic en turismo
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Turismo',
                            area=area)
                elif(nombre_serie =='programas_turismo_org_eventos'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Turismo_Org_Eventos',
                            area=area)

                elif(nombre_serie =='programas_salud'): #fonoaudiologia
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud',
                            area=area)
                elif(nombre_serie =='programas_salud_bioimagenes'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud_Bioimagenes',
                            area=area)
                elif(nombre_serie =='programas_salud_psicomotricidad'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud_Psicomotricidad',
                            area=area)
                elif(nombre_serie =='programas_salud_terapia_ocupacional'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud_Terapia_Ocupacional',
                            area=area)
                elif(nombre_serie =='programas_salud_terapia_podologia'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Salud_Terapia_Podologia',
                            area=area)
                
                elif(nombre_serie =='programas_buenos_aires'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Buenos_Aires',
                            area=area)

                elif(nombre_serie =='programas_negocios'):#Direccion de RRHH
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

                elif(nombre_serie =='programas_artes_ciencias'): #diseño grafico
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Artes_Ciencias',
                            area=area)
                elif(nombre_serie =='programas_artes_ciencias_psicologia'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Artes_Ciencia_Psicologia',
                            area=area)
                elif(nombre_serie =='programas_artes_ciencias_ingles'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Artes_Ciencias_Ingles',
                            area=area)
                            
                elif(nombre_serie =='programas_ciencias_juridicas'):#abogacia
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_corredor_inmo'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_Corredor_inmo',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_criminalistica_accidentologia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_criminalistica_accidentologia',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_escribania'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_escribania',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_relaciones_internacionales'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_relaciones_internacionales',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_criminologia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_criminologia',
                            area=area)
                elif(nombre_serie =='programas_ciencias_juridicas_lic_seguridad'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Juridicas_lic_Seguridad',
                            area=area)

                elif(nombre_serie =='programas_agrarias_veterinarias'):#veterinaria
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Veterinarias',
                            area=area)
                elif(nombre_serie =='programas_agrarias_veterinarias_produccion_animal'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Veterinarias_Produccion_Animal',
                            area=area)

                elif(nombre_serie =='programas_educacion'): #profesorado de educacion primaria
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion',
                            area=area)
                elif(nombre_serie =='programas_educacion_lic_gestion_edu'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion_Lic_Gestion_Edu',
                            area=area)
                elif(nombre_serie =='programas_educacion_formacion_docente'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion_Formacion_Docente',
                            area=area)
                elif(nombre_serie =='programas_educacion_lic_gest_educativa'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Educacion_Lic_Gest_Educativa',
                            area=area)

                elif(nombre_serie =='programas_arquitextura'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Arquitextura',
                            area=area)
                elif(nombre_serie =='programas_arquitextura_gestion_energia'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Arquitextura_Gestion_Energia',
                            area=area)
                elif(nombre_serie =='programas_arquitextura_dise_industrial'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Arquitextura_Dise_Industrial',
                            area=area)
                elif(nombre_serie =='programas_arquitextura_dise_interiores'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Arquitextura_Dise_Interiores',
                            area=area)

                elif(nombre_serie =='programas_teologia_filosofia'):#Lic y Prof en filosofia
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Teologia',
                            area=area)                

                elif(nombre_serie =='programas_ingenieria'):#informatica
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria',
                            area=area)                
                elif(nombre_serie =='programas_ingenieria_seg_informatica'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_seg_informatica'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Seg_Informatica',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_civil'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Civil',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_industrial'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Industrial',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_higiene_seguridad'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Higiene_Seguridad',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_telecomunicaciones'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Telecomunicaciones',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_minera_industriales'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_Minera_Industriales',
                            area=area)
                elif(nombre_serie =='programas_ingenieria_cs_datos'):
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Ingenieria_CS_Datos',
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

                elif(nombre_serie =='programas_economia_administracion'):#lic en economia 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Lic_Economia',
                            area=area) 
                elif(nombre_serie =='programas_economia_administracion_adm_empresas'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Adm_Empresas',
                            area=area) 
                elif(nombre_serie =='programas_economia_administracion_contador'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Contador',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion_rrhh'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_RRHH',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion_rel_institucionales'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Rel_Institucionales',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion_comercializacion'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Lic_Comercializacion',
                            area=area) 
                elif(nombre_serie =='programas_economia_administracion_com_internacional'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Com_Internacional',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion_gestion_bes'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Gestion_BES',
                            area=area)
                elif(nombre_serie =='programas_economia_administracion_gestion_calidad'): 
                    op_send_by_email.run(
                            uuid,
                            notifications_template='programas_notificacion_pendiente_firma',
                            send_to_groups='Jefe_Carrera_Economia_Administracion_Gestion_Calidad',
                            area=area)                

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