import netex

import json

from datetime import timedelta

def expand_mode(mode_code):
    match mode_code:
        case 'FLT': 
            return 'Färja'
        case 'ULT':
            return 'Tunnelbana'
        case 'TLT':
            return 'Taxi'
        case 'SLT':
            return 'Spårvagn'
        case 'BBLÅ':
            return 'Buss övrigt'
        case 'BLT':
            return 'Länstrafikbuss'
        case 'BRE': 
            return 'Regionalbuss (Ersättningsbuss)'
        case 'BAX':
            return 'Flygbuss'
        case 'BRB':
            return 'Ersättningsbuss'
        case 'JBLÅ':
            return 'Tåg övrigt'
        case 'JLT': 
            return 'Länståg'
        case 'JRE': 
            return 'Regionaltåg'
        case 'JIC': 
            return 'InterCitytåg'
        case 'JST': 
            return 'Snabbtåg'
        case 'JNT': 
            return 'Nattåg'
        case 'JEN': 
            return 'EuroNighttåg'
        case 'JUT': 
            return 'Tåg utomlands'
        case '':
            return 'Samtliga'
        case _:
            return f'Okänt ({mode_code})'


class duration(timedelta):

    @property
    def minutes(self):
        return self.seconds // 60

f = open('indata/_shared_data.xml', 'r', encoding='utf8')
pd = netex.parse(f)
rf = pd.dataObjects.CompositeFrame.frames.ResourceFrame

rf.organisations

authorities = {}

for o in rf.organisations:
    if isinstance(o, netex.Authority):
        authorities[o.PrivateCode] = o.Name

f = open('indata/_stops.xml', 'r', encoding='utf8')
pd = netex.parse(f)
sf = pd.dataObjects.SiteFrame

stop_interchanges = {}

for sp in sf.stopPlaces:

    if sp.Weighting != 'preferredInterchange':
        if sp.keyList.get("minimumInterchangeSeconds") != None:
            print(sp.Name, sp.id)
        continue
    min_int = sp.keyList.get('minimumInterchangeSeconds', None)
    if min_int is None:
        #print(sp.Name, sp.id)
        pass
    else:
        d = duration(seconds=int(sp.keyList['minimumInterchangeSeconds']))
        stop_interchanges[sp.id] = {
            'name': sp.Name,
            'snap_number': sp.keyList['rikshallplatsNummer']
        }
        stop_interchanges[sp.id]['general'] = d.minutes
    interchanges = sp.keyList.get("interchanges", None)
    if interchanges is None:
        continue
    stop_interchanges[sp.id]['specific'] = []
    for i, interchange in enumerate(interchanges.split('|')):
        interchange = interchange.split(':')
        stop_interchanges[sp.id]['specific'].append({
            'from_operator': interchange[0], 
            'from_mode': interchange[2],
            'to_operator': interchange[1],
            'to_mode': interchange[3],
            'min_duration': duration(seconds=int(interchange[4])).minutes,
        })

f = open('out.json', 'w', encoding='utf8')

json.dump(stop_interchanges, f, indent='   ')

html = '''<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bytestider Resplus</title>
    <style>
        * {
            font-family: sans-serif;
        }
        
        body {
            background-color: hsl(263, 20%, 10%);
        }

        h1 {
            width: 100%;
            color: wheat;
        }

        h2 {
            width: 50%;
            text-align: center;
            color: wheat;
            float: left;
        }

        p {
            width: 30%;
            text-align: center;
            font-size: larger;
            float: left;
        }

        time {
            color: deeppink;
        }

        article {
            background-color: rgba(129, 129, 129, 0.5);
            padding: 2vh;
            border-radius: 2vh;
            margin: 1vh 6vw;
        }

        table, tr, th, td {
            border-collapse: collapse;
            border-radius: 1px;
            border-color: black;
            border-style: groove;
            text-align: center;
            color: wheat;
        }

        table {
            width: 100%;
        }

        span {
            font-size: 0.5em;
            font-weight: normal;
        }

        body > p {
            background-color: rgba(129, 129, 129, 0.5);
            padding: 2vh;
            border-radius: 2vh;
            margin: 1vh 6vw;
            width: unset;
            color: wheat;
            float: unset;
        }

        a {
            color: silver;
        }

    </style>
</head>
<body>
    <h1>Bytestider Resplus</h1>
    <p>På denna sida finner du de lägsta bytestider som gäller vid köp av tåg/resebiljetter genom <a href="https://samtrafiken.se">Samtrafikens</a> system. Det är den mest begränsande kombinationen som gäller vid ett givet byte. Informationen är hämtad direkt från Samtrafikens försäljningsdata som finns tillgängligt på <a href="https://trafiklab.se">Trafiklab.se</a>.</p>'''
for k, s in stop_interchanges.items():
    html += f'''
    <article>
        <h2>{s['name']}<br><span>({s['snap_number']})</span></h2>
        <p><time datetime="PT{s['general']}M">{s['general']} minuter</time></p>
        <table>'''
    overrides = s.get('specific', [])
    if overrides != []:
        html += '\n\t\t\t<tr><th>Från trafikhuvudman</th><th>Från trafikslag</th><th>Bytestid</th><th>Till trafikhuvudman</th><th>Till trafikslag</th></tr>'
    for si in overrides:
        html += f'\n\t\t\t<tr><td>{authorities.get(si['from_operator'], f'Okänd trafikhuvudman ({si['from_operator']})')}</td><td>{expand_mode(si['from_mode'])}</td><td><time datetime="PT{si['min_duration']}M">{si['min_duration']} min</time></td><td>{authorities.get(si['to_operator'], f'Okänd trafikhuvudman ({si['to_operator']})')}</td><td>{expand_mode(si['to_mode'])}</td></tr>'
    html += '''
        </table>
    </article>'''

html += '''
</body>
</html>'''

f = open('index.html', 'w', encoding='utf8')
f.write(html)