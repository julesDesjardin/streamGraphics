import dataclasses
import tkinter as tk
import tkinter.messagebox
from tkinter.colorchooser import askcolor
import requests
import json

EVENTS = dict([
    ('3x3x3', '333'),
    ('2x2x2', '222'),
    ('4x4x4', '444'),
    ('5x5x5', '555'),
    ('6x6x6', '666'),
    ('7x7x7', '777'),
    ('3x3x3 Blindfolded', '333bf'),
    ('3x3x3 Fewest Moves', '333fm'),
    ('3x3x3 One-handed', '333oh'),
    ('Clock', 'clock'),
    ('Megaminx', 'minx'),
    ('Pyraminx', 'pyram'),
    ('Skewb', 'skewb'),
    ('Square-1', 'sq1'),
    ('4x4x4 Blindfolded', '444bf'),
    ('5x5x5 Blindfolded', '555bf'),
    ('3x3x3 Multiblind', '333mbf')
])

SEED_TYPE = dict([
    ('333', 'average'),
    ('222', 'average'),
    ('444', 'average'),
    ('555', 'average'),
    ('666', 'average'),
    ('777', 'average'),
    ('333bf', 'single'),
    ('333fm', 'average'),
    ('333oh', 'average'),
    ('clock', 'average'),
    ('minx', 'average'),
    ('pyram', 'average'),
    ('skewb', 'average'),
    ('sq1', 'average'),
    ('444bf', 'single'),
    ('555bf', 'single'),
    ('333mbf', 'single'),
])

CRITERIA = dict([
    ('333', 'average'),
    ('222', 'average'),
    ('444', 'average'),
    ('555', 'average'),
    ('666', 'mean'),
    ('777', 'mean'),
    ('333bf', 'single'),
    ('333fm', 'mean'),
    ('333oh', 'average'),
    ('clock', 'average'),
    ('minx', 'average'),
    ('pyram', 'average'),
    ('skewb', 'average'),
    ('sq1', 'average'),
    ('444bf', 'single'),
    ('555bf', 'single'),
    ('333mbf', 'single'),
])

AVERAGE_FORMAT = dict([
    ('333', 'average'),
    ('222', 'average'),
    ('444', 'average'),
    ('555', 'average'),
    ('666', 'mean'),
    ('777', 'mean'),
    ('333bf', 'average'),
    ('333fm', 'mean'),
    ('333oh', 'average'),
    ('clock', 'average'),
    ('minx', 'average'),
    ('pyram', 'average'),
    ('skewb', 'average'),
    ('sq1', 'average'),
    ('444bf', 'mean'),
    ('555bf', 'mean'),
    ('333mbf', 'mean'),
])

SOLVE_COUNT = dict([
    ('333', 5),
    ('222', 5),
    ('444', 5),
    ('555', 5),
    ('666', 3),
    ('777', 3),
    ('333bf', 5),
    ('333fm', 3),
    ('333oh', 5),
    ('clock', 5),
    ('minx', 5),
    ('pyram', 5),
    ('skewb', 5),
    ('sq1', 5),
    ('444bf', 3),
    ('555bf', 3),
    ('333mbf', 3),
])

DNF_ATTEMPT = 3 * 60 * 60 * 100  # 3h, so an avg5/mo3 goes higher than 10 min
DNF_RESULT = 60 * 60 * 100  # 1h

MAX_RANKING = 999999
MAX_SEED = 10000

CAMERAS_ROWS = 1
CAMERAS_COLS = 1
CAMERAS_COUNT = CAMERAS_ROWS * CAMERAS_COLS

FLASK_PORT = 5000

BUTTONS_ROWS = 4
BUTTONS_COLS = 7

FRAME_THICKNESS = 2
BUTTON_THICKNESS = 2
BUTTON_WIDTH = 110
BUTTON_HEIGHT = 30
BUTTON_PADX = 5
BUTTON_PADY = 5
LABEL_HEIGHT = 30
RELOAD_PERIOD = 1000

COUNTRIES = dict([
    ('AF', ('Afghanistan', 'Asia')),
    ('AL', ('Albania', 'Europe')),
    ('DZ', ('Algeria', 'Africa')),
    ('AD', ('Andorra', 'Europe')),
    ('AO', ('Angola', 'Africa')),
    ('AG', ('Antigua and Barbuda', 'North America')),
    ('AR', ('Argentina', 'South America')),
    ('AM', ('Armenia', 'Europe')),
    ('AU', ('Australia', 'Oceania')),
    ('AT', ('Austria', 'Europe')),
    ('AZ', ('Azerbaijan', 'Europe')),
    ('BS', ('Bahamas', 'North America')),
    ('BH', ('Bahrain', 'Asia')),
    ('BD', ('Bangladesh', 'Asia')),
    ('BB', ('Barbados', 'North America')),
    ('BY', ('Belarus', 'Europe')),
    ('BE', ('Belgium', 'Europe')),
    ('BZ', ('Belize', 'North America')),
    ('BJ', ('Benin', 'Africa')),
    ('BT', ('Bhutan', 'Asia')),
    ('BO', ('Bolivia', 'South America')),
    ('BA', ('Bosnia and Herzegovina', 'Europe')),
    ('BW', ('Botswana', 'Africa')),
    ('BR', ('Brazil', 'South America')),
    ('BN', ('Brunei', 'Asia')),
    ('BG', ('Bulgaria', 'Europe')),
    ('BF', ('Burkina Faso', 'Africa')),
    ('BI', ('Burundi', 'Africa')),
    ('CV', ('Cabo Verde', 'Africa')),
    ('KH', ('Cambodia', 'Asia')),
    ('CM', ('Cameroon', 'Africa')),
    ('CA', ('Canada', 'North America')),
    ('CF', ('Central African Republic', 'Africa')),
    ('TD', ('Chad', 'Africa')),
    ('CL', ('Chile', 'South America')),
    ('CN', ('China', 'Asia')),
    ('CO', ('Colombia', 'South America')),
    ('KM', ('Comoros', 'Africa')),
    ('CG', ('Congo', 'Africa')),
    ('CR', ('Costa Rica', 'North America')),
    ('CI', ('Cote d_Ivoire', 'Africa')),
    ('HR', ('Croatia', 'Europe')),
    ('CU', ('Cuba', 'North America')),
    ('CY', ('Cyprus', 'Europe')),
    ('CZ', ('Czech Republic', 'Europe')),
    ('KP', ('Democratic People_s Republic of Korea', 'Asia')),
    ('CD', ('Democratic Republic of the Congo', 'Africa')),
    ('DK', ('Denmark', 'Europe')),
    ('DJ', ('Djibouti', 'Africa')),
    ('DM', ('Dominica', 'North America')),
    ('DO', ('Dominican Republic', 'North America')),
    ('EC', ('Ecuador', 'South America')),
    ('EG', ('Egypt', 'Africa')),
    ('SV', ('El Salvador', 'North America')),
    ('GQ', ('Equatorial Guinea', 'Africa')),
    ('ER', ('Eritrea', 'Africa')),
    ('EE', ('Estonia', 'Europe')),
    ('SZ', ('Eswatini', 'Africa')),
    ('ET', ('Ethiopia', 'Africa')),
    ('FM', ('Federated States of Micronesia', 'Oceania')),
    ('FJ', ('Fiji', 'Oceania')),
    ('FI', ('Finland', 'Europe')),
    ('FR', ('France', 'Europe')),
    ('GA', ('Gabon', 'Africa')),
    ('GM', ('Gambia', 'Africa')),
    ('GE', ('Georgia', 'Europe')),
    ('DE', ('Germany', 'Europe')),
    ('GH', ('Ghana', 'Africa')),
    ('GR', ('Greece', 'Europe')),
    ('GD', ('Grenada', 'North America')),
    ('GT', ('Guatemala', 'North America')),
    ('GN', ('Guinea', 'Africa')),
    ('GW', ('Guinea Bissau', 'Africa')),
    ('GY', ('Guyana', 'South America')),
    ('HT', ('Haiti', 'North America')),
    ('HN', ('Honduras', 'North America')),
    ('HK', ('Hong Kong', 'Asia')),
    ('HU', ('Hungary', 'Europe')),
    ('IS', ('Iceland', 'Europe')),
    ('IN', ('India', 'Asia')),
    ('ID', ('Indonesia', 'Asia')),
    ('IR', ('Iran', 'Asia')),
    ('IQ', ('Iraq', 'Asia')),
    ('IE', ('Ireland', 'Europe')),
    ('IL', ('Israel', 'Europe')),
    ('IT', ('Italy', 'Europe')),
    ('JM', ('Jamaica', 'North America')),
    ('JP', ('Japan', 'Asia')),
    ('JO', ('Jordan', 'Asia')),
    ('KZ', ('Kazakhstan', 'Asia')),
    ('KE', ('Kenya', 'Africa')),
    ('KI', ('Kiribati', 'Oceania')),
    ('KR', ('Korea', 'Asia')),
    ('XK', ('Kosovo', 'Europe')),
    ('KW', ('Kuwait', 'Asia')),
    ('KG', ('Kyrgyzstan', 'Asia')),
    ('LA', ('Laos', 'Asia')),
    ('LV', ('Latvia', 'Europe')),
    ('LB', ('Lebanon', 'Asia')),
    ('LS', ('Lesotho', 'Africa')),
    ('LR', ('Liberia', 'Africa')),
    ('LY', ('Libya', 'Africa')),
    ('LI', ('Liechtenstein', 'Europe')),
    ('LT', ('Lithuania', 'Europe')),
    ('LU', ('Luxembourg', 'Europe')),
    ('MO', ('Macau', 'Asia')),
    ('MG', ('Madagascar', 'Africa')),
    ('MW', ('Malawi', 'Africa')),
    ('MY', ('Malaysia', 'Asia')),
    ('MV', ('Maldives', 'Asia')),
    ('ML', ('Mali', 'Africa')),
    ('MT', ('Malta', 'Europe')),
    ('MH', ('Marshall Islands', 'Oceania')),
    ('MR', ('Mauritania', 'Africa')),
    ('MU', ('Mauritius', 'Africa')),
    ('MX', ('Mexico', 'North America')),
    ('MD', ('Moldova', 'Europe')),
    ('MC', ('Monaco', 'Europe')),
    ('MN', ('Mongolia', 'Asia')),
    ('ME', ('Montenegro', 'Europe')),
    ('MA', ('Morocco', 'Africa')),
    ('MZ', ('Mozambique', 'Africa')),
    ('MM', ('Myanmar', 'Asia')),
    ('NA', ('Namibia', 'Africa')),
    ('NR', ('Nauru', 'Oceania')),
    ('NP', ('Nepal', 'Asia')),
    ('NL', ('Netherlands', 'Europe')),
    ('NZ', ('New Zealand', 'Oceania')),
    ('NI', ('Nicaragua', 'North America')),
    ('NE', ('Niger', 'Africa')),
    ('NG', ('Nigeria', 'Africa')),
    ('MK', ('North Macedonia', 'Europe')),
    ('NO', ('Norway', 'Europe')),
    ('OM', ('Oman', 'Asia')),
    ('PK', ('Pakistan', 'Asia')),
    ('PW', ('Palau', 'Oceania')),
    ('PS', ('Palestine', 'Asia')),
    ('PA', ('Panama', 'North America')),
    ('PG', ('Papua New Guinea', 'Oceania')),
    ('PY', ('Paraguay', 'South America')),
    ('PE', ('Peru', 'South America')),
    ('PH', ('Philippines', 'Asia')),
    ('PL', ('Poland', 'Europe')),
    ('PT', ('Portugal', 'Europe')),
    ('QA', ('Qatar', 'Asia')),
    ('RO', ('Romania', 'Europe')),
    ('RU', ('Russia', 'Europe')),
    ('RW', ('Rwanda', 'Africa')),
    ('KN', ('Saint Kitts and Nevis', 'North America')),
    ('LC', ('Saint Lucia', 'North America')),
    ('VC', ('Saint Vincent and the Grenadines', 'North America')),
    ('WS', ('Samoa', 'Oceania')),
    ('SM', ('San Marino', 'Europe')),
    ('ST', ('Sao Tome and Principe', 'Africa')),
    ('SA', ('Saudi Arabia', 'Asia')),
    ('SN', ('Senegal', 'Africa')),
    ('RS', ('Serbia', 'Europe')),
    ('SC', ('Seychelles', 'Africa')),
    ('SL', ('Sierra Leone', 'Africa')),
    ('SG', ('Singapore', 'Asia')),
    ('SK', ('Slovakia', 'Europe')),
    ('SI', ('Slovenia', 'Europe')),
    ('SB', ('Solomon Islands', 'Oceania')),
    ('SO', ('Somalia', 'Africa')),
    ('ZA', ('South Africa', 'Africa')),
    ('SS', ('South Sudan', 'Africa')),
    ('ES', ('Spain', 'Europe')),
    ('LK', ('Sri Lanka', 'Asia')),
    ('SD', ('Sudan', 'Africa')),
    ('SR', ('Suriname', 'South America')),
    ('SE', ('Sweden', 'Europe')),
    ('CH', ('Switzerland', 'Europe')),
    ('SY', ('Syria', 'Asia')),
    ('TW', ('Taiwan', 'Asia')),
    ('TJ', ('Tajikistan', 'Asia')),
    ('TZ', ('Tanzania', 'Africa')),
    ('TH', ('Thailand', 'Asia')),
    ('TL', ('Timor-Leste', 'Asia')),
    ('TG', ('Togo', 'Africa')),
    ('TO', ('Tonga', 'Oceania')),
    ('TT', ('Trinidad and Tobago', 'North America')),
    ('TN', ('Tunisia', 'Africa')),
    ('TR', ('Turkey', 'Europe')),
    ('TM', ('Turkmenistan', 'Asia')),
    ('TV', ('Tuvalu', 'Oceania')),
    ('UG', ('Uganda', 'Africa')),
    ('UA', ('Ukraine', 'Europe')),
    ('AE', ('United Arab Emirates', 'Asia')),
    ('GB', ('United Kingdom', 'Europe')),
    ('UY', ('Uruguay', 'South America')),
    ('US', ('USA', 'North America')),
    ('UZ', ('Uzbekistan', 'Asia')),
    ('VU', ('Vanuatu', 'Oceania')),
    ('VA', ('Vatican City', 'Europe')),
    ('VE', ('Venezuela', 'South America')),
    ('VN', ('Vietnam', 'Asia')),
    ('YE', ('Yemen', 'Asia')),
    ('ZM', ('Zambia', 'Africa')),
    ('ZW', ('Zimbabwe', 'Africa'))
])

CONTINENTS = ['Africa', 'Asia', 'Europe', 'North America', 'Oceania', 'South America']

SEPARATOR = '-----'
REGION_OPTIONS = ['World'] + [SEPARATOR] + CONTINENTS + [SEPARATOR] + [country[0] for country in COUNTRIES.values()]

NUMBER_RANKED = 12
NUMBER_FOCUSED = 4

RECORD_MARGIN = 0.9

checkSettings = []


def addCheckSettingsChanged(root, settingsChanged, saveSettings, name):
    checkSettings.append((settingsChanged, saveSettings, name))
    root.protocol('WM_DELETE_WINDOW', lambda: checkSettingsChanged(root, checkSettings))


def checkSettingsChanged(root, checkSettings):
    destroy = True
    for (settingsChanged, saveSettings, name) in checkSettings:
        if settingsChanged.get():
            confirmation = tkinter.messagebox.askyesnocancel(
                title='Unsaved settings', message=f'You currently have unsaved {name} settings! Do you want to save your {name} settings before quitting?', icon=tkinter.messagebox.WARNING)
            if confirmation is None:
                destroy = False
                break
            else:
                if confirmation:
                    saveSettings()
    if destroy:
        root.destroy()


def colorButtonCommand(button, var, title):
    colors = askcolor(var.get(), title=title)
    if colors[1] is not None:
        button.configure(background=colors[1])
        var.set(colors[1])


def getTextColorFromBackground(bg):
    red = int(bg[1:3], 16)
    green = int(bg[3:5], 16)
    blue = int(bg[5:7], 16)
    if (red * 0.299 + green * 0.587 + blue * 0.114) > 186:
        return '#000000'
    else:
        return '#ffffff'


def getFlagURL(country):
    if country == 'TW':
        return 'https://assets.worldcubeassociation.org/assets/c278ac8/packs/static/ChineseTaipei-1ba9a456aa87a706b47b.svg'
    else:
        return f'https://flagcdn.com/w320/{country.lower()}.png'


SINGULAR_URL_START = 'https://datastream.singular.live/datastreams/'


def getTimeTowerPayload(competitors, numberRanked, event):
    payload = []
    for i in range(min(numberRanked, len(competitors))):
        payload.append(competitors[i].toTimeTowerDict(i + 1, event))
    return payload


def getGroupResultsPayload(allCompetitors, competitorsInGroup, numberFocused, event):
    competitors = []
    ranks = []
    competitorCount = 0

    payload = []
    for index, competitor in enumerate(allCompetitors):
        if competitor.id in competitorsInGroup:
            competitors.append(competitor)
            ranks.append(index + 1)
            competitorCount += 1
            if competitorCount >= numberFocused:
                break

    for rank, competitor in zip(ranks, competitors):
        payload.append({
            'rank': rank,
            'name': cleanName(competitor.name),
            'countryFlag': getFlagURL(competitor.country),
            'solveCount': f'{len(competitor.results)}/{SOLVE_COUNT[EVENTS[event]]}',
            'currentResult': resultToString(competitor.currentResult)
        })
    return payload


def sendPayload(datastream, payload):
    if datastream == "debug":
        print('Sending payload:')
        for key in payload:
            print(f"{key}")
            print(f"{payload[key]}")
        return

    response = requests.put(
        SINGULAR_URL_START + datastream,
        json=payload,
        timeout=3
    )
    response.raise_for_status()


def resultToString(result):
    if (filterDNFAttempt(result) >= DNF_RESULT):
        return 'DNF'
    output = ''
    if (result >= 6000):
        output = output + f'{int(result / 6000)}:'
        seconds = f'{int(result % 6000 / 100):02}'  # After minutes, the seconds always have 2 digits: 1:05.00
    else:
        seconds = f'{int(result / 100)}'  # No leading zero: 9.09
    output = output + f'{seconds}.{result % 100:02}'
    return output


def getRequestResult(url):
    try:
        response = requests.get(f'https://www.worldcubeassociation.org/api/{url}', timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error occurred while making the request: {e}")
        return None


def cleanName(name):
    # Remove local name
    return name.split(' (')[0]


def filterDNFAttempt(attempt):
    if attempt < 0:
        return DNF_ATTEMPT
    return attempt


def getCurrentResult(results, criteria):
    currentResult = DNF_RESULT
    match criteria:
        case 'single':
            currentResult = min(results)
        case 'mean':
            currentResult = round(sum(results) / len(results))
        case 'average':
            if (len(results) < 3):
                currentResult = round(sum(results) / len(results))
            else:
                strippedResults = sorted(results)[1:-1]
                currentResult = round(sum(strippedResults) / len(strippedResults))
    return min(DNF_RESULT, currentResult)


def getBPA(results, record, event):
    solveCount = SOLVE_COUNT[EVENTS[event]]
    averageFormat = AVERAGE_FORMAT[EVENTS[event]]
    # < 2: no useful info
    if len(results) < 2:
        return None
    # Round finished
    if len(results) == solveCount:
        return getCurrentResult(results, averageFormat)
    # For the actual ao5 BPA: fill with a 0 to make the best count. Otherwise, fill with PRs singles to estimate the realistic best performance.
    if len(results) == 4:
        extraResults = [0]
    else:
        extraResults = [round(record * RECORD_MARGIN)] * (solveCount - len(results))
    return getCurrentResult(results + extraResults, averageFormat)


def getWPA(results, event):
    solveCount = SOLVE_COUNT[EVENTS[event]]
    averageFormat = AVERAGE_FORMAT[EVENTS[event]]
    # < 2: no useful info
    if len(results) < 2:
        return None
    # Round finished
    if len(results) == solveCount:
        return getCurrentResult(results, averageFormat)
    # Assume the rest of the round is full of DNF
    extraResults = [DNF_ATTEMPT] * (solveCount - len(results))
    return getCurrentResult(results + extraResults, averageFormat)


def getRecordsAverage(records, country, event, prAverage):
    result = dict()
    recordCountry = COUNTRIES[country][0]
    recordContinent = COUNTRIES[country][1]
    result['PR'] = prAverage if prAverage < DNF_RESULT else None
    result['NR'] = records['national_records'].get(recordCountry, {}).get(EVENTS[event], {}).get('average')
    result['CR'] = records['continental_records'].get(f'_{recordContinent}', {}).get(EVENTS[event], {}).get('average')
    result['WR'] = records['world_records'].get(EVENTS[event], {}).get('average')
    return result


def getTarget(results, average, event):
    if AVERAGE_FORMAT[EVENTS[event]] == 'average':
        strippedResults = sorted(r.result for r in results)[1:3]
    else:
        strippedResults = [r.result for r in results]
    return 3*average - sum(strippedResults) + 1


def getTargetWithSingle(results, average, single, event):
    target = getTarget(results, average, event)
    bestTime = min([r.result for r in results])
    if bestTime <= single:  # Single is already better or equal: tying the target is enough
        return target
    # Otherwise: needs target - 3 to get a strictly better average. If this is not possible because it's better than the best solve: it means the BPA is equal to the target average, so we need a better single
    if (target - 3) >= bestTime:
        return target - 3
    return single


CURRENT_VERSION = 30
