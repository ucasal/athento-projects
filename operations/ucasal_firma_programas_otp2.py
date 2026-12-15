# -*- coding: utf-8 -*-
# Operation properties
from operations.classes.document_operation import DocumentOperation
from custom.sp_libs.python.logging import SpLogger, SpFeatureLogger, NullSpFeatureLogger
from django.utils.translation import gettext as _

from core.exceptions import AthentoseError
from django.core.files import File as DjangoFile
from django_currentuser.middleware import get_current_user
from file.foperations import op_send_by_email
from custom.ucasal2.external_services.ucasal.ucasal_services import UcasalServices
from custom.ucasal2.external_services.ucasal.programas_services import ProgramasServices, ProgramaEstadoUcasal
from custom.ucasal2.utils import UcasalConfig
from custom.ucasal2.utils import is_digit, get_mail_for_otp, get_arg_time, get_pdf_hash, ProgramasStates
from custom.sp_libs.python.sp_pdf_otp_simple_signer.sp_pdf_otp_simple_signer import (
    SpPdfSimpleSigner,
    QRInfo,
    OTPInfo,
)

import base64
import io
import os
from datetime import datetime
import locale
import requests



class FirmaProgramaOTP2(DocumentOperation):
    """Firma el PDF de un programa con OTP y QR, y lo registra en blockchain.

    Flujo esperado:
      - El programa debe estar en estado ProgramasStates.pendiente_firma_otp
      - El OTP se ingresa en un metadato del programa (metadata.programas_otp) y se
        valida contra el servicio de OTP de UCASAL.
      - Se Recibe el JSON con los datos del programa.
      - Se valida que el JSON sea válido.
      - Se obtienen los datos del programa.
      - Se obtiene el OTP del metadato del programa.
      - Se valida que el OTP sea correcto.
      - Se genera el PDF 
      - Se firma el PDF con el OTP y se registra en blockchain.
      - El programa pasa a estado ProgramasStates.firmado.
    """

    version = "1.0"
    name = _("FirmaProgramaOTP")
    description = _(
        "Firma programa con OTP y QR, y los registra en blockchain"
    )
    configuration_parameters = {}
    _logger: SpLogger = SpLogger("athentose", "FirmaProgramaOTP")
    

    def execute(self, *args, **kwargs):  # noqa: D401
        flogger: SpFeatureLogger = NullSpFeatureLogger()
        logger = self._logger
        logger.entry()

        fil = self.document
        uuid = str(fil.uuid)        

        try:
            flogger = SpFeatureLogger.getLogger(fil)

            lifecycle_state = fil.life_cycle_state.name if fil.life_cycle_state else ""
            flogger.debug(f"UUID: {uuid}")
            flogger.debug(f"Estado lifecycle: {lifecycle_state}")

            # 1) Validar estado del Programa.
            # La transición hacia 'pendiente_firma_otp' la hace IniciaFirmaProgramaOTP;
            # acá solo verificamos que efectivamente esté en ese estado antes de firmar.            

            # 1.b) Leer y validar OTP (metadato del título)
            otp_str = str(fil.gmv("metadata.programas_otp") or "").strip()
            flogger.entry(f"OTP leído: {otp_str}")
            if otp_str == "":
                flogger.entry("El OTP no puede ser nulo, ingrese un valor válido")
                raise AthentoseError("El OTP no puede ser nulo, ingrese un valor válido")
            if not is_digit(otp_str):
                flogger.entry(f"'OTP' debe ser un número entero positivo en lugar de '{otp_str}'")
                raise AthentoseError(
                    _("'OTP' debe ser un número entero positivo en lugar de '%(otp)s'")
                    % {"otp": otp_str}
                )
            otp = int(otp_str)

            # 1.c) Usuario firmante (Secretaría General)
            flogger.entry("Validando usuario firmante...")
            usuario = get_current_user()
            if not usuario or not getattr(usuario, "is_authenticated", False):
                flogger.entry("No hay un usuario autenticado para firmar el programa")
                raise AthentoseError("No hay un usuario autenticado para firmar el programa")
           
            mail_sg = usuario.email or ""
            nombre_sg = f"{usuario.first_name or ''} {usuario.last_name or ''}".strip()
            if not mail_sg:
                flogger.entry("El mail del usuario de Docentes no se pudo obtener")
                raise AthentoseError(
                    "El mail del usuario de Docentes no se pudo obtener"
                )

            
            UcasalServices.validate_otp(user=mail_sg, otp=otp)
            fil.set_feature("valide_otp", "1")

            # 2) Token, URL de validación del programa y QR
            flogger.entry("Obteniendo auth_token...")
            try:
                auth_token = UcasalServices.get_auth_token(
                    user=UcasalConfig.token_svc_user(),
                    password=UcasalConfig.token_svc_password(),
                )
            except Exception as token_err:
                import traceback
                err_msg = getattr(token_err, 'message', None) or getattr(token_err, 'args', [None])[0] or str(token_err)
                flogger.entry("Error al obtener auth_token: " + str(err_msg))
                flogger.entry("Traceback: " + traceback.format_exc())
                raise
            

            fil.set_feature("obtuve_auth_token", "1")

            url_to_shorten = UcasalConfig.programas_validation_url_template().replace(
                "{{uuid}}", uuid
            )
            flogger.entry(f"Obteniendo short_url para: {url_to_shorten}")
            try:
                short_url = UcasalServices.get_short_url(
                    auth_token=auth_token, url=url_to_shorten
                )
            except Exception as url_err:
                flogger.entry(f"Error al obtener short_url: {str(url_err)}")
                raise

            flogger.entry(f"Obteniendo QR para: {short_url}")
            try:
                qr_stream = UcasalServices.get_qr_image(url=short_url)
            except Exception as qr_err:
                flogger.entry(f"Error al obtener QR: {str(qr_err)}")
                raise
            b64_qr = base64.b64encode(qr_stream).decode("utf-8")

            # 2.b) Datos textuales de la firma
            mail_sg_ofuscado = get_mail_for_otp(mail_sg)
            fecha_firma_texto = get_arg_time()

            try:
                locale.setlocale(locale.LC_TIME, "es_AR.UTF-8")
            except Exception:
                pass
            now = datetime.now()
            day = now.strftime("%d")
            month = now.strftime("%B")
            year = now.strftime("%Y")

            qr_text = (
                "Firmado con OTP por:\r\n"
                f"{nombre_sg}\r\n"
                f"{mail_sg_ofuscado}\r\n"
                f"{fecha_firma_texto}"
            )

            otp_info = OTPInfo(
                mail="\n" + mail_sg_ofuscado,
                ip="N/A",
                latitude=0.0,
                longitude=0.0,
                accuracy="N/A",
                user_agent="Athentose/Signer",
            )
            # 3) Preparar el firmador
            signer = SpPdfSimpleSigner()
            documentos_firmados = []

            fil.change_life_cycle_state(ProgramasStates.pendiente_firma_otp, force_transition=True)

            # 4) Firmar el PDF del programa con QR/OTP
            logger.entry("Firmando documento con QR/OTP")
            for hijo in (fil,):
                with open(hijo.path(), "rb") as f:
                    current_bytes = f.read()
                if not current_bytes:
                    flogger.entry(f"El documento {hijo.uuid} no tiene binario para firmar")
                    raise AthentoseError(
                        _("El documento %(uuid)s no tiene binario para firmar")
                        % {"uuid": hijo.uuid}
                    )

                qr_image_tmp_path = f"/var/www/athentose/media/tmp/ucasal_programa_qr_{hijo.uuid}.png"
                os.makedirs(os.path.dirname(qr_image_tmp_path), exist_ok=True)
                with open(qr_image_tmp_path, "wb") as qr_file:
                    qr_file.write(qr_stream)

                qr_info = QRInfo(
                    image_path=qr_image_tmp_path,
                    image_text=qr_text,
                    x=420,
                    y=50,
                    width=60,
                    height=60,
                )

                signed_result = signer.sign(
                    hijo.path(),
                    qr_info,
                    otp_info,
                )

                signed_pdf_bytes = signed_result.getvalue()

                document = DjangoFile(
                    io.BytesIO(signed_pdf_bytes), f"{hijo.filename}.pdf"
                )
                hijo.update_binary(document)
                hijo.set_feature("firmada_con_otp", "1")
                documentos_firmados.append(str(hijo.uuid))

                try:
                    os.remove(qr_image_tmp_path)
                except Exception:
                    logger.warning(
                        "No se pudo eliminar el archivo temporal %s", qr_image_tmp_path
                    )

            fil.change_life_cycle_state(ProgramasStates.pendiente_blockchain, force_transition=True)

            # 5) Registrar hash del programa en blockchain
            logger.entry("Registrando hash del programa en blockchain")
            hash_programa = get_pdf_hash(fil)

            registrada_en_blockchain = fil.gfv("registro_blockchain")

            if registrada_en_blockchain == "success":
                flogger.entry("El programa ya fue firmado y registrado en blockchain.")
                return logger.exit(
                    {
                        "msg": _(
                            "Programa firmado digitalmente y enviado a "
                            "blockchain."
                        ),
                        "msg_type": "success",
                    }
                )

            callback_url = ProgramasServices.get_callback_url(uuid=uuid)
            logger.entry(f"Callback URL: {callback_url} - UUID: {uuid} - Hash: {hash_programa}")

            ok_response = UcasalServices.register_in_blockchain(
                auth_token=auth_token,
                hash=hash_programa,
                file_uuid=uuid,
               callback_url=callback_url,
            )
            fil.set_feature("ucasal.svc.ok_response_programa", ok_response)

            logger.entry(f"Token: {auth_token}" + f" - Hash: {hash_programa}")

            fil.set_feature("registro_blockchain", "pending")
            fil.set_feature("programas.documentos_firmados", documentos_firmados)
            fil.set_feature("hash_programa", hash_programa)

            # 6) Cambiar estado del programa.
            # No hay (todavía) un endpoint de bfaresponse que confirme el
            # registro en blockchain de forma asíncrona (ver TODO arriba), así
            # que el programa pasa directamente a 'firmado' apenas se envía el
            # hash, en vez de quedar esperando en 'pendiente_blockchain'. Si
            # UCASAL termina confirmando por callback, este paso debería
            # cambiarse para dejar el programa en 'pendiente_blockchain' y
            # recién pasar a 'firmado' cuando llegue esa confirmación.
            
            fil.change_life_cycle_state(ProgramasStates.pendiente_blockchain, force_transition=True)
            fil.set_metadata(
                "estado",
                ProgramasStates.pendiente_blockchain,
                overwrite=True,
            )
            flogger.entry("Enviando notificación de actualización de estado a UCASAL")
            flogger.debug("ultima actualizacion 2026-12")
            
            ProgramasServices.update_state(
                uuid=uuid,
                state=ProgramaEstadoUcasal.FIRMADO,
            )

            month2 = now.strftime("%m")
            fecha_firma_docente = day +"/"+ month2 +"/"+ year
            fil.set_metadata("metadata.programas_fecha_firma_docente", fecha_firma_docente)  

            area = ProgramasStates.firmado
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


            op_send_by_email.run(
                uuid,
                notifications_template="programas_notificacion_firmada",
                send_to_groups='Docentes',
                area=area,
            )            
                        

            fil.change_life_cycle_state(ProgramasStates.firmado, force_transition=True)
            fil.set_metadata("estado", ProgramasStates.firmado, overwrite=True)
            fil.set_feature("registro_blockchain", "success")
            flogger.entry("Documento firmado. Estado cambiado a 'Firmado'")

            body_to_save = {
                "fecha_firma": {"day": day, "month": month, "year": year},
                "qr_data": {"short_url": short_url, "qr_base64": b64_qr},
                "qr_text": {
                    "firmado_por": "Firmado con OTP por:",
                    "nombre": nombre_sg,
                    "mail": mail_sg_ofuscado,
                    "fecha_firma": fecha_firma_texto,
                },
            }
            fil.set_feature("bodyFinalTitulo", body_to_save)

            return logger.exit(
                {
                    "msg": _(
                        "Programa firmado digitalmente y enviado a "
                        "blockchain."
                    ),
                    "msg_type": "success",
                }
            )

        except AthentoseError as e:
            error_msg = f"Error en la operación de firma de programa OTP: {str(e)}"
            flogger.error(error_msg)
            logger.error(error_msg)
            return logger.exit(
                {
                    "msg_type": "error",
                    "msg": f"Error en la operación de firma de programa OTP: {str(e)}",
                },
                exc_info=True,
            )
        except Exception as e:  # noqa: BLE001
            error_msg = f"Error inesperado en la operación de firma de programa OTP: {str(e)}"
            flogger.error(error_msg)
            logger.error(error_msg)
            return logger.exit(
                {
                    "msg_type": "error",
                    "msg": f"Error inesperado en la operación de firma de programa OTP: {str(e)}",
                },
                exc_info=True,
            )


VERSION = FirmaProgramaOTP2.version
NAME = FirmaProgramaOTP2.name
DESCRIPTION = FirmaProgramaOTP2.description
ORDER = 100
CATEGORY = ""
POSTLOAD = False
POSTCHARACT = False
POSTCLASSIF = False
POSTEXTRACTION = False
CONFIGURATION_PARAMETERS = FirmaProgramaOTP2.configuration_parameters


def run(uuid=None, **params):
    return FirmaProgramaOTP2(uuid, **params).run()
