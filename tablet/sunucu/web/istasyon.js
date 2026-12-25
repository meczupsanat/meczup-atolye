'use strict';
// S8 MP4 istasyonu: eşli bilgisayarlar, kuyruk ve tek dokunuşla geri al. İşler kendiliğinden sıraya
// girer ve bilgisayar açılınca işlenir; burada yalnız eşleme (bir kez), durum ve geri alma var.

function renderMp4StationSection() {
  const wrap = companyDetails('MP4 istasyonu');
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const render = data => {
    if (!wrap.isConnected) return;
    wrap.querySelector('summary').textContent = 'MP4 istasyonu' + (data.waiting ? ' · ' + data.waiting + ' iş' : '');
    const line = element('p', data.line, 'studio-message');
    line.dataset.stationStatus = data.stations.length ? 'paired' : 'none';
    host.replaceChildren(line, element('p', data.rule, 'sub'));
    for (const station of data.stations) {
      const row = element('div', '', 'studio-record');
      row.dataset.station = station.id;
      row.append(element('strong', station.name + ' · ' + station.platform),
        element('p', 'Son görülme: ' + (station.seen || '—') + (station.missing.length ? ' · ' + station.missing.join(', ') +
          ' (Mac: brew install ffmpeg · Windows: winget install Gyan.FFmpeg)' : ''), 'sub'),
        studioButton('Eşleşmeyi kaldır', async () => render(await api('/api/mp4-istasyonu', {action: 'revoke', station: station.id}))));
      host.append(row);
    }
    const pairHost = element('div', '', 'studio-list');
    pairHost.append(studioButton(data.stations.length ? 'Başka bilgisayar ekle' : 'Bilgisayarı eşle', async () => {
      const code = await api('/api/mp4-istasyonu', {action: 'code'});
      const lines = [
        element('p', 'Eşleştirme kodu: ' + code.code + ' (15 dakika geçerli)', 'studio-message'),
        element('p', code.addresses.length
          ? 'Atölye adresi: ' + code.addresses.join('  ya da  ')
          : 'Tailscale adresi bulunamadı: tablette Tailscale’i aç ya da Telefonu eşleştir → Ev dışından erişim’e adresi yaz.', code.addresses.length ? 'sub' : 'studio-error'),
        element('p', 'Bilgisayarda Atölye klasöründeki “istasyon” başlatıcısını aç (Mac: istasyon.command · Windows: istasyon.cmd), ' +
          'adresi ve kodu bir kez yaz. Sonra bilgisayar her açıldığında kendiliğinden çalışır.', 'sub')];
      lines[0].dataset.stationCode = code.code;
      pairHost.replaceChildren(...lines);
    }));
    host.append(pairHost);
    if (data.jobs.length) {
      const list = element('div', '', 'studio-list');
      for (const job of data.jobs.slice(0, 12)) {
        const row = element('div', '', 'studio-record');
        row.dataset.stationJob = job.state;
        row.append(element('strong', job.label), element('p', job.state_label + (job.error ? ' · ' + job.error : '') +
          (job.result?.station ? ' · ' + job.result.station : ''), 'sub'));
        if (job.undoable) row.append(studioButton('Geri al', async () => render(await api('/api/mp4-istasyonu', {action: 'undo', job: job.id}))));
        list.append(row);
      }
      host.append(list);
    }
  };
  const load = async () => render(await api('/api/mp4-istasyonu'));
  wrap.addEventListener('toggle', () => { if (wrap.open) load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error'))); });
  return wrap;
}
