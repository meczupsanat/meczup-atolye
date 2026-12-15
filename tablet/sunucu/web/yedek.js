'use strict';
// S7 gece yedeği: hedef (Drive varsayılan / tablet içi uyarıyla), bir kez parola, durum satırı ve
// seçilen geceyi indirilebilir ZIP'e çevirme. Yedek kendiliğinden alınır; "şimdi yedekle" düğmesi yok.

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

    const secret = studioControl('input', {type: 'password', autocomplete: 'new-password', minLength: 10, maxLength: 256, required: true});
    const form = studioForm(data.password_set ? 'Parolayı değiştir' : 'Parolayı kaydet', async () => {
      const result = await api('/api/gece-yedegi', {action: 'password', password: secret.value});
      secret.value = '';
      notify(result.new_set && data.password_set
        ? 'Yeni parola kaydedildi; yeni yedek takımı başlıyor. Eski yedekler silinmedi, eski parolayla açılır.'
        : 'Yedek parolası cihazın kasasına kaydedildi.');
      await load();
    });
    form.form.append(studioField(data.password_set ? 'Yeni yedek parolası (en az 10 karakter)' : 'Yedek parolası (en az 10 karakter)', secret),
      element('p', data.password_line, 'sub'), form.action);
    host.append(form.form);

    if (data.password_set && data.last_ok) {
      const restore = companyDetails('Bir geceyi geri getir');
      const list = element('div', '', 'studio-list');
      restore.append(element('p', 'Seçtiğin gece indirilebilir yedek ZIP’ine çevrilir; mevcut veriye dokunulmaz. ' +
        'İçe aktarmak ayrı adımdır (yedekten aktar).', 'sub'), list);
      restore.addEventListener('toggle', async () => {
        if (!restore.open || list.childElementCount) return;
        try {
          const found = await api('/api/gece-yedegi', {action: 'snapshots'});
          if (!found.snapshots.length) list.append(element('p', 'Hedefte gece yedeği yok.', 'sub'));
          for (const snap of found.snapshots) {
            list.append(studioButton(stampLabel.format(new Date(snap.when)) + ' · ZIP hazırla', async () => {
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
