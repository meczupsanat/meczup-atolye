"""Read-only product diagnostics over a disposable database; no real providers."""
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

REPO = Path(sys.argv[1] if len(sys.argv) > 1 else Path.cwd()).resolve()
sys.path.insert(0, str(REPO / 'tablet' / 'sunucu'))
import atolye
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_model_bridge as bridge
import autonomous_work_leases as leases
import autonomous_drafts as drafts
import autonomous_draft_reviews as reviews
import company_ops
import development_register
import guide_workspace
import meczup_dialogue
import workspace_tools as studio

results = {}
with tempfile.TemporaryDirectory(prefix='meczup-audit-') as temp:
    with patch.object(atolye, 'DB', Path(temp) / 'data' / 'atolye.sqlite3'):
        atolye.initialize()
        with atolye.database() as db:
            work = studio.project(db, {'title':'İnceleme örneği','kind':'Video',
                                       'rooms':['Tasarı','Kurgu']})
            guide_workspace.save_profile(db, {
                'request_id':'a'*32,'base_version':0,'confirmed':True,
                'principles':'PROBE_PERSONAL_PRINCIPLE: fısıltı kullanma'})
            for index in range(20):
                note = 'PROBE_OLD_DECISION: son kare amber oda' if index == 0 else f'Sonraki karar {index}'
                db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
                           (f'{index:032x}',work,'','','Karar',note,None,None,None,
                            f'2026-11-{index+1:02d}T00:00:00+00:00'))
            ctx=meczup_dialogue.context(db, {
                'message':'PROBE_OLD_DECISION kararımız neydi?', 'include_shared':True})
            results['old_memory_retrieval'] = {
                'saved_active_shared_decisions':20,
                'shared_preview_count':ctx['shared_summary']['hafıza'],
                'old_decision_content_in_prompt':'son kare amber oda' in ctx['prompt'],
                'meaning':'The query names an existing old decision, but only the latest 18 are included.'}
            job=company_ops.make_job(db, {
                'work':work,'room':'Tasarı','agent':'Araştırmacı',
                'title':'Kaynaklı sahne taslağı','brief':'İzinli örnek brif',
                'review_criteria':'Kaynaklar ve kişisel ses tercihleri tutarlı olmalı.'})
            goals.create(db, request_id='audit-goal', work=work, goal='Kaynaklı sahne taslağı',
                         acceptance=['Sahne listesi hazır','Kaynaklar belli'],
                         duration_seconds=3600,permissions=['local_draft'])
            steps.plan(db,'audit-goal',[{'title':'Taslak','room':'Tasarı','agent':'Araştırmacı'}])
            goals.transition(db,'audit-goal','start')
            steps.link_job(db,'audit-goal',0,job)
            prompt=bridge.prompt(db,{'goal':'audit-goal','position':0,'job':job,
                                    'room':'Tasarı','agent':'Araştırmacı'})
            results['autonomous_context']={
                'approved_personal_principle_in_prompt':'PROBE_PERSONAL_PRINCIPLE' in prompt,
                'saved_work_decision_in_prompt':'son kare amber oda' in prompt,
                'skill_loading_in_function': 'agent_skills' in (REPO/'tablet/sunucu/autonomous_model_bridge.py').read_text(),
                'meaning':'The draft bridge uses goal, acceptance and brief, without the existing memory/skill context builder.'}
            lease=leases.claim(db,'audit-goal',0,'audit')
            artifact=drafts.save(db,'audit-goal',0,'audit',lease['token'],'x')
            leases.release(db,'audit-goal',0,'audit',lease['token'])
            result=reviews.review(db,'audit-goal',0,artifact['version'])
            results['default_draft_check']={'one_character_passes':result['passed'],
                                           'rules':result['rules'],
                                           'company_job_state':db.execute('SELECT state FROM company_jobs WHERE id=?',(job,)).fetchone()[0],
                                           'meaning':'Text integrity/length gate only; it does not approve the delivery or creative quality.'}
            goals.transition(db,'audit-goal','request_approval')
            try:
                goals.transition(db,'audit-goal','resume')
                resume='allowed'
            except ValueError as exc:
                resume=str(exc)
            results['approval_wait_resume']={'state':goals.get(db,'audit-goal')['state'],
                                             'resume_result':resume,
                                             'meaning':'No approval-resolution path exists in this goal state machine; the UI only offers cancel.'}
            results['development_register']={
                'render_state':db.execute("SELECT state FROM development_register WHERE id='RENDER'").fetchone()[0],
                'gel020_exists':db.execute("SELECT COUNT(*) FROM development_register WHERE id='GEL-020'").fetchone()[0],
                'atlas_reference_exists_in_checkout':(REPO/'docs/urun/ESIN_ATLASI_ILK_TARAMA_2026-11-18.md').exists(),
                'meaning':'The seeded register omits current integration and still describes render as not implemented.'}

out=Path(__file__).with_name('audit-probes.json')
out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(results,ensure_ascii=False,indent=2))
