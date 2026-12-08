"""M12 tarayıcı testi: M9 fikstürü + Markdown'lı bir Meczup cevabı + sonucu belirsiz kalmış bir istek."""
import atolye
import workspace_tools as studio
from m9_fixture import seed as m9_seed

MD = ('**Kalın** ve *italik* bir cümle, `kod` parçası.\n\n# Plan\n- birinci madde\n- ikinci madde\n'
      '1. sıralı\n\n[Bağlantı](https://example.org/yol)')


def seed():
    info = m9_seed()
    with atolye.database() as db:
        db.execute("INSERT INTO meczup_conversation(id,request_id,message,answer,mode,model,shared_context,digest,created) "
                   "VALUES(?,?,?,?,?,?,?,?,?)", (studio.identifier(), studio.identifier(), 'Planı yaz', MD, 'local',
                                                 'Yerel', 0, '', '2026-12-06T13:00:00+00:00'))
        db.execute("INSERT INTO meczup_conversation_requests(request_id,digest,state,turn,created,error,message) "
                   "VALUES(?,?,?,?,?,?,?)", ('a' * 32, 'x', 'uncertain', None, '2026-12-06T13:01:00+00:00',
                                             'Sunucu yeniden başladı.', 'Bölüm 2 için ne düşünüyorsun?'))
    return info
