"""Prueba sintética en memoria para ejecutar desde manage.py shell en staging."""
from matching.schemas import validate_analysis
from matching.tasks import _vacancy_facts
from matching.client import request_model_analysis
from matching.role_scope import relevant_goals
from jobs.models import Vacancy
from itertools import permutations
from unittest.mock import patch
import copy
from collections import Counter
payload=dict(rubric_version=3,score_breakdown={k:dict(score=v,status='cumple',evidence='Cumple según datos sintéticos') for k,v in [('skills',2),('experience',1),('alignment',1),('education',0.5),('profile_criteria',0.5)]},critical_requirements=[],reasons=[],gaps=[],level_gap={'target':'','duty':''})
tot=Counter()
bad=Counter()
for role,goal,duty in [
('Auxiliar de transporte','Gerencia de logística','Entregar paquetes y registrar guías durante el recorrido de distribución asignado por la empresa.'),
('Mensajero logístico','Jefe de distribución','Transportar pedidos, entregar encomiendas y registrar las novedades de entrega en la zona asignada.'),
('Asesor comercial','Coordinación de ventas','Atender clientes en la tienda, vender productos de tecnología y registrar compras en el sistema.'),
('Vendedora de tienda','Dirección comercial','Vender productos y registrar cada transacción con la caja asignada en el punto de venta de la regional.'),
('Auxiliar de bodega','Supervisor de logística','Recibir mercancía, registrar inventarios y empacar los productos de cada pedido del centro logístico.')]:
 for goals in permutations([goal,'Docente universitario','Profesor de idiomas']):
  for src in ['elempleo_co','magneto_co','computrabajo_co']:
   for kind,txt,expected in [
    ('operativo',duty,3),('voluntario',duty,5),('mando',duty+' Aprobar presupuestos y dirigir un equipo de tres personas.',5),
    ('subordinado',duty+' Reporta al jefe, sin autonomía.',2.5),
    ('voluntario-sub',duty+' Reporta al jefe, sin autonomía.',5),
    ('incierto','Mantener comunicación con las áreas regionales y gestionar información sobre los resultados de cada sede.',4),
    ('ruido','Una compañía comprometida con la excelencia, las personas y un ambiente laboral ideal para crecer profesionalmente.',None)]:
    ps=list(goals)+([role] if kind.startswith('voluntario') else [])
    v=Vacancy(source=src,title=role,description=txt,raw_data={'details':{'responsibilities':txt}} if src=='computrabajo_co' and expected else {})
    data=_vacancy_facts(v)
    context=dict(data['facts'],quality=data['quality'])
    tot[kind]+=1
    if data['quality']['essential_content_sufficient']:
     with patch('matching.client._request_model_json') as spy:
      request_model_analysis(profile_evidence=[],search_phrases=ps,locations=[],remote_ok=False,vacancy=context,prompt='Sintético',parameters={},check_level=True)
     sent=spy.call_args.kwargs['input_data']
     result=validate_analysis(copy.deepcopy(payload),search_phrases=ps,vacancy_facts=context)
     other=validate_analysis(copy.deepcopy(payload),search_phrases=sent['search_phrases'],vacancy_facts=sent['vacancy'])
     if result!=other:bad['parity']+=1
     actual=float(result['score'])
    else:actual=None
    if actual!=expected:bad[(role,kind,src,actual)]+=1
print('STRESS',sum(tot.values()),tot,'FAIL',sum(bad.values()),bad)
assert not bad
