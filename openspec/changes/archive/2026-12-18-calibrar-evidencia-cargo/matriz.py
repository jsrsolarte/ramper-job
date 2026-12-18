"""Matriz sintética en memoria para manage.py shell de staging. Sin red ni escrituras."""
from itertools import permutations
from collections import Counter
from jobs.models import Vacancy
from matching.tasks import _vacancy_facts
from matching.schemas import validate_analysis
from matching.models import PROMPT_VERSION
assert PROMPT_VERSION==15
count=Counter()
for source in ('elempleo_co','magneto_co','computrabajo_co'):
 for phrases in permutations(['Director de logística','Coordinador de distribución','Profesor de idiomas']):
  for role,actions in [('Monitor remoto de oficina','Monitorear rutas de distribución y registrar entregas de mercancías en las zonas de la ciudad.'),('Mensajero logístico','Entregar pedidos y registrar guías de transporte y novedades durante la jornada de distribución.'),('Auxiliar de transporte','Transportar mercancías y entregar paquetes para toda la red de distribución durante la jornada.')]:
   minimum='Se requiere experiencia de dos años en logística y título técnico en procesos de distribución y transporte.'
   for label,text,gap,expected in [
    ('individual',actions,'',3),('voluntario',actions,'',5),
    ('autoridad',actions+' Dirigir un equipo de tres personas y asignar turnos.','',5),
    ('minimos',minimum,'',4),('minimos-voluntario',minimum,'',4),
    ('experiencia','Experiencia en entregar paquetes. '+minimum,'',4),
    ('negacion','No deberá entregar paquetes. '+minimum,'',4),
    ('brecha',minimum,'El perfil está sobrecalificado para el puesto.',3),
    ('negada',minimum,'No existe desajuste de nivel.',4),
    ('incierta',minimum,'Posible sobrecalificación.',4),
    ('contradiccion',actions,'',2.5)]:
    if label=='brecha' and role.startswith('Monitor'):expected=4  # sin meta inequívoca
    p=list(phrases)+([role] if label.endswith('voluntario') else [])
    payload=dict(rubric_version=3,score_breakdown={k:dict(score=v,status='cumple',evidence='Sintético') for k,v in [('skills',2),('experience',1),('alignment',1),('education',0.5),('profile_criteria',0.5)]},critical_requirements=[],reasons=[],gaps=[gap] if gap else [],level_gap={'target':'','duty':''})
    if label=='contradiccion':payload['critical_requirements']=[dict(requirement='Licencia',status='contradicho',evidence='No dispone de licencia')]
    data=_vacancy_facts(Vacancy(title=role,source=source,raw_data={'details':{'requirements':text}}))
    assert data['quality']['essential_content_sufficient']
    vac=dict(data['facts'],quality=data['quality'])
    result=validate_analysis(payload,search_phrases=p,vacancy_facts=vac)
    if float(result['score'])!=expected:count[(label,role,str(result['score']))]+=1
print('594 checks, exceptions',count)
assert not count
