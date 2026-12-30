"""Tests for live orchestra 99% reserve brake, Cinecode Flow-clip hybrid render,
YouTube publishAt/thumbnail/playlist/caption-repair/feedback-resume,
cross-work series learning, multi-platform metrics/events, community drafts,
budget-guarded ad proposals, and Android network security config.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import struct
import unittest
import xml.etree.ElementTree as ET
import zlib

import araclar
import atolye
import backup_archive
import cinecode_studio
import episode_feedback
import episode_promotion
import growth_studio
import local_studio_tools as tools
import model_usage
import orchestra_ops
import personal_runtime
import project_center
import workspace_tools as studio
import youtube_extras
import test_workflow_operations as fixtures


def tiny_png(r=30, g=40, b=65, w=32, h=24):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    raw = b''.join(b'\x00' + bytes([r, g, b]) * w for _ in range(h))
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def synthetic_mp4(tmp_dir):
    out = tmp_dir / 'flow_clip.mp4'
    tools.native([
        'ffmpeg', '-y', '-f', 'lavfi', '-i', 'color=c=0x1d263b:s=320x180:d=2:r=24',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', str(out)
    ], timeout=60)
    return out.read_bytes()


class FakeYouTube:
    def __init__(self, channel='UC1234567890123456789012', video='abcdEFgh123'):
        self.channel = channel
        self.video = video
        self.etag = 'etag-1'
        self.privacy = 'private'
        self.publish_at = None
        self.tracks = []
        self.thumbnails = []
        self.playlist_items = []

    def episode_metadata(self, account_id, video):
        assert account_id == self.channel and video == self.video
        status = {'privacyStatus': self.privacy, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': False}
        if self.publish_at:
            status['publishAt'] = self.publish_at
        return {'id': video, 'etag': self.etag, 'snippet': {'channelId': account_id, 'defaultLanguage': 'tr'}, 'status': status}

    def schedule_publish(self, account_id, video, expected_etag, publish_at):
        assert expected_etag == self.etag
        self.publish_at = publish_at
        self.etag = 'etag-scheduled'
        return self.episode_metadata(account_id, video)

    def set_thumbnail(self, account_id, video, content, mime):
        assert account_id == self.channel and video == self.video and mime in ('image/png', 'image/jpeg')
        self.thumbnails.append((video, len(content), mime))
        return {'default': {'url': 'https://i.ytimg.com/vi/' + video + '/default.jpg'}}

    def add_to_playlist(self, account_id, video, playlist_id):
        for item in self.playlist_items:
            if item['playlistId'] == playlist_id and item['videoId'] == video:
                return {**item, 'already_present': True}
        entry = {'id': f'PLI-{len(self.playlist_items) + 1}', 'playlistId': playlist_id, 'videoId': video}
        self.playlist_items.append(entry)
        return {**entry, 'already_present': False}

    def language_tracks(self, account_id, video):
        return list(self.tracks)

    def caption_upload(self, account_id, video, language, name, content):
        entry = {'id': f'CAP-{len(self.tracks) + 1}', 'snippet': {'videoId': video, 'language': language, 'name': name, 'status': 'serving'}}
        self.tracks.append(entry)
        return entry


class YoutubeExtrasAndGrowthTests(unittest.TestCase):
    def setUp(self):
        araclar.gerek('ffmpeg')
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.api('/api/eser', {
            'title': 'Eşik · Bölüm 1', 'kind': 'Şarkı',
            'rooms': ['Kurgu', 'Müzisyen', 'Redaktör', 'Tasarı', 'analysis', 'marketing', 'social']
        })['id']
        with atolye.database() as db:
            self.frame = project_center.save_file(db, atolye.asset_root(), self.work, 'meczup.png', tiny_png(24, 32, 54))['asset']
            self.srt = project_center.save_file(db, atolye.asset_root(), self.work, 'esik-en-fix.srt',
                b'1\n00:00:00,000 --> 00:00:02,000\nAt the threshold\n')['asset']
            self.flow_clip = project_center.save_file(db, atolye.asset_root(), self.work, 'flow-sahne.mp4',
                synthetic_mp4(atolye.DB.parent))['asset']

    def test_model_usage_reserve_enforces_orchestra_99_percent_brake_atomically(self):
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': self.work, 'micros': 10_000_000})
            orchestra_ops.save_free_limit(db, {'resource': 'gemini_free', 'label': 'Gemini Ücretsiz', 'limit_units': 100, 'used_units': 98})
        # L5: fren ücretsiz katman çağrısını (üst sınır 0) sayar; ücretli çağrı ücretsiz kotaya sayılmaz.
        # 99th unit succeeds (ceiling = 99).
        with model_usage.reserve(atolye.database, self.work, 'sub-1', 'chat', 'gemini-3.8-flash', 0) as rid:
            model_usage.finish(atolye.database, rid, 0, 100, 50)
        # 100th unit hits 99% hard stop before calling any provider!
        with self.assertRaises(RuntimeError) as ctx:
            with model_usage.reserve(atolye.database, self.work, 'sub-2', 'chat', 'gemini-3.8-flash', 0):
                self.fail('Should never enter block past 99% ceiling')
        self.assertIn('%99', str(ctx.exception))
        with atolye.database() as db:
            used = db.execute("SELECT used_units FROM orchestra_free_limits WHERE resource='gemini_free'").fetchone()[0]
        self.assertEqual(used, 99)

    def test_cinecode_update_scenes_with_flow_clip_resets_approval_and_renders_hybrid_mp4(self):
        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Hibrit 2.5D + Flow',
            'scenes': [
                {'asset': self.frame, 'duration_ms': 1500, 'camera': 'dolly_in', 'atmosphere': 'amber_lamp'},
                {'asset': self.frame, 'duration_ms': 1500, 'camera': 'still_hold', 'atmosphere': 'none'},
            ]
        })
        self.fx.api('/api/cinecode-islem', {
            'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
            'frame_indices': [0, 1], 'confirmed': True
        })
        # Swap scene 2 to an uploaded Flow MP4 clip -> resets style_frames_approved and bumps version!
        updated = self.fx.api('/api/cinecode-islem', {
            'action': 'update_scenes', 'work': self.work, 'storyboard': board['id'],
            'scenes': [
                {'asset': self.frame, 'source_kind': 'painted_frame', 'duration_ms': 1500, 'camera': 'dolly_in', 'atmosphere': 'amber_lamp'},
                {'asset': self.flow_clip, 'source_kind': 'flow_clip', 'duration_ms': 1500, 'camera': 'still_hold', 'atmosphere': 'none'},
            ]
        })
        self.assertFalse(updated['style_frames_approved'])
        self.assertEqual(updated['version'], 2)
        self.fx.api('/api/cinecode-islem', {
            'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
            'frame_indices': [0, 1], 'confirmed': True
        })
        html_out = self.fx.api('/api/cinecode-islem', {'action': 'preview_html', 'work': self.work, 'storyboard': board['id']})
        html_text = (atolye.asset_root() / html_out['preview']['asset']).read_text(encoding='utf-8')
        self.assertIn('Flow Klibi Yuvası', html_text)
        mp4_out = self.fx.api('/api/cinecode-islem', {'action': 'render_mp4', 'work': self.work, 'storyboard': board['id']})
        self.assertTrue(mp4_out['atomic_write'])
        self.assertIn('video', {s['codec_type'] for s in mp4_out['probe']['streams']})

    def test_youtube_publish_at_thumbnail_playlist_caption_repair_and_feedback_resume(self):
        fake_yt = FakeYouTube()
        orig_yt = atolye.YOUTUBE
        atolye.YOUTUBE = fake_yt
        self.addCleanup(lambda: setattr(atolye, 'YOUTUBE', orig_yt))

        pub_id = studio.identifier()
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,work,platform,account,title,body,asset,due,status,mode,result,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (pub_id, self.work, 'YouTube', fake_yt.channel, 'Eşik', 'Açıklama', self.flow_clip,
                 studio.stamp(), 'Özel video yüklendi', 'youtube_private',
                 'https://studio.youtube.com/video/' + fake_yt.video + '/edit', studio.stamp()))
            # Seed 2 tracks: tr ready, en blocked (repairable!).
            db.execute("INSERT INTO episode_youtube_tracks VALUES(?,?,?,?,'ready','CAP-TR',1,?,'','','')",
                (pub_id, 'tr', json.dumps({'work': self.work, 'account': fake_yt.channel, 'asset': self.srt, 'sha256': 'x', 'name': 'Meczup-tr'}), fake_yt.video, studio.stamp()))
            db.execute("INSERT INTO episode_youtube_tracks VALUES(?,?,?,?,'blocked','',3,?,'failed','','')",
                (pub_id, 'en', json.dumps({'work': self.work, 'account': fake_yt.channel, 'asset': self.srt, 'sha256': 'old', 'name': 'Meczup-en'}), fake_yt.video, studio.stamp()))

        # 1. Repair ONLY blocked 'en' track with new reviewed SRT; 'tr' stays untouched!
        rep_prev = self.fx.api('/api/youtube-ek-islem', {
            'action': 'preview_caption_repair', 'request_id': studio.identifier(),
            'work': self.work, 'publication': pub_id, 'language': 'en', 'asset': self.srt
        })
        rep_res = self.fx.api('/api/youtube-ek-islem', {
            'action': 'apply_caption_repair', 'work': self.work,
            'preview': rep_prev['id'], 'approval': rep_prev['approval'], 'confirmed': True
        })
        self.assertEqual(rep_res['state'], 'ready')
        self.assertEqual(len(fake_yt.tracks), 1)
        # Replaying same repair ID never duplicates caption upload!
        rep_again = self.fx.api('/api/youtube-ek-islem', {
            'action': 'apply_caption_repair', 'work': self.work,
            'preview': rep_prev['id'], 'approval': rep_prev['approval'], 'confirmed': True
        })
        self.assertTrue(rep_again['replayed'])
        self.assertEqual(len(fake_yt.tracks), 1)

        # 2. Schedule publishAt (private + future UTC timestamp)
        future_iso = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        sched_prev = self.fx.api('/api/youtube-ek-islem', {
            'action': 'preview_schedule', 'request_id': studio.identifier(),
            'work': self.work, 'publication': pub_id, 'publish_at': future_iso
        })
        sched_res = self.fx.api('/api/youtube-ek-islem', {
            'action': 'apply_schedule', 'work': self.work,
            'preview': sched_prev['id'], 'approval': sched_prev['approval'], 'confirmed': True
        })
        self.assertEqual(sched_res['state'], 'scheduled')
        self.assertEqual(fake_yt.privacy, 'private')
        self.assertTrue(fake_yt.publish_at.endswith('Z'))

        # 3. Thumbnail + idempotent playlist attachment
        ext_prev = self.fx.api('/api/youtube-ek-islem', {
            'action': 'preview_extras', 'request_id': studio.identifier(),
            'work': self.work, 'publication': pub_id, 'thumbnail_asset': self.frame,
            'playlist_id': 'PLmeczupSerisi2026'
        })
        ext_res = self.fx.api('/api/youtube-ek-islem', {
            'action': 'apply_extras', 'work': self.work,
            'preview': ext_prev['id'], 'approval': ext_prev['approval'], 'confirmed': True
        })
        self.assertEqual(ext_res['state'], 'completed')
        self.assertEqual(len(fake_yt.thumbnails), 1)
        self.assertEqual(len(fake_yt.playlist_items), 1)
        # Second playlist call is idempotent on fake_yt
        self.assertTrue(fake_yt.add_to_playlist(fake_yt.channel, fake_yt.video, 'PLmeczupSerisi2026')['already_present'])

        # 4. Measurement resume after backup pause: preserves ready 1-day check, resumes 3 & 7-day checks!
        with atolye.database() as db:
            db.execute("UPDATE publication SET status='Yayımlandı',result=? WHERE id=?",
                       ('https://www.youtube.com/watch?v=' + fake_yt.video, pub_id))
            db.execute("INSERT INTO episode_youtube_visibility VALUES(?,'public',?,'',?,'','','{}')",
                       (pub_id, fake_yt.video, studio.stamp()))
            db.execute("INSERT INTO episode_feedback VALUES(?,?,?,'{}','job-fb-1','paused',?,'')",
                       (pub_id, self.work, 'pkg-1', studio.stamp()))
            db.execute("INSERT INTO episode_feedback_checks VALUES(?,1,'ready',1,?,'','','asset-1','sha-1','')",
                       (pub_id, studio.stamp()))
            db.execute("INSERT INTO episode_feedback_checks VALUES(?,3,'paused',2,?,'','','','','paused')",
                       (pub_id, studio.stamp()))
            db.execute("INSERT INTO episode_feedback_checks VALUES(?,7,'paused',0,?,'','','','','paused')",
                       (pub_id, studio.stamp()))
        res_prev = self.fx.api('/api/youtube-ek-islem', {
            'action': 'preview_feedback_resume', 'request_id': studio.identifier(),
            'work': self.work, 'publication': pub_id
        })
        self.assertEqual(res_prev['periods'], [3, 7])
        res_ok = self.fx.api('/api/youtube-ek-islem', {
            'action': 'approve_feedback_resume', 'work': self.work,
            'preview': res_prev['id'], 'approval': res_prev['approval'], 'confirmed': True
        })
        self.assertEqual(res_ok['state'], 'collecting')
        with atolye.database() as db:
            states = dict(db.execute('SELECT days, state FROM episode_feedback_checks WHERE publication=?', (pub_id,)).fetchall())
        self.assertEqual(states, {1: 'ready', 3: 'pending', 7: 'pending'})

        # M17-c3: yedekten dönüşte duraklayan ölçüm kendiliğinden sürer; sahibin durdurduğu sürmez.
        import youtube_extras
        with atolye.database() as db:
            db.execute("UPDATE episode_feedback SET state='paused' WHERE publication=?", (pub_id,))
            db.execute("UPDATE episode_feedback_checks SET state='paused' WHERE publication=? AND days=7", (pub_id,))
            self.assertEqual([row['periods'] for row in youtube_extras.automatic_feedback_resume(db)], [[3, 7]])
            self.assertEqual(db.execute('SELECT state FROM episode_feedback WHERE publication=?', (pub_id,)).fetchone()[0], 'collecting')
            self.assertEqual(youtube_extras.automatic_feedback_resume(db), [])
            db.execute("UPDATE episode_feedback SET state='cancelled' WHERE publication=?", (pub_id,))
            self.assertEqual(youtube_extras.automatic_feedback_resume(db), [])
            listed = youtube_extras.status(db, self.work)
        resumable = [row for row in listed['eligible_publications'] if row['id'] == pub_id][0]['resumable_periods']
        self.assertTrue(resumable)

    def test_cross_work_series_learning_multi_platform_metrics_comments_and_ad_guard(self):
        work2 = self.fx.api('/api/eser', {
            'title': 'Eşik · Bölüm 2', 'kind': 'Şarkı',
            'rooms': ['analysis', 'marketing', 'social']
        })['id']
        series = self.fx.api('/api/seri-buyume-islem', {'action': 'create_series', 'title': 'Eşik Serisi'})
        self.fx.api('/api/seri-buyume-islem', {'action': 'link_series', 'series': series['id'], 'work': self.work, 'episode_number': 1})
        self.fx.api('/api/seri-buyume-islem', {'action': 'link_series', 'series': series['id'], 'work': work2, 'episode_number': 2})

        # Multi-platform metrics: missing fields stay None (never 0), country != audience language!
        m1 = self.fx.api('/api/seri-buyume-islem', {
            'action': 'record_metrics', 'work': self.work, 'platform': 'Instagram',
            'account': '@meczupsanat', 'post_ref': 'https://www.instagram.com/reel/AbCdEf123/',
            'period_days': 7, 'views': 1240, 'likes': None, 'countries': {'TR': 900, 'DE': 120}
        })
        self.assertIsNone(m1['metrics']['likes'])
        self.assertFalse(m1['audience_language_supported'])
        self.assertIn('dil', m1['audience_language_note'].lower())

        # Series learning reaches Episode 2's Performans Analisti preview context!
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': work2, 'micros': 5_000_000})
            ctx = personal_runtime.model_context(db, work2, 'analysis', 'Performans Analisti', 'Seri analizi', 'model_draft',
                                                 {'provider': 'gemini', 'model': 'gemini-3.8-flash'}, root=atolye.asset_root())
            self.assertIn('Eşik Serisi', ctx['prompt_snapshot'])
            self.assertIn('1240', ctx['prompt_snapshot'])

        # Tampered evidence file is automatically excluded from series insights!
        (atolye.asset_root() / m1['evidence_asset']).write_bytes(b'tampered')
        insights = self.fx.api('/api/seri-buyume-islem', {'action': 'series_insights', 'series': series['id']})
        self.assertEqual(insights['summary']['verified_point_count'], 0)

        # Community comment -> draft -> explicit owner approval (never auto-posts!)
        com = self.fx.api('/api/seri-buyume-islem', {
            'action': 'record_comment', 'work': self.work, 'platform': 'YouTube',
            'post_ref': 'abcdEFgh123', 'author': 'Dinleyici', 'body': 'Eşik atmosferi çok sakin ve etkileyici.'
        })
        self.fx.api('/api/seri-buyume-islem', {
            'action': 'draft_reply', 'work': self.work, 'id': com['id'], 'draft_reply': 'Güzel sözleriniz için teşekkürler.'
        })
        approved_com = self.fx.api('/api/seri-buyume-islem', {
            'action': 'decide_reply', 'work': self.work, 'id': com['id'], 'decision': 'approve', 'confirmed': True
        })
        self.assertEqual(approved_com['state'], 'approved_for_reply')
        self.assertFalse(approved_com['external_posted'])

        # Budget-guarded ad proposal: signed preview, zero auto-spend, backup restore pauses!
        ad_prev = self.fx.api('/api/seri-buyume-islem', {
            'action': 'preview_ad', 'request_id': studio.identifier(), 'work': self.work,
            'platform': 'Instagram', 'account': '@meczupsanat', 'currency': 'TRY',
            'budget_cap': 250, 'duration_days': 7, 'stop_loss_rule': 'CPC %30 aşarsa durdur',
            'target_audience': 'Akustik müzik ve şiir dinleyicileri',
            'creative_asset': self.frame, 'rights_confirmed': True
        })
        ad_ok = self.fx.api('/api/seri-buyume-islem', {
            'action': 'approve_ad', 'work': self.work, 'preview': ad_prev['id'],
            'approval': ad_prev['approval'], 'confirmed': True
        })
        self.assertEqual(ad_ok['state'], 'approved_plan')
        self.assertFalse(ad_ok['external_spend_executed'])
        backup_archive.pause_external(atolye.DB)
        with atolye.database() as db:
            state_after = db.execute('SELECT state FROM ad_proposals WHERE id=?', (ad_ok['id'],)).fetchone()[0]
        self.assertEqual(state_after, 'paused')

    def test_multi_platform_public_proof_and_android_network_security_hardening(self):
        with atolye.database() as db:
            x_id, ig_id, bad_id = studio.identifier(), studio.identifier(), studio.identifier()
            for pid, plat, mode, url in (
                (x_id, 'X', 'live', 'https://x.com/meczupsanat/status/198765432101234'),
                (ig_id, 'Instagram', 'instagram_reel', 'https://www.instagram.com/reel/CyZ12345Abc/'),
                (bad_id, 'X', 'manual', 'https://x.com/meczupsanat/status/198765432101234'),
            ):
                db.execute("INSERT INTO publication(id,work,platform,account,title,body,asset,due,status,mode,result,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (pid, self.work, plat, '@meczupsanat', 'Eşik', 'Duyuru', '', studio.stamp(), 'Yayımlandı', mode, url, studio.stamp()))
            self.assertEqual(episode_promotion.public_proof(db, {'publication': x_id, 'entry': {'platform': 'X', 'mode': 'live', 'account': '@meczupsanat'}})['platform'], 'X')
            self.assertEqual(episode_promotion.public_proof(db, {'publication': ig_id, 'entry': {'platform': 'Instagram', 'mode': 'instagram_reel', 'account': '@meczupsanat'}})['platform'], 'Instagram')
            self.assertIsNone(episode_promotion.public_proof(db, {'publication': bad_id, 'entry': {'platform': 'X', 'mode': 'manual', 'account': '@meczupsanat'}}))

        # Android network security config enforces HTTPS globally and allows cleartext ONLY for loopback!
        app_root = Path(__file__).resolve().parents[1] / 'app' / 'src' / 'main'
        manifest = (app_root / 'AndroidManifest.xml').read_text(encoding='utf-8')
        self.assertNotIn('usesCleartextTraffic="true"', manifest)
        self.assertIn('networkSecurityConfig="@xml/network_security_config"', manifest)
        cfg = ET.fromstring((app_root / 'res' / 'xml' / 'network_security_config.xml').read_text(encoding='utf-8'))
        self.assertEqual(cfg.find('base-config').attrib.get('cleartextTrafficPermitted'), 'false')
        domains = {d.text for d in cfg.findall('./domain-config/domain')}
        self.assertEqual(domains, {'127.0.0.1', 'localhost'})


if __name__ == '__main__':
    unittest.main()
