'use strict';
// S7 gece yedeği: hedef (Drive varsayılan / tablet içi uyarıyla), bir kez parola (iki kez yazılır), durum
// satırı ve bir geceyi geri getirme: boş kurulumda yerinde, doluysa şifreli dosya. "Şimdi yedekle" yok.

function renderNightlyBackupSection() {
  const wrap = companyDetails('Gece yedeği');
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const load = async () => {
    const data = await api('/api/gece-yedegi');
    if (!wrap.isConnected) return;
    wrap.querySelector('summary').textContent = 'Gece yedeği' + (data.level === 'action' ? ' · dikkat' : '');
    const line = element('p', data.line, data.level === 'action' ? 'studio-error' : 'studio-message');
    line.dataset.backupLine = data.level;
    // Hedef değişince bölüm yeniden çizilir; o sırada yazılmış parola silinmez (kaydedince kutular zaten boşalır).
    const typed = [...host.querySelectorAll('input[type=password]')].map(input => input.value);
    host.replaceChildren(line, element('p', data.rule, 'sub'));

    const target = studioSelect(data.targets.map(t => [t.id, t.label]));
    target.value = data.target;
    target.addEventListener('change', () => studioAction(target, async () => {
      const result = await api('/api/gece-yedegi', {action: 'target', target: target.value});
      notify(result.warning || 'Yedek hedefi: ' + result.status.target_label + '.');
      await load();
    }));
    host.append(studioField('Yedek hedefi', target));
    if (data.warning) host.append(element('p', data.warning, 'studio-error'));
    else host.append(element('p', 'Drive klasörü “Meczup Atölye Yedek”; bilgisayardaki Google Drive uygulaması onu kendiliğinden eşitler.', 'sub'));

    if (data.fresh_install && !data.password_set) {
      // L2: temiz kurulumda eski yedeğe giden yol buradan başlar.
      host.append(element('p', 'Daha önce Atölye kullandıysan aynı yedek parolasını gir; yedeğini bulup buraya geri getiririm.', 'studio-message'));
    }
    const secret = studioControl('input', {type: 'password', autocomplete: 'new-password', minLength: 10, maxLength: 256, required: true});
    const again = studioControl('input', {type: 'password', autocomplete: 'new-password', minLength: 10, maxLength: 256, required: true});
    secret.value = typed[0] || ''; again.value = typed[1] || '';
    const form = studioForm(data.password_set ? 'Parolayı değiştir' : 'Parolayı kaydet', async () => {
      if (secret.value !== again.value) throw new Error('İki parola aynı değil; yeniden yaz.');
      const result = await api('/api/gece-yedegi', {action: 'password', password: secret.value, confirm: again.value});
      secret.value = ''; again.value = '';
      notify(result.new_set && data.password_set
        ? 'Yeni parola kaydedildi; yeni yedek takımı başlıyor. Eski yedekler silinmedi, eski parolayla açılır.'
        : 'Yedek parolası cihazın kasasına kaydedildi.');
      await load();
    });
    form.form.append(studioField(data.password_set ? 'Yeni yedek parolası (en az 10 karakter)' : 'Yedek parolası (en az 10 karakter)', secret),
      studioField('Parolayı yeniden yaz', again),
      element('p', data.password_line, 'sub'), form.action);
    host.append(form.form);

    // L2 (K17): bu cihaz hiç yedek almamış olsa da aynı parolayla alınmış geceler bulunur.
    if (data.password_set) {
      const restore = companyDetails('Bir geceyi geri getir');
      const list = element('div', '', 'studio-list');
      const hint = element('p', data.fresh_install
        ? 'Bu Atölye boş: seçtiğin gece buraya geri açılır, Atölye kapanmaz.'
        : 'Seçtiğin gece yedek parolasıyla şifreli dosya olarak indirilir; mevcut veriye dokunulmaz.', 'sub');
      restore.append(hint, list);
      restore.addEventListener('toggle', async () => {
        if (!restore.open || list.childElementCount) return;
        try {
          const found = await api('/api/gece-yedegi', {action: 'snapshots'});
          if (!found.snapshots.length) list.append(element('p', 'Bu parolayla alınmış gece yedeği bulunamadı.', 'sub'));
          for (const snap of found.snapshots) {
            const when = stampLabel.format(new Date(snap.when));
            // Boş kurulumda yerinde geri açılır; doluysa şifreli dosya olarak iner (tek düğme).
            list.append(studioButton(when + (found.restore_here ? ' · Buraya geri yükle' : ' · Şifreli dosya olarak indir'), async () => {
              if (found.restore_here) {
                await api('/api/gece-yedegi', {action: 'restore_here', snapshot: snap.id});
                notify('Yedek geri açıldı; Atölye yeniden yükleniyor.');
                setTimeout(() => location.reload(), 800);
                return;
              }
              const file = await api('/api/gece-yedegi', {action: 'restore', snapshot: snap.id});
              await downloadWorkAsset(file.asset, file.name);
            }));
          }
        } catch (error) { list.replaceChildren(element('p', error.message, 'studio-error')); }
      });
      host.append(restore);
    }
  };
  wrap.addEventListener('toggle', () => { if (wrap.open) load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error'))); });
  return wrap;
}
