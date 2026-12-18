"""Solo staging sintético. Comprueba contadores y procedencia."""
import os
if os.environ.get("RAMPER_SYNTHETIC_STAGING") != "1":
    raise RuntimeError("Ejecutar únicamente con RAMPER_SYNTHETIC_STAGING=1 en staging sintético.")
from django.db import transaction,connection
from django.db.models import Exists, OuterRef
from django.db.migrations.recorder import MigrationRecorder
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from matching.models import MatchingConfig, ProfileVacancyDiscovery as D, VacancyAnalysis as A
from dashboard.models import VacancyFollowUp as F
from dashboard import views
from profiles.models import Profile,ProfileRevision
from jobs.models import Vacancy
from datetime import timedelta
from uuid import uuid4
from bs4 import BeautifulSoup
from itertools import product

cfg=MatchingConfig.objects.get(is_active=True)
assert cfg.rubric_version==4
token='synthetic-'+uuid4().hex
with transaction.atomic():
 u=get_user_model().objects.create_user(token)
 p=Profile.objects.create(owner=u,revision_number=1,cv_file='synthetic/test.pdf',search_enabled=False)
 rev=ProfileRevision.objects.create(profile=p,version=1)
 now=timezone.now()
 expected=[]
 for i,(status,archived,previous,same,threshold) in enumerate(product(F.Status.values,[False,True],['pending','applied'],[False,True],[0,3])):
  v=Vacancy.objects.create(source="computrabajo_co",title="Cargo sintético",original_url="https://example.invalid/"+uuid4().hex)
  f=F.objects.create(profile=p,vacancy=v,status=status,previous_status=previous,archived_at=now if archived else None,state_changed_at=now)
  D.objects.create(profile=p,vacancy=v,auto_discard_threshold=threshold,auto_discard_evaluated_at=now if same else now-timedelta(seconds=1))
  if status=="discarded" and not archived and previous=="pending" and same and threshold:
   expected.append(f.pk)
  A.objects.create(profile=p,profile_revision=rev,matching_config=cfg,vacancy=v,status='completed',completed_at=now,score=4,score_breakdown={'skills':dict(score=1,status='cumple',evidence='Prueba')})
 # Evaluate the provenance condition exclusively on this synthetic profile.
 ds=D.objects.filter(profile_id=OuterRef("profile_id"),vacancy_id=OuterRef("vacancy_id"),
                     auto_discard_evaluated_at=OuterRef("state_changed_at"),auto_discard_threshold__gt=0)
 assert list(F.objects.filter(Exists(ds),profile=p,status='discarded',previous_status='pending',archived_at__isnull=True).values_list('pk',flat=True))==expected
 rf=RequestFactory()
 for state in [None,*F.Status.values,'filter']:
  query={'state':'pending','score_min':'4','page':'2'} if state=='filter' else {'state':state} if state else {}
  req=rf.get('/',query,HTTP_HOST='localhost')
  req.user=u
  req.session={}
  page=(views.home if state else views.pending)(req)
  assert page.status_code==200
  badges=[int(tag.get_text()) for tag in BeautifulSoup(page.content,'html.parser').select('.dashboard-tabs a span')]
  assert badges==[0,8,8,8,8,8,8],badges
 print('OK 96 states, 8 views',badges)
 transaction.set_rollback(True)
assert not get_user_model().objects.filter(username=token).exists()
