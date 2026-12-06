#!/usr/bin/env python3
"""schedule.json から、シリーズ・言語ごとのカレンダー（.ics）を calendar/ に作る。

アプリの「カレンダーに登録」で iPhone のカレンダーなどに購読してもらうためのファイル。
schedule.json を更新したら（GitHub Actions でも自動で）このスクリプトを実行する。
  python3 tools/make_ics.py
翻訳は schedule.json の i18n → tools/ics_names.json（アプリの翻訳の写し）→ 日本語 の順に探す。
"""
import json, os, datetime, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'calendar')
LANGS = ['ja', 'en', 'it', 'es']

# ファイル名 → (シリーズ, 下位クラス, 表示名)
CALENDARS = {
    'f1': ('F1', None, 'F1'), 'motogp': ('MotoGP', None, 'MotoGP'),
    'formula-e': ('Formula E', None, 'Formula E'), 'wec': ('WEC', None, 'FIA WEC'),
    'indycar': ('IndyCar', None, 'IndyCar'), 'wsbk': ('WSBK', None, 'WorldSBK'),
    'wrc': ('WRC', None, 'WRC'), 'dakar': ('Dakar', None, 'Dakar Rally'),
    'nascar': ('NASCAR', None, 'NASCAR Cup Series'),
    'f2': ('F1', 'F2', 'FIA F2'), 'f3': ('F1', 'F3', 'FIA F3'),
    'moto2': ('MotoGP', 'Moto2', 'Moto2'), 'moto3': ('MotoGP', 'Moto3', 'Moto3'),
}
SHORT = {'F1': 'F1', 'MotoGP': 'MotoGP', 'Formula E': 'FE', 'WEC': 'WEC', 'IndyCar': 'Indy',
         'WSBK': 'WSBK', 'WRC': 'WRC', 'Dakar': 'Dakar', 'NASCAR': 'NASCAR'}
EST = {'ja': '（予想）', 'en': ' (est.)', 'it': ' (stima)', 'es': ' (estimado)'}
NOTE = {
    'ja': '日程・時刻は変更される場合があります。最新情報は各公式サイトでご確認ください。',
    'en': 'Dates and times may change. Check each official website for the latest information.',
    'it': 'Date e orari possono cambiare. Controlla i siti ufficiali per le informazioni aggiornate.',
    'es': 'Las fechas y horas pueden cambiar. Consulta las webs oficiales para la información más reciente.',
}
EST_NOTE = {
    'ja': '※時刻は予想です。公式発表後に更新します。',
    'en': 'The time is an estimate and will be updated once announced.',
    'it': "L'orario è una stima e verrà aggiornato dopo l'annuncio ufficiale.",
    'es': 'La hora es una estimación y se actualizará tras el anuncio oficial.',
}


def duration(series, name, cls):
    """アプリの ScheduleData.durationMinutes と同じ目安（分）"""
    n = name
    if cls in ('F2', 'F3'):
        return 60 if ('決勝' in n or 'スプリント' in n) else 30 if '予選' in n else 45
    if cls in ('Moto2', 'Moto3'):
        return 45 if '決勝' in n else 40
    if series == 'F1':
        return 120 if '決勝' in n else 45 if 'スプリント予選' in n else 40 if 'スプリント' in n else 60
    if series == 'MotoGP':
        if '決勝' in n: return 50
        if 'スプリント' in n: return 30
        if '予選' in n: return 40
        if 'プラクティス' in n: return 60
        if 'フリー走行1' in n: return 45
        return 30
    if series == 'Formula E':
        return 60 if '決勝' in n else 70 if '予選' in n else 40
    if series == 'WEC':
        return 360 if '決勝' in n else 40 if '予選' in n else 90
    if series == 'IndyCar':
        return 150 if '決勝' in n else 75 if '予選' in n else 60
    if series == 'WSBK':
        if 'スーパーポールレース' in n: return 20
        if '決勝' in n: return 40
        if 'スーパーポール' in n: return 15
        return 45
    if series == 'WRC':
        return 30 if 'パワーステージ' in n else 180 if 'シェイクダウン' in n else 540
    if series == 'Dakar':
        return 120 if 'プロローグ' in n else 600
    if series == 'NASCAR':
        return 210
    return 60


def esc(text):
    return (text.replace('\\', '\\\\').replace(';', '\\;')
            .replace(',', '\\,').replace('\n', '\\n'))


def fold(line):
    """75 バイトごとに折り返す（RFC 5545）"""
    data = line.encode('utf-8')
    if len(data) <= 75:
        return line
    parts, cur = [], b''
    for ch in line:
        b = ch.encode('utf-8')
        limit = 75 if not parts else 74
        if len(cur) + len(b) > limit:
            parts.append(cur.decode('utf-8'))
            cur = b''
        cur += b
    parts.append(cur.decode('utf-8'))
    return '\r\n '.join(parts)


def parse(text):
    t = text.replace('Z', '')
    if 'T' in t or ' ' in t:
        t = t.replace(' ', 'T')
        fmt = '%Y-%m-%dT%H:%M:%S' if t.count(':') == 2 else '%Y-%m-%dT%H:%M'
        return datetime.datetime.strptime(t, fmt)
    return datetime.datetime.strptime(t[:10], '%Y-%m-%d')


def main():
    with open(os.path.join(ROOT, 'schedule.json'), encoding='utf-8') as f:
        d = json.load(f)
    with open(os.path.join(ROOT, 'tools', 'ics_names.json'), encoding='utf-8') as f:
        names = json.load(f)
    i18n = d.get('i18n', {})

    def tr(text, lang):
        if lang == 'ja' or not text:
            return text
        return i18n.get(text, {}).get(lang) or names.get(text, {}).get(lang) or text

    stamp = (d.get('updated') or '2026-01-01').replace('-', '') + 'T000000Z'
    sequence = int((d.get('updated') or '2026-01-01').replace('-', ''))
    os.makedirs(OUT, exist_ok=True)

    for key, (series, cls, title) in CALENDARS.items():
        seasons = [s for s in d['seasons'] if s['series'] == series]
        for lang in LANGS:
            lines = ['BEGIN:VCALENDAR', 'VERSION:2.0',
                     'PRODID:-//FENINA STUDIO//Motorsport Portal//JA', 'CALSCALE:GREGORIAN',
                     'METHOD:PUBLISH', f'X-WR-CALNAME:{esc(title)} (Motorsport Portal)',
                     'X-WR-TIMEZONE:UTC', 'REFRESH-INTERVAL;VALUE=DURATION:PT6H',
                     'X-PUBLISHED-TTL:PT6H']
            for s in seasons:
                for r in s['rounds']:
                    if r.get('cancelled'):
                        continue
                    for se in r['sessions']:
                        if se.get('class') != cls:
                            continue
                        name = tr(se['name'], lang)
                        label = SHORT[series] if cls is None else cls
                        summary = f"{label} {tr(r['name'], lang)} {name}"
                        timed = se.get('time', True)
                        est = timed and se.get('est', False)
                        if est:
                            summary += EST[lang]
                        uid_src = f"{series}|{cls}|{s['seasonLabel']}|{r['label']}|{r['name']}|{se['name']}|{se['start'][:10]}"
                        uid = hashlib.sha1(uid_src.encode('utf-8')).hexdigest()[:20] + '@motorsport-portal'
                        desc = f"{title} {tr(s['seasonLabel'], lang)} {r['label']}\n"
                        if est:
                            desc += EST_NOTE[lang] + '\n'
                        desc += NOTE[lang]
                        # LAST-MODIFIED と SEQUENCE は日程データの更新日から作る（更新のたびに増える）。
                        # Outlook などが「予定が変わった」と判断しやすくするため
                        ev = ['BEGIN:VEVENT', f'UID:{uid}', f'DTSTAMP:{stamp}',
                              f'LAST-MODIFIED:{stamp}', f'SEQUENCE:{sequence}']
                        start = parse(se['start'])
                        if timed:
                            end = start + datetime.timedelta(minutes=duration(series, se['name'], cls))
                            ev += [f"DTSTART:{start:%Y%m%dT%H%M%SZ}", f"DTEND:{end:%Y%m%dT%H%M%SZ}"]
                        else:
                            ev += [f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
                                   f"DTEND;VALUE=DATE:{start + datetime.timedelta(days=1):%Y%m%d}"]
                        ev += [f'SUMMARY:{esc(summary)}', f"LOCATION:{esc(tr(r['circuit'], lang))}",
                               f'DESCRIPTION:{esc(desc)}', 'TRANSP:TRANSPARENT', 'END:VEVENT']
                        lines += ev
            lines.append('END:VCALENDAR')
            text = '\r\n'.join(fold(l) for l in lines) + '\r\n'
            path = os.path.join(OUT, f'{key}-{lang}.ics')
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(text)


def check_dates():
    """セッションの日付がラウンドの開催日から外れていないか確かめる。
    外れていたら終了コード 1 にする（GitHub Actions が失敗し、通知メールが届く）"""
    with open(os.path.join(ROOT, 'schedule.json'), encoding='utf-8') as f:
        d = json.load(f)
    bad = []
    for s in d['seasons']:
        for r in s['rounds']:
            first = datetime.date.fromisoformat(r['start']) - datetime.timedelta(days=2)
            last = datetime.date.fromisoformat(r['end']) + datetime.timedelta(days=1)
            for se in r['sessions']:
                day = datetime.date.fromisoformat(se['start'][:10])
                if not (first <= day <= last):
                    bad.append(f"{s['series']} {s['seasonLabel']} {r['label']} {r['name']}: {se['name']} {se['start']}（開催日 {r['start']}〜{r['end']}）")
    for line in bad:
        print('日付が開催日から外れています:', line)
    return not bad


if __name__ == '__main__':
    main()
    if not check_dates():
        raise SystemExit(1)
