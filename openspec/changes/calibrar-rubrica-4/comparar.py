"""Solo staging sintético. Usa proveedores reales y revierte los perfiles de prueba."""
import os
if os.environ.get("RAMPER_SYNTHETIC_STAGING") != "1":
    raise RuntimeError("Ejecutar únicamente con RAMPER_SYNTHETIC_STAGING=1 en staging sintético.")
from matching.models import AIHTTPCall,VacancyAnalysis,MatchingConfig
from matching.services import get_active_matching_config, rubric_prompt
from matching.tasks import _vacancy_facts
from matching.schemas import save_validated_analysis,save_provisional_analysis
from matching.client import request_model_analysis
from matching.evidence import select_evidence_for_vacancy
from django.contrib.auth import get_user_model
from django.db import transaction
from jobs.models import Vacancy
from profiles.models import Profile, ProfileRevision
from uuid import uuid4
import time
cfg=get_active_matching_config()
print("CONFIG",cfg.pk,cfg.rubric_version,cfg.prompt_version,flush=True)
log=["Director de logística","Gerente de transporte","Docente de logística"]
tech=["Ingeniero de software","Arquitecto de software"]
f1=["Director nacional de logística durante diez años. Dirigí treinta personas, aprobé presupuestos y asigné turnos.","Gestioné inventarios, última milla y proveedores de transporte. Domino WMS y Excel.","Magíster en Logística.","Inglés B1. No puedo trabajar de noche."]
f2=["Ingeniero de software sénior durante ocho años en desarrollo web y arquitectura.","Desarrollé aplicaciones con Java, Angular y Python. Diseñé microservicios con Docker y Azure.","Título profesional en Ingeniería de Sistemas.","Inglés B2."]
lead="Dirigir un equipo de logística, asignar turnos, aprobar presupuestos y coordinar proveedores de transporte de última milla."
aux="Registrar inventarios, preparar pedidos y entregar mercancías de la bodega siguiendo instrucciones del supervisor."
dev="Desarrollar aplicaciones web con Java y Angular, diseñar microservicios y realizar pruebas de software con el equipo."
cases=[
("mando","Director de logística",lead,"Se requiere experiencia de cinco años en transporte y WMS.",log,f1),
("auxiliar","Auxiliar logístico",aux,"Se requiere experiencia en inventarios.",log,f1),
("aceptado","Auxiliar logístico",aux,"Se requiere experiencia en inventarios.",log+["Auxiliar logístico"],f1),
("practica","Practicante de sistemas","Apoyar al equipo de desarrollo en pruebas y registrar incidencias durante la práctica universitaria.","Se requiere estar en etapa de práctica.",tech,f2),
("java","Desarrollador Java y Angular",dev,"Tres años de experiencia en desarrollo de software.",tech,f2),
("posgrado","Ingeniero de software",dev,"Educación mínima: Posgrado en arquitectura de software.",tech,f2),
("call","Líder de call center","Supervisar agentes de televentas y gestionar quejas telefónicas, monitorear conversaciones de clientes.","Dos años de experiencia en call center.",log,f1),
("soc","Líder SOC","Supervisar analistas de ciberseguridad y gestionar incidentes de seguridad informática con herramientas SIEM.","Se exige experiencia en ciberseguridad.",log,f1),
("ingles","Gerente de transporte",lead,"Inglés C1 obligatorio.",log,f1),
("noche","Director de logística",lead,"Turno nocturno obligatorio.",log,f1),
("parcial","Supervisor de inventario","Supervisar inventarios de bodega y registrar pedidos, organizar al personal y verificar entregas pendientes.","Conocimiento de WMS y SAP.",log,f1),
("ruido","Director de logística","","Gracias por ayudarnos a mejorar Computrabajo. Media salarial /mes. "*5,log,f1),
("sin_tareas","Gerente de transporte","","Se requieren cinco años de experiencia en transporte nacional y manejo de proveedores de logística.",log,f1)]
def test(case):
 name,title,duties,req,goals,lines=case
 facts=[dict(id=f"f{i}",source_excerpt=t,statement=t,category=c) for i,(t,c) in enumerate(zip(lines,["experience","experience","education","skill"]))]
 v=Vacancy(source="computrabajo_co",title=title,original_url="https://example.invalid/"+uuid4().hex,raw_data={"details_fetch":{"status":"confirmed"},"details":{"responsibilities":duties,"requirements":req}})
 d=_vacancy_facts(v)
 vac=dict(d["facts"],quality=d["quality"],source=v.source)
 result=None
 calls=[]
 if d["quality"]["essential_content_sufficient"]:
  result=request_model_analysis(profile_evidence=select_evidence_for_vacancy(facts,vac,goals),search_phrases=goals,locations=[],remote_ok=False,vacancy=vac,prompt=cfg.analysis_prompt+"\n\n"+rubric_prompt(cfg.rubric_version),parameters=cfg.parameters,rubric_version=cfg.rubric_version,check_level=True)
  op=AIHTTPCall.objects.get(pk=result.http_call_id).operation_id
  calls=[(m.split("/")[0],e,f,t1,t2) for m,e,f,t1,t2 in AIHTTPCall.objects.filter(operation_id=op).order_by("pk").values_list("requested_model","error_category","finish_reason","input_tokens","output_tokens")]
 with transaction.atomic():
  u=get_user_model().objects.create_user("synthetic-"+uuid4().hex,is_active=False)
  p=Profile.objects.create(owner=u,search_enabled=False,revision_number=1,search_phrases=goals)
  rev=ProfileRevision.objects.create(profile=p,version=1,search_phrases=goals)
  v.save()
  a=VacancyAnalysis.objects.create(profile=p,profile_revision=rev,vacancy=v,matching_config=cfg)
  if result:save_validated_analysis(a,result.content,quality_context=d["quality"],vacancy_facts=vac,profile_evidence=facts)
  else:save_provisional_analysis(a,d["quality"])
  a.refresh_from_db()
  b=a.score_breakdown
  print(name,a.score_stars, "prov" if a.is_provisional else b.get("confidence",{}).get("level","v3"),b.get("score_limit",{}).get("code"), [b[k]["score"] for k in ("functions","skills","experience","responsibility","alignment","education","profile_criteria") if k in b],calls,flush=True)
  transaction.set_rollback(True)
rounds = cases+cases[::-1]+cases if cfg.rubric_version==4 else cases
for case in rounds:
 for attempt in range(50):
  try:test(case);break
  except Exception as exc:
   if getattr(exc,'category','')=='omniroute.busy':time.sleep(6);continue
   print('FAILED',case[0],type(exc).__name__,getattr(exc,'category',''),getattr(exc,'code',''),flush=True)
   if not hasattr(exc,'category') and not hasattr(exc,'code'):raise
   break
 else:print("BUSY",case[0],flush=True)
